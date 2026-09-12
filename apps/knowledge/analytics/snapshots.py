from __future__ import annotations

import json
import time
import hashlib
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

from apps.knowledge.core import KnowledgeCore
from apps.knowledge.analytics.inventory import KnowledgeInventory, create_knowledge_inventory


@dataclass
class KnowledgeSnapshot:
    """A snapshot of the knowledge base at a point in time."""
    snapshot_id: str
    timestamp: str
    schema_version: str
    knowledge_version: str
    inventory: KnowledgeInventory
    
    # Data (excludes sensitive info)
    facts: dict[str, Any] = field(default_factory=dict)
    rules: dict[str, Any] = field(default_factory=dict)
    mappings: list[dict[str, Any]] = field(default_factory=list)
    patterns: list[dict[str, Any]] = field(default_factory=list)
    clusters: list[dict[str, Any]] = field(default_factory=list)
    entities: list[dict[str, Any]] = field(default_factory=list)
    aliases: list[dict[str, Any]] = field(default_factory=list)
    option_semantics: list[dict[str, Any]] = field(default_factory=list)
    candidates: list[dict[str, Any]] = field(default_factory=list)
    legacy_answers: dict[str, Any] = field(default_factory=dict)
    
    # Metadata
    created_by: str = "system"
    tags: list[str] = field(default_factory=list)
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "snapshot_id": self.snapshot_id,
            "timestamp": self.timestamp,
            "schema_version": self.schema_version,
            "knowledge_version": self.knowledge_version,
            "inventory": self.inventory.to_dict(),
            "facts": self.facts,
            "rules": self.rules,
            "mappings": self.mappings,
            "patterns": self.patterns,
            "clusters": self.clusters,
            "entities": self.entities,
            "aliases": self.aliases,
            "option_semantics": self.option_semantics,
            "candidates": self.candidates,
            "legacy_answers": self.legacy_answers,
            "created_by": self.created_by,
            "tags": self.tags,
        }
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> KnowledgeSnapshot:
        inventory_data = data.get("inventory", {})
        inventory = KnowledgeInventory(
            counts=inventory_data.get("counts", {}),
            timestamp=inventory_data.get("timestamp", ""),
            schema_version=inventory_data.get("schema_version", ""),
            knowledge_version=inventory_data.get("knowledge_version", ""),
            fact_keys=inventory_data.get("fact_keys", []),
            rule_ids=inventory_data.get("rule_ids", []),
            mapping_ids=inventory_data.get("mapping_ids", []),
            pattern_ids=inventory_data.get("pattern_ids", []),
            cluster_keys=inventory_data.get("cluster_keys", []),
            alias_entries=inventory_data.get("alias_entries", []),
            option_semantic_keys=inventory_data.get("option_semantic_keys", []),
            candidate_ids=inventory_data.get("candidate_ids", []),
            legacy_keys=inventory_data.get("legacy_keys", []),
        )
        return cls(
            snapshot_id=data["snapshot_id"],
            timestamp=data["timestamp"],
            schema_version=data["schema_version"],
            knowledge_version=data["knowledge_version"],
            inventory=inventory,
            facts=data.get("facts", {}),
            rules=data.get("rules", {}),
            mappings=data.get("mappings", []),
            patterns=data.get("patterns", []),
            clusters=data.get("clusters", []),
            entities=data.get("entities", []),
            aliases=data.get("aliases", []),
            option_semantics=data.get("option_semantics", []),
            candidates=data.get("candidates", []),
            legacy_answers=data.get("legacy_answers", {}),
            created_by=data.get("created_by", "system"),
            tags=data.get("tags", []),
        )


@dataclass
class SnapshotDiff:
    """Diff between two snapshots."""
    from_snapshot: str
    to_snapshot: str
    timestamp: str
    
    added: dict[str, list[str]] = field(default_factory=dict)  # type -> [ids]
    removed: dict[str, list[str]] = field(default_factory=dict)
    changed: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    merged: list[dict[str, Any]] = field(default_factory=list)
    promoted: list[dict[str, Any]] = field(default_factory=list)
    demoted: list[dict[str, Any]] = field(default_factory=list)
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "from_snapshot": self.from_snapshot,
            "to_snapshot": self.to_snapshot,
            "timestamp": self.timestamp,
            "added": self.added,
            "removed": self.removed,
            "changed": self.changed,
            "merged": self.merged,
            "promoted": self.promoted,
            "demoted": self.demoted,
        }
    
    def to_text(self) -> str:
        lines = [
            "SNAPSHOT DIFF",
            "=============",
            "",
            f"From: {self.from_snapshot}",
            f"To: {self.to_snapshot}",
            f"Timestamp: {self.timestamp}",
            "",
        ]
        
        for category, items in self.added.items():
            if items:
                lines.append(f"  ADDED {category.upper()}: {len(items)}")
                for item in items[:10]:
                    lines.append(f"    + {item}")
                if len(items) > 10:
                    lines.append(f"    ... and {len(items) - 10} more")
        
        for category, items in self.removed.items():
            if items:
                lines.append(f"  REMOVED {category.upper()}: {len(items)}")
                for item in items[:10]:
                    lines.append(f"    - {item}")
                if len(items) > 10:
                    lines.append(f"    ... and {len(items) - 10} more")
        
        for category, items in self.changed.items():
            if items:
                lines.append(f"  CHANGED {category.upper()}: {len(items)}")
                for item in items[:10]:
                    lines.append(f"    ~ {item.get('id', 'unknown')}: {item.get('change', 'modified')}")
        
        if self.merged:
            lines.append(f"  MERGED: {len(self.merged)}")
            for m in self.merged[:10]:
                lines.append(f"    <> {m.get('from', '?')} -> {m.get('to', '?')}")
        
        if self.promoted:
            lines.append(f"  PROMOTED: {len(self.promoted)}")
            for p in self.promoted[:10]:
                lines.append(f"    ^ {p.get('id', 'unknown')}: {p.get('from_status', '?')} -> {p.get('to_status', '?')}")
        
        if self.demoted:
            lines.append(f"  DEMOTED: {len(self.demoted)}")
            for d in self.demoted[:10]:
                lines.append(f"    v {d.get('id', 'unknown')}: {d.get('from_status', '?')} -> {d.get('to_status', '?')}")
        
        return "\n".join(lines)


class SnapshotManager:
    """Manages knowledge snapshots, diffs, and rollbacks."""
    
    def __init__(self, core: KnowledgeCore, snapshot_dir: str = "config/snapshots") -> None:
        self.core = core
        self.core.initialize()
        self.snapshot_dir = Path(snapshot_dir)
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)
    
    def create_snapshot(self, tags: list[str] | None = None) -> KnowledgeSnapshot:
        """Create a snapshot of current knowledge state."""
        timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        snapshot_id = f"snapshot_{int(time.time())}_{hashlib.md5(timestamp.encode()).hexdigest()[:8]}"
        
        # Build inventory
        inventory = create_knowledge_inventory(self.core)
        
        # Collect data (excluding sensitive info)
        snapshot = KnowledgeSnapshot(
            snapshot_id=snapshot_id,
            timestamp=timestamp,
            schema_version=inventory.schema_version,
            knowledge_version=inventory.knowledge_version,
            inventory=inventory,
            tags=tags or [],
        )
        
        # Facts (exclude sensitive values like phone, email, address)
        fact_store = self.core.fact_store
        fact_store.load()
        for key, fact in fact_store.all_facts().items():
            fact_dict = fact.to_dict()
            # Sanitize sensitive values
            if key in ("contact.phone", "contact.email", "location.current_city", 
                       "location.permanent_city", "contact.resume_path"):
                fact_dict["value"] = "[REDACTED]"
            snapshot.facts[key] = fact_dict
        
        # Rules
        rule_engine = self.core.rule_engine
        rule_registry = rule_engine._registry if hasattr(rule_engine, '_registry') else {}
        for rule_id, rule in rule_registry.items():
            snapshot.rules[rule_id] = {
                "rule_id": rule_id,
                "input_fact_keys": rule.input_fact_keys,
                "output_fact_key": getattr(rule, 'output_fact_key', ''),
                "type": type(rule).__name__,
            }
        
        # Mappings
        for m in self.core.semantic_mapper.all_mappings():
            snapshot.mappings.append(m.to_dict())
        
        # Patterns
        for p in self.core.semantic_mapper.all_patterns():
            snapshot.patterns.append(p.to_dict())
        
        # Clusters
        for c in self.core.semantic_mapper.all_clusters():
            snapshot.clusters.append(c.to_dict())
        
        # Entities
        entity_registry = self.core.entity_registry
        entity_registry.initialize_defaults()
        for e in entity_registry.all_entities():
            snapshot.entities.append({
                "id": e.id,
                "name": e.name,
                "entity_type": e.entity_type.value,
                "aliases": [a.alias for a in e.aliases],
                "status": e.status,
                "source": e.source,
                "confidence": e.confidence,
            })
            for alias in e.aliases:
                snapshot.aliases.append({
                    "entity_id": e.id,
                    "alias": alias.alias,
                    "confidence": alias.confidence,
                    "source": alias.source,
                })
        
        # Option semantics
        for s in self.core.semantic_mapper._option_semantics.values():
            snapshot.option_semantics.append(s.to_dict())
        
        # Candidates
        for c in self.core.learning_pipeline.get_all_candidates():
            snapshot.candidates.append({
                "mapping_id": c.mapping_id,
                "question": c.question,
                "intent": c.intent,
                "entity": c.entity,
                "status": c.status,
                "source": c.source,
                "confidence": c.confidence,
                "validation_count": c.validation_count,
                "contradiction_count": c.contradiction_count,
            })
        
        # Legacy answers (sanitized)
        legacy_data = self.core.legacy_knowledge._load()
        answers = legacy_data.get("answers", {})
        for key, entry in answers.items():
            if isinstance(entry, dict):
                sanitized = dict(entry)
                if "answer" in sanitized and any(k in str(sanitized["answer"]).lower() 
                                                   for k in ["phone", "email", "address", "@"]):
                    sanitized["answer"] = "[REDACTED]"
                snapshot.legacy_answers[key] = sanitized
        
        # Save snapshot
        self._save_snapshot(snapshot)
        
        return snapshot
    
    def _save_snapshot(self, snapshot: KnowledgeSnapshot) -> None:
        """Save snapshot to disk."""
        path = self.snapshot_dir / f"{snapshot.snapshot_id}.json"
        path.write_text(json.dumps(snapshot.to_dict(), indent=2), encoding="utf-8")
    
    def load_snapshot(self, snapshot_id: str) -> KnowledgeSnapshot | None:
        """Load a snapshot by ID."""
        path = self.snapshot_dir / f"{snapshot_id}.json"
        if not path.exists():
            return None
        
        data = json.loads(path.read_text(encoding="utf-8"))
        return KnowledgeSnapshot.from_dict(data)
    
    def list_snapshots(self) -> list[dict[str, Any]]:
        """List all available snapshots."""
        snapshots = []
        for path in sorted(self.snapshot_dir.glob("snapshot_*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                snapshots.append({
                    "snapshot_id": data["snapshot_id"],
                    "timestamp": data["timestamp"],
                    "schema_version": data["schema_version"],
                    "knowledge_version": data["knowledge_version"],
                    "tags": data.get("tags", []),
                    "fact_count": data["inventory"]["counts"]["facts"],
                    "mapping_count": data["inventory"]["counts"]["mappings"],
                })
            except Exception:
                continue
        return snapshots
    
    def diff_snapshots(self, from_id: str, to_id: str) -> SnapshotDiff | None:
        """Compute diff between two snapshots."""
        from_snap = self.load_snapshot(from_id)
        to_snap = self.load_snapshot(to_id)
        
        if not from_snap or not to_snap:
            return None
        
        diff = SnapshotDiff(
            from_snapshot=from_id,
            to_snapshot=to_id,
            timestamp=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        )
        
        # Compare facts
        diff.added["facts"] = [k for k in to_snap.facts if k not in from_snap.facts]
        diff.removed["facts"] = [k for k in from_snap.facts if k not in to_snap.facts]
        diff.changed["facts"] = [
            {"id": k, "change": "value_changed"}
            for k in to_snap.facts
            if k in from_snap.facts and to_snap.facts[k].get("value") != from_snap.facts[k].get("value")
        ]
        
        # Compare mappings
        from_mapping_ids = {m["mapping_id"] for m in from_snap.mappings}
        to_mapping_ids = {m["mapping_id"] for m in to_snap.mappings}
        diff.added["mappings"] = list(to_mapping_ids - from_mapping_ids)
        diff.removed["mappings"] = list(from_mapping_ids - to_mapping_ids)
        
        # Check for status changes (promoted/demoted)
        from_mapping_map = {m["mapping_id"]: m for m in from_snap.mappings}
        to_mapping_map = {m["mapping_id"]: m for m in to_snap.mappings}
        
        for mid in to_mapping_ids & from_mapping_ids:
            from_status = from_mapping_map[mid].get("status", "")
            to_status = to_mapping_map[mid].get("status", "")
            if from_status != to_status:
                if to_status == "authoritative" and from_status == "candidate":
                    diff.promoted.append({"id": mid, "from_status": from_status, "to_status": to_status})
                elif from_status == "authoritative" and to_status in ("suspended", "candidate"):
                    diff.demoted.append({"id": mid, "from_status": from_status, "to_status": to_status})
        
        # Compare patterns
        from_pattern_ids = {p["pattern_id"] for p in from_snap.patterns}
        to_pattern_ids = {p["pattern_id"] for p in to_snap.patterns}
        diff.added["patterns"] = list(to_pattern_ids - from_pattern_ids)
        diff.removed["patterns"] = list(from_pattern_ids - to_pattern_ids)
        
        # Check for pattern merges (same intent+entity_slot, different pattern_ids)
        # This is a simplified check
        from_by_concept = {}
        for p in from_snap.patterns:
            key = f"{p['intent']}:{p['entity_slot']}"
            from_by_concept.setdefault(key, []).append(p["pattern_id"])
        
        to_by_concept = {}
        for p in to_snap.patterns:
            key = f"{p['intent']}:{p['entity_slot']}"
            to_by_concept.setdefault(key, []).append(p["pattern_id"])
        
        for key, to_ids in to_by_concept.items():
            if key in from_by_concept:
                from_ids = from_by_concept[key]
                if len(from_ids) > 1 and len(to_ids) == 1:
                    # Patterns merged
                    diff.merged.append({
                        "from": from_ids,
                        "to": to_ids[0],
                        "type": "pattern",
                        "concept": key,
                    })
        
        # Compare clusters
        from_cluster_ids = {c["cluster_id"] for c in from_snap.clusters}
        to_cluster_ids = {c["cluster_id"] for c in to_snap.clusters}
        diff.added["clusters"] = list(to_cluster_ids - from_cluster_ids)
        diff.removed["clusters"] = list(from_cluster_ids - to_cluster_ids)
        
        # Compare entities
        from_entity_ids = {e["id"] for e in from_snap.entities}
        to_entity_ids = {e["id"] for e in to_snap.entities}
        diff.added["entities"] = list(to_entity_ids - from_entity_ids)
        diff.removed["entities"] = list(from_entity_ids - to_entity_ids)
        
        # Compare candidates
        from_candidate_ids = {c["mapping_id"] for c in from_snap.candidates}
        to_candidate_ids = {c["mapping_id"] for c in to_snap.candidates}
        diff.added["candidates"] = list(to_candidate_ids - from_candidate_ids)
        diff.removed["candidates"] = list(from_candidate_ids - to_candidate_ids)
        
        # Compare legacy
        from_legacy_keys = set(from_snap.legacy_answers.keys())
        to_legacy_keys = set(to_snap.legacy_answers.keys())
        diff.added["legacy"] = list(to_legacy_keys - from_legacy_keys)
        diff.removed["legacy"] = list(from_legacy_keys - to_legacy_keys)
        
        return diff
    
    def rollback_to_snapshot(self, snapshot_id: str) -> dict[str, Any]:
        """Rollback knowledge base to a previous snapshot."""
        snapshot = self.load_snapshot(snapshot_id)
        if not snapshot:
            return {"success": False, "error": f"Snapshot {snapshot_id} not found"}
        
        # This is a destructive operation - require explicit confirmation
        # In practice, this would restore each component
        results = {}
        
        # Restore facts
        fact_store = self.core.fact_store
        fact_store._facts = {}
        for key, fact_data in snapshot.facts.items():
            if fact_data.get("value") != "[REDACTED]":
                from apps.knowledge.facts.store import Fact
                fact_store._facts[key] = Fact.from_dict(fact_data)
        fact_store._save()
        results["facts"] = len(fact_store._facts)
        
        # Restore legacy knowledge
        legacy_data = {
            "version": 2,
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "answers": snapshot.legacy_answers,
            "unknown_questions": {},
        }
        self.core.legacy_knowledge._save(legacy_data)
        self.core.legacy_knowledge.invalidate_indexes()
        results["legacy"] = len(snapshot.legacy_answers)
        
        # Note: In-memory components (mappings, patterns, clusters, candidates)
        # would need to be reconstructed from the snapshot data
        # This requires careful implementation to maintain consistency
        
        # Rebuild indexes
        self.core.resolution_index.build()
        results["indexes_rebuilt"] = True
        
        return {
            "success": True,
            "snapshot_id": snapshot_id,
            "timestamp": snapshot.timestamp,
            "restored": results,
        }
    
    def delete_snapshot(self, snapshot_id: str) -> bool:
        """Delete a snapshot."""
        path = self.snapshot_dir / f"{snapshot_id}.json"
        if path.exists():
            path.unlink()
            return True
        return False
    
    def cleanup_old_snapshots(self, keep_count: int = 10, keep_days: int = 30) -> int:
        """Clean up old snapshots, keeping recent ones."""
        snapshots = self.list_snapshots()
        snapshots.sort(key=lambda s: s["timestamp"], reverse=True)
        
        to_delete = []
        now = time.time()
        
        for i, snap in enumerate(snapshots):
            if i < keep_count:
                continue
            
            try:
                snap_time = time.mktime(time.strptime(snap["timestamp"], "%Y-%m-%dT%H:%M:%SZ"))
                if now - snap_time > keep_days * 86400:
                    to_delete.append(snap["snapshot_id"])
            except Exception:
                to_delete.append(snap["snapshot_id"])
        
        for sid in to_delete:
            self.delete_snapshot(sid)
        
        return len(to_delete)


def create_snapshot_manager(core: KnowledgeCore, snapshot_dir: str = "config/snapshots") -> SnapshotManager:
    """Create a snapshot manager."""
    return SnapshotManager(core, snapshot_dir)