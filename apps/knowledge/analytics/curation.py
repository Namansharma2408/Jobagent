from __future__ import annotations

import json
import time
import shutil
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

from apps.knowledge.core import KnowledgeCore
from apps.knowledge.analytics.deduplication import DuplicateDetector, DuplicateGroup
from apps.knowledge.analytics.conflicts import ConflictDetector, ConflictRecord
from apps.knowledge.analytics.legacy import LegacyAnalyzer
from apps.knowledge.analytics.quality import QualityScorer, QualityClass
from apps.knowledge.analytics.orphans import OrphanDetector, OrphanRecord
from apps.knowledge.analytics.indexes import IndexHealthChecker
from apps.knowledge.store import KnowledgeStore
from apps.knowledge.facts.store import FactStore


class CurationMode(str, Enum):
    """Curation operation modes."""
    ANALYZE_ONLY = "analyze_only"      # No mutations, only analysis
    SAFE_CLEANUP = "safe_cleanup"      # Only safe automatic operations
    FULL_CURATE = "full_curate"        # May perform approved merges/archives


@dataclass
class CurationAction:
    """A single curation action."""
    action_type: str  # merge, archive, delete, promote, demote, rebuild_index, remove_duplicate
    target_type: str  # mapping, pattern, alias, fact, candidate, legacy, index
    target_ids: list[str]
    canonical_id: str = ""  # For merges, the ID to keep
    reason: str = ""
    auto_allowed: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "action_type": self.action_type,
            "target_type": self.target_type,
            "target_ids": self.target_ids,
            "canonical_id": self.canonical_id,
            "reason": self.reason,
            "auto_allowed": self.auto_allowed,
            "metadata": self.metadata,
        }


@dataclass
class CurationPlan:
    """A plan of curation actions."""
    mode: CurationMode
    actions: list[CurationAction] = field(default_factory=list)
    timestamp: str = ""
    dry_run: bool = True
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode.value,
            "actions": [a.to_dict() for a in self.actions],
            "timestamp": self.timestamp,
            "dry_run": self.dry_run,
        }
    
    def to_text(self) -> str:
        """Generate human-readable plan."""
        lines = [
            "CURATION PLAN",
            "=============",
            "",
            f"Mode: {self.mode.value}",
            f"Timestamp: {self.timestamp}",
            f"Dry Run: {self.dry_run}",
            f"Total Actions: {len(self.actions)}",
            "",
        ]
        
        if not self.actions:
            lines.append("No actions planned.")
            return "\n".join(lines)
        
        # Group by action type
        by_type: dict[str, list[CurationAction]] = {}
        for action in self.actions:
            by_type.setdefault(action.action_type, []).append(action)
        
        for action_type, actions in by_type.items():
            lines.append(f"{action_type.upper()} ({len(actions)} actions):")
            for action in actions[:10]:
                target_str = ", ".join(action.target_ids[:3])
                if len(action.target_ids) > 3:
                    target_str += f" ... (+{len(action.target_ids) - 3} more)"
                canonical = f" -> {action.canonical_id}" if action.canonical_id else ""
                auto = " [AUTO]" if action.auto_allowed else " [MANUAL]"
                lines.append(f"  - {action.target_type}: {target_str}{canonical} ({action.reason}){auto}")
            if len(actions) > 10:
                lines.append(f"  ... and {len(actions) - 10} more")
            lines.append("")
        
        return "\n".join(lines)


@dataclass
class CurationResult:
    """Result of executing a curation plan."""
    plan: CurationPlan
    executed_actions: list[CurationAction] = field(default_factory=list)
    failed_actions: list[tuple[CurationAction, str]] = field(default_factory=list)
    backup_path: str = ""
    timestamp: str = ""
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "plan": self.plan.to_dict(),
            "executed_actions": [a.to_dict() for a in self.executed_actions],
            "failed_actions": [{"action": a.to_dict(), "error": e} for a, e in self.failed_actions],
            "backup_path": self.backup_path,
            "timestamp": self.timestamp,
        }


class CurationEngine:
    """Engine for planning and executing knowledge curation."""
    
    def __init__(self, core: KnowledgeCore) -> None:
        self.core = core
        self.core.initialize()
        self.duplicate_detector = DuplicateDetector(core)
        self.conflict_detector = ConflictDetector(core)
        self.legacy_analyzer = LegacyAnalyzer(core)
        self.quality_scorer = QualityScorer(core)
        self.orphan_detector = OrphanDetector(core)
        self.index_checker = IndexHealthChecker(core)
    
    def create_plan(self, mode: CurationMode = CurationMode.ANALYZE_ONLY) -> CurationPlan:
        """Create a curation plan based on current analysis."""
        actions = []
        
        # Find duplicates
        duplicates = self.duplicate_detector.find_all_duplicates()
        
        # Exact duplicates can be auto-merged in SAFE_CLEANUP
        for group in duplicates:
            if group.match_type == "exact":
                auto_allowed = mode in (CurationMode.SAFE_CLEANUP, CurationMode.FULL_CURATE)
                if group.group_type in ("mapping", "alias", "pattern", "option_semantic", "fact"):
                    actions.append(CurationAction(
                        action_type="merge",
                        target_type=group.group_type,
                        target_ids=group.members[1:],  # All but canonical
                        canonical_id=group.canonical_id,
                        reason=f"Exact duplicate {group.group_type}s",
                        auto_allowed=auto_allowed,
                        metadata={"match_type": group.match_type, "confidence": group.confidence},
                    ))
        
        # Semantic duplicates only in FULL_CURATE with manual review
        for group in duplicates:
            if group.match_type == "semantic" and mode == CurationMode.FULL_CURATE:
                actions.append(CurationAction(
                    action_type="merge",
                    target_type=group.group_type,
                    target_ids=group.members[1:],
                    canonical_id=group.canonical_id,
                    reason=f"Semantic duplicate {group.group_type}s",
                    auto_allowed=False,
                    metadata={"match_type": group.match_type, "confidence": group.confidence},
                ))
        
        # Conflicts - never auto-resolve
        conflicts = self.conflict_detector.find_all_conflicts()
        for conflict in conflicts:
            actions.append(CurationAction(
                action_type="review",
                target_type=conflict.conflict_type,
                target_ids=conflict.involved_ids,
                reason=f"Conflict: {conflict.description}",
                auto_allowed=False,
                metadata={"severity": conflict.severity, "details": conflict.details},
            ))
        
        # Legacy redundancy
        legacy_redundant = self.legacy_analyzer.find_redundancy_candidates()
        if legacy_redundant:
            auto_allowed = mode in (CurationMode.SAFE_CLEANUP, CurationMode.FULL_CURATE)
            actions.append(CurationAction(
                action_type="archive",
                target_type="legacy",
                target_ids=[e.canonical_key for e in legacy_redundant],
                reason=f"{len(legacy_redundant)} redundant legacy QA entries",
                auto_allowed=auto_allowed,
                metadata={"entries": [e.canonical_key for e in legacy_redundant]},
            ))
        
        # Legacy migration candidates
        legacy_migratable = self.legacy_analyzer.find_migration_candidates()
        if legacy_migratable and mode == CurationMode.FULL_CURATE:
            actions.append(CurationAction(
                action_type="migrate",
                target_type="legacy",
                target_ids=[e.canonical_key for e in legacy_migratable],
                reason=f"{len(legacy_migratable)} legacy entries can be migrated to semantic mappings",
                auto_allowed=False,
                metadata={"entries": [e.canonical_key for e in legacy_migratable]},
            ))
        
        # Stale candidates (archive candidates)
        quality_scores = self.quality_scorer.score_all()
        archive_candidates = [
            s for s in quality_scores.values() 
            if s.quality_class == QualityClass.ARCHIVE_CANDIDATE and s.item_type == "candidate"
        ]
        if archive_candidates:
            auto_allowed = mode in (CurationMode.SAFE_CLEANUP, CurationMode.FULL_CURATE)
            actions.append(CurationAction(
                action_type="archive",
                target_type="candidate",
                target_ids=[s.item_id for s in archive_candidates],
                reason=f"{len(archive_candidates)} archive-worthy stale candidates",
                auto_allowed=auto_allowed,
            ))
        
        # Orphan references - flag for review
        orphans = self.orphan_detector.find_all_orphans()
        if orphans:
            actions.append(CurationAction(
                action_type="review",
                target_type="orphan",
                target_ids=[o.referencing_id for o in orphans],
                reason=f"{len(orphans)} orphaned references detected",
                auto_allowed=False,
                metadata={"orphans": [o.to_dict() for o in orphans]},
            ))
        
        # Index health - rebuild if issues
        index_health = self.index_checker.check_index_health()
        index_issues = (
            len(index_health.missing_entries) + len(index_health.stale_entries) + 
            len(index_health.duplicate_entries) + len(index_health.orphaned_entries)
        )
        if index_issues > 0:
            auto_allowed = mode in (CurationMode.SAFE_CLEANUP, CurationMode.FULL_CURATE)
            actions.append(CurationAction(
                action_type="rebuild_index",
                target_type="index",
                target_ids=[],
                reason=f"Rebuild indexes to fix {index_issues} issues",
                auto_allowed=auto_allowed,
            ))
        
        return CurationPlan(
            mode=mode,
            actions=actions,
            dry_run=True,
        )
    
    def execute_plan(self, plan: CurationPlan, dry_run: bool = None) -> CurationResult:
        """Execute a curation plan."""
        if dry_run is None:
            dry_run = plan.dry_run
        
        # Create backup before any mutations
        backup_path = ""
        if not dry_run:
            backup_path = self._create_backup()
        
        result = CurationResult(
            plan=plan,
            backup_path=backup_path,
        )
        
        for action in plan.actions:
            # Skip non-auto actions in ANALYZE_ONLY mode
            if plan.mode == CurationMode.ANALYZE_ONLY and not action.auto_allowed:
                result.failed_actions.append((action, "Not allowed in ANALYZE_ONLY mode"))
                continue
            
            # Skip non-auto actions unless explicitly committed
            if not action.auto_allowed and dry_run:
                result.failed_actions.append((action, "Requires manual approval (dry_run=True)"))
                continue
            
            try:
                if not dry_run:
                    self._execute_action(action)
                result.executed_actions.append(action)
            except Exception as e:
                result.failed_actions.append((action, str(e)))
        
        return result
    
    def _create_backup(self) -> str:
        """Create a backup of all knowledge stores."""
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        backup_dir = Path(f"config/backups/knowledge_{timestamp}")
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Backup facts.json
        facts_path = Path(self.core.fact_store.path)
        if facts_path.exists():
            shutil.copy2(facts_path, backup_dir / "facts.json")
        
        # Backup knowledge.json
        knowledge_path = Path(self.core.legacy_knowledge.path)
        if knowledge_path.exists():
            shutil.copy2(knowledge_path, backup_dir / "knowledge.json")
        
        # Backup profile.json (if exists)
        profile_path = Path(self.core.profile_path)
        if profile_path.exists():
            shutil.copy2(profile_path, backup_dir / "profile.json")
        
        return str(backup_dir)
    
    def _execute_action(self, action: CurationAction) -> None:
        """Execute a single curation action."""
        if action.action_type == "merge":
            self._execute_merge(action)
        elif action.action_type == "archive":
            self._execute_archive(action)
        elif action.action_type == "rebuild_index":
            self._execute_rebuild_index(action)
        elif action.action_type == "migrate":
            self._execute_migrate(action)
        elif action.action_type == "delete":
            self._execute_delete(action)
        elif action.action_type == "promote":
            self._execute_promote(action)
        elif action.action_type == "demote":
            self._execute_demote(action)
        else:
            raise ValueError(f"Unknown action type: {action.action_type}")
    
    def _execute_merge(self, action: CurationAction) -> None:
        """Execute a merge action."""
        target_type = action.target_type
        canonical_id = action.canonical_id
        target_ids = action.target_ids
        
        if target_type == "mapping":
            self._merge_mappings(canonical_id, target_ids)
        elif target_type == "pattern":
            self._merge_patterns(canonical_id, target_ids)
        elif target_type == "alias":
            self._merge_aliases(canonical_id, target_ids)
        elif target_type == "option_semantic":
            self._merge_option_semantics(canonical_id, target_ids)
        elif target_type == "fact":
            self._merge_facts(canonical_id, target_ids)
        else:
            raise ValueError(f"Cannot merge {target_type}")
    
    def _merge_mappings(self, canonical_id: str, target_ids: list[str]) -> None:
        """Merge duplicate mappings by removing non-canonical ones."""
        semantic_mapper = self.core.semantic_mapper
        for tid in target_ids:
            if tid in semantic_mapper._learned_mappings:
                del semantic_mapper._learned_mappings[tid]
                # Also remove from resolution index
                self.core.resolution_index.invalidate_cache_for_mapping(tid)
    
    def _merge_patterns(self, canonical_id: str, target_ids: list[str]) -> None:
        """Merge duplicate patterns by removing non-canonical ones."""
        semantic_mapper = self.core.semantic_mapper
        for tid in target_ids:
            if tid in semantic_mapper._question_patterns:
                del semantic_mapper._question_patterns[tid]
                # Also remove from clusterer
                cluster_key = semantic_mapper._pattern_clusterer._pattern_to_cluster.get(tid)
                if cluster_key:
                    cluster = semantic_mapper._pattern_clusterer._clusters.get(cluster_key)
                    if cluster and tid in cluster.member_pattern_ids:
                        cluster.member_pattern_ids.remove(tid)
    
    def _merge_aliases(self, canonical_id: str, target_ids: list[str]) -> None:
        """Merge duplicate aliases - remove duplicate alias entries."""
        # For aliases, canonical_id format is "entity_id:alias_text"
        entity_id, alias_text = canonical_id.split(":", 1)
        entity_registry = self.core.entity_registry
        entity = entity_registry.get(entity_id)
        if entity:
            # Remove duplicate aliases with same text
            entity.aliases = [a for a in entity.aliases if a.alias.lower() != alias_text.lower()]
            # Re-add the canonical one
            entity.add_alias(alias_text, confidence=1.0, source="deduplicated")
    
    def _merge_option_semantics(self, canonical_id: str, target_ids: list[str]) -> None:
        """Merge duplicate option semantics."""
        semantic_mapper = self.core.semantic_mapper
        for tid in target_ids:
            # Find the key for this semantic_id
            key_to_remove = None
            for key, sem in semantic_mapper._option_semantics.items():
                if sem.semantic_id == tid:
                    key_to_remove = key
                    break
            if key_to_remove:
                del semantic_mapper._option_semantics[key_to_remove]
    
    def _merge_facts(self, canonical_id: str, target_ids: list[str]) -> None:
        """Merge duplicate facts - keep canonical, remove others."""
        fact_store = self.core.fact_store
        fact_store.load()
        for tid in target_ids:
            if tid != canonical_id and tid in fact_store._facts:
                del fact_store._facts[tid]
        fact_store._save()
    
    def _execute_archive(self, action: CurationAction) -> None:
        """Execute an archive action."""
        target_type = action.target_type
        target_ids = action.target_ids
        
        if target_type == "legacy":
            self._archive_legacy(target_ids)
        elif target_type == "candidate":
            self._archive_candidates(target_ids)
        else:
            raise ValueError(f"Cannot archive {target_type}")
    
    def _archive_legacy(self, target_ids: list[str]) -> None:
        """Archive legacy knowledge entries."""
        legacy_data = self.core.legacy_knowledge._load()
        answers = legacy_data.get("answers", {})
        
        archived = legacy_data.setdefault("archived", {})
        
        for key in target_ids:
            if key in answers:
                archived[key] = answers[key]
                archived[key]["archived_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                archived[key]["archive_reason"] = "redundant"
                del answers[key]
        
        self.core.legacy_knowledge._save(legacy_data)
        self.core.legacy_knowledge.invalidate_indexes()
    
    def _archive_candidates(self, target_ids: list[str]) -> None:
        """Archive stale learning candidates."""
        learning_pipeline = self.core.learning_pipeline
        for cid in target_ids:
            if cid in learning_pipeline._candidates:
                candidate = learning_pipeline._candidates[cid]
                candidate.status = "archived"
                # Move to archived storage if needed
    
    def _execute_rebuild_index(self, action: CurationAction) -> None:
        """Rebuild resolution indexes."""
        self.core.resolution_index.build()
    
    def _execute_migrate(self, action: CurationAction) -> None:
        """Migrate legacy entries to semantic mappings."""
        legacy_data = self.core.legacy_knowledge._load()
        answers = legacy_data.get("answers", {})
        
        for key in action.target_ids:
            if key not in answers:
                continue
            entry = answers[key]
            question = entry.get("question", "") or key
            answer = entry.get("answer", entry.get("value", ""))
            
            # Use existing migration logic
            self.core.migrate_legacy_knowledge()
    
    def _execute_delete(self, action: CurationAction) -> None:
        """Execute a delete action."""
        target_type = action.target_type
        target_ids = action.target_ids
        
        if target_type == "candidate":
            learning_pipeline = self.core.learning_pipeline
            for cid in target_ids:
                if cid in learning_pipeline._candidates:
                    del learning_pipeline._candidates[cid]
    
    def _execute_promote(self, action: CurationAction) -> None:
        """Execute a promote action."""
        target_type = action.target_type
        target_ids = action.target_ids
        
        if target_type == "mapping":
            for mid in target_ids:
                self.core.semantic_mapper.promote_mapping(mid)
        elif target_type == "cluster":
            for cid in target_ids:
                self.core.semantic_mapper.promote_cluster(cid)
        elif target_type == "option_semantic":
            for sem in self.core.semantic_mapper._option_semantics.values():
                if sem.semantic_id in target_ids:
                    self.core.semantic_mapper.promote_option_semantic(sem.concept, sem.option_text)
    
    def _execute_demote(self, action: CurationAction) -> None:
        """Execute a demote action."""
        target_type = action.target_type
        target_ids = action.target_ids
        
        if target_type == "mapping":
            for mid in target_ids:
                self.core.semantic_mapper.suspend_mapping(mid)


def create_curation_engine(core: KnowledgeCore) -> CurationEngine:
    """Create a curation engine."""
    return CurationEngine(core)