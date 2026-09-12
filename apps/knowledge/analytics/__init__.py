from __future__ import annotations

from apps.knowledge.analytics.inventory import KnowledgeInventory, create_knowledge_inventory
from apps.knowledge.analytics.health import KnowledgeHealthReport, create_health_report
from apps.knowledge.analytics.deduplication import DuplicateDetector, create_duplicate_detector
from apps.knowledge.analytics.conflicts import ConflictDetector, create_conflict_detector
from apps.knowledge.analytics.legacy import LegacyAnalyzer, create_legacy_analyzer
from apps.knowledge.analytics.usage import UsageAnalyzer, create_usage_analyzer
from apps.knowledge.analytics.quality import QualityScorer, create_quality_scorer
from apps.knowledge.analytics.curation import CurationEngine, CurationMode, CurationPlan, create_curation_engine
from apps.knowledge.analytics.schema import SchemaVersionManager, Migration, create_schema_manager
from apps.knowledge.analytics.indexes import IndexHealthChecker, create_index_checker
from apps.knowledge.analytics.orphans import OrphanDetector, create_orphan_detector
from apps.knowledge.analytics.snapshots import SnapshotManager, create_snapshot_manager
from apps.knowledge.analytics.drift import DriftAnalyzer, create_drift_analyzer
from apps.knowledge.analytics.gaps import GapAnalyzer, create_gap_analyzer
from apps.knowledge.analytics.maintenance import MaintenanceRunner, MaintenanceMode, create_maintenance_runner
from apps.knowledge.analytics.cli import KnowledgeAnalyticsCLI

__all__ = [
    "KnowledgeInventory",
    "create_knowledge_inventory",
    "KnowledgeHealthReport",
    "create_health_report",
    "DuplicateDetector",
    "create_duplicate_detector",
    "ConflictDetector",
    "create_conflict_detector",
    "LegacyAnalyzer",
    "create_legacy_analyzer",
    "UsageAnalyzer",
    "create_usage_analyzer",
    "QualityScorer",
    "create_quality_scorer",
    "CurationEngine",
    "CurationMode",
    "CurationPlan",
    "create_curation_engine",
    "SchemaVersionManager",
    "Migration",
    "create_schema_manager",
    "IndexHealthChecker",
    "create_index_checker",
    "OrphanDetector",
    "create_orphan_detector",
    "SnapshotManager",
    "create_snapshot_manager",
    "DriftAnalyzer",
    "create_drift_analyzer",
    "GapAnalyzer",
    "create_gap_analyzer",
    "MaintenanceRunner",
    "MaintenanceMode",
    "create_maintenance_runner",
    "KnowledgeAnalyticsCLI",
]