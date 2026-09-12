from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from apps.knowledge.core import KnowledgeCore
from apps.knowledge.analytics.health import KnowledgeHealthReport, create_health_report
from apps.knowledge.analytics.curation import CurationEngine, CurationMode, CurationPlan, CurationResult
from apps.knowledge.analytics.schema import SchemaVersionManager, create_schema_manager
from apps.knowledge.analytics.indexes import IndexHealthChecker, create_index_checker
from apps.knowledge.analytics.snapshots import SnapshotManager, create_snapshot_manager
from apps.knowledge.analytics.drift import DriftAnalyzer, create_drift_analyzer
from apps.knowledge.analytics.gaps import GapAnalyzer, create_gap_analyzer


class MaintenanceMode(str, Enum):
    """Maintenance operation modes."""
    ANALYZE_ONLY = "analyze_only"
    SAFE_CLEANUP = "safe_cleanup"
    FULL_CURATE = "full_curate"


@dataclass
class MaintenanceResult:
    """Result of a maintenance run."""
    mode: MaintenanceMode
    timestamp: str
    health_report: KnowledgeHealthReport | None = None
    curation_plan: CurationPlan | None = None
    curation_result: CurationResult | None = None
    schema_check: dict[str, Any] | None = None
    index_rebuild: dict[str, Any] | None = None
    snapshot_created: str | None = None
    drift_alerts: list[dict[str, Any]] = field(default_factory=list)
    gap_analysis: dict[str, Any] | None = None
    errors: list[str] = field(default_factory=list)
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode.value,
            "timestamp": self.timestamp,
            "health_report": self.health_report.to_dict() if self.health_report else None,
            "curation_plan": self.curation_plan.to_dict() if self.curation_plan else None,
            "curation_result": self.curation_result.to_dict() if self.curation_result else None,
            "schema_check": self.schema_check,
            "index_rebuild": self.index_rebuild,
            "snapshot_created": self.snapshot_created,
            "drift_alerts": self.drift_alerts,
            "gap_analysis": self.gap_analysis,
            "errors": self.errors,
        }
    
    def to_text(self) -> str:
        lines = [
            "MAINTENANCE RESULT",
            "==================",
            "",
            f"Mode: {self.mode.value}",
            f"Timestamp: {self.timestamp}",
            "",
        ]
        
        if self.health_report:
            lines.append(f"Overall Health: {self.health_report.overall_health}")
            # Sum only top-level count fields (exclude nested dicts and estimated_memory_bytes)
            count_fields = ["facts", "rules", "mappings", "patterns", "clusters", "aliases", 
                          "option_semantics", "rule_candidates", "entity_candidates", 
                          "fact_requirements", "legacy_qa", "form_patterns", "workflow_patterns"]
            total_items = sum(self.health_report.counts.get(f, 0) for f in count_fields)
            lines.append(f"Total Items: {total_items}")
            lines.append(f"Deterministic Rate: {self.health_report.metrics.deterministic_resolution_rate:.1f}%")
            lines.append(f"Conflicts: {len(self.health_report.conflicts)}")
            lines.append(f"Duplicates: {len(self.health_report.duplicate_groups)}")
            lines.append(f"Orphans: {len(self.health_report.orphans)}")
            lines.append("")
        
        if self.curation_plan:
            lines.append(f"Curation Actions Planned: {len(self.curation_plan.actions)}")
            auto_actions = sum(1 for a in self.curation_plan.actions if a.auto_allowed)
            lines.append(f"  Auto-allowed: {auto_actions}")
            lines.append(f"  Manual review: {len(self.curation_plan.actions) - auto_actions}")
            lines.append("")
        
        if self.curation_result:
            lines.append(f"Actions Executed: {len(self.curation_result.executed_actions)}")
            lines.append(f"Actions Failed: {len(self.curation_result.failed_actions)}")
            if self.curation_result.backup_path:
                lines.append(f"Backup: {self.curation_result.backup_path}")
            lines.append("")
        
        if self.schema_check:
            lines.append(f"Schema Compatible: {self.schema_check.get('compatible', 'unknown')}")
            if self.schema_check.get("incompatible_stores"):
                for store in self.schema_check["incompatible_stores"]:
                    lines.append(f"  Incompatible: {store['store']} (v{store['current']} -> v{store['expected']})")
            lines.append("")
        
        if self.index_rebuild:
            lines.append(f"Index Rebuilt: {self.index_rebuild.get('rebuilt', False)}")
            health = self.index_rebuild.get("index_health", {})
            if health.get("issue_count", 0) > 0:
                lines.append(f"  Remaining Issues: {health['issue_count']}")
            lines.append("")
        
        if self.snapshot_created:
            lines.append(f"Snapshot Created: {self.snapshot_created}")
            lines.append("")
        
        if self.drift_alerts:
            lines.append("Drift Alerts:")
            for alert in self.drift_alerts:
                lines.append(f"  [{alert['severity'].upper()}] {alert['message']}")
            lines.append("")
        
        if self.gap_analysis:
            summary = self.gap_analysis.get("summary", {})
            lines.append(f"Knowledge Gaps: {summary.get('total_gaps', 0)}")
            lines.append(f"  Priority 1: {summary.get('priority_1_count', 0)}")
            lines.append(f"  Priority 2: {summary.get('priority_2_count', 0)}")
            lines.append("")
        
        if self.errors:
            lines.append("Errors:")
            for err in self.errors:
                lines.append(f"  - {err}")
        
        return "\n".join(lines)


class MaintenanceRunner:
    """Runs periodic knowledge maintenance operations."""
    
    def __init__(self, core: KnowledgeCore) -> None:
        self.core = core
        self.core.initialize()
        self.health_reporter = create_health_report
        self.curation_engine = CurationEngine(core)
        self.schema_manager = SchemaVersionManager(core)
        self.index_checker = IndexHealthChecker(core)
        self.snapshot_manager = SnapshotManager(core)
        self.drift_analyzer = DriftAnalyzer(core)
        self.gap_analyzer = GapAnalyzer(core)
    
    def run_maintenance(
        self, 
        mode: MaintenanceMode = MaintenanceMode.ANALYZE_ONLY,
        create_snapshot: bool = True,
        check_schema: bool = True,
        rebuild_indexes: bool = False,
        check_drift: bool = True,
        analyze_gaps: bool = True,
    ) -> MaintenanceResult:
        """Run a complete maintenance cycle."""
        import time
        timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        
        result = MaintenanceResult(
            mode=mode,
            timestamp=timestamp,
        )
        
        try:
            # 1. Health report
            result.health_report = self.health_reporter(self.core)
            
            # 2. Curation plan
            curation_mode = CurationMode(mode.value)
            result.curation_plan = self.curation_engine.create_plan(curation_mode)
            
            # 3. Execute curation if not ANALYZE_ONLY
            if mode != MaintenanceMode.ANALYZE_ONLY:
                result.curation_result = self.curation_engine.execute_plan(
                    result.curation_plan, 
                    dry_run=(mode == MaintenanceMode.ANALYZE_ONLY)
                )
            
            # 4. Schema check
            if check_schema:
                result.schema_check = self.schema_manager.verify_compatibility()
                
                # Run migrations if needed and in FULL_CURATE
                if mode == MaintenanceMode.FULL_CURATE and not result.schema_check.get("compatible", True):
                    migration_results = self.schema_manager.run_migrations()
                    result.schema_check["migrations"] = migration_results
            
            # 5. Index rebuild
            if rebuild_indexes or (mode == MaintenanceMode.FULL_CURATE):
                result.index_rebuild = self.index_checker.rebuild_indexes()
            
            # 6. Create snapshot
            if create_snapshot:
                snapshot = self.snapshot_manager.create_snapshot(tags=["maintenance", mode.value])
                result.snapshot_created = snapshot.snapshot_id
            
            # 7. Drift analysis
            if check_drift:
                result.drift_alerts = self.drift_analyzer.check_drift_alerts()
            
            # 8. Gap analysis
            if analyze_gaps:
                result.gap_analysis = self.gap_analyzer.generate_roi_report()
            
        except Exception as e:
            result.errors.append(f"Maintenance error: {type(e).__name__}: {e}")
        
        return result
    
    def run_analyze_only(self) -> MaintenanceResult:
        """Run analysis-only maintenance."""
        return self.run_maintenance(MaintenanceMode.ANALYZE_ONLY)
    
    def run_safe_cleanup(self) -> MaintenanceResult:
        """Run safe cleanup maintenance."""
        return self.run_maintenance(MaintenanceMode.SAFE_CLEANUP)
    
    def run_full_curate(self) -> MaintenanceResult:
        """Run full curation maintenance."""
        return self.run_maintenance(
            MaintenanceMode.FULL_CURATE,
            rebuild_indexes=True,
        )


def create_maintenance_runner(core: KnowledgeCore) -> MaintenanceRunner:
    """Create a maintenance runner."""
    return MaintenanceRunner(core)