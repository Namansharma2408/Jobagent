from __future__ import annotations

import json
import sys
from typing import Any

from apps.knowledge.core import KnowledgeCore, get_knowledge_core
from apps.knowledge.analytics.health import KnowledgeHealthReport
from apps.knowledge.analytics.curation import CurationMode, CurationPlan
from apps.knowledge.analytics.maintenance import MaintenanceRunner, MaintenanceMode, MaintenanceResult
from apps.knowledge.analytics.snapshots import SnapshotManager
from apps.knowledge.analytics.drift import DriftAnalyzer
from apps.knowledge.analytics.gaps import GapAnalyzer
from apps.knowledge.analytics.schema import SchemaVersionManager


class KnowledgeAnalyticsCLI:
    """CLI for knowledge analytics and curation."""
    
    def __init__(self, core: KnowledgeCore | None = None) -> None:
        self.core = core or get_knowledge_core()
        self.core.initialize()
        self.maintenance_runner = MaintenanceRunner(self.core)
        self.snapshot_manager = SnapshotManager(self.core)
        self.drift_analyzer = DriftAnalyzer(self.core)
        self.gap_analyzer = GapAnalyzer(self.core)
        self.schema_manager = SchemaVersionManager(self.core)
    
    def health(self, format: str = "text") -> str:
        """Show knowledge health report."""
        from apps.knowledge.analytics.health import create_health_report
        report = create_health_report(self.core)
        
        if format == "json":
            return json.dumps(report.to_dict(), indent=2)
        return report.to_text()
    
    def analyze(self, format: str = "text") -> str:
        """Analyze knowledge base (duplicates, conflicts, etc.)."""
        from apps.knowledge.analytics.health import create_health_report
        report = create_health_report(self.core)
        
        if format == "json":
            # Return detailed analysis
            return json.dumps({
                "health": report.to_dict(),
                "duplicates": [g.to_dict() for g in report.duplicate_groups],
                "conflicts": [c.to_dict() for c in report.conflicts],
                "orphans": [o.to_dict() for o in report.orphans],
                "legacy": report.legacy_classifications,
                "quality_distribution": report.quality_distribution,
                "temperature_distribution": report.temperature_distribution,
            }, indent=2)
        
        # Text format with more detail
        lines = [report.to_text(), "", "DETAILED ANALYSIS", "================="]
        
        if report.duplicate_groups:
            lines.append("")
            lines.append("DUPLICATE GROUPS:")
            for g in report.duplicate_groups:
                lines.append(f"  {g.group_type} ({g.match_type}): {g.members}")
        
        if report.conflicts:
            lines.append("")
            lines.append("CONFLICTS:")
            for c in report.conflicts:
                lines.append(f"  {c.conflict_type} [{c.severity}]: {c.description}")
        
        if report.orphans:
            lines.append("")
            lines.append("ORPHANS:")
            for o in report.orphans:
                lines.append(f"  {o.reference_type}: {o.referencing_id} -> {o.referenced_id} ({o.referenced_type})")
        
        return "\n".join(lines)
    
    def curate(self, mode: str = "analyze_only", dry_run: bool = True, format: str = "text") -> str:
        """Run curation."""
        try:
            curation_mode = CurationMode(mode)
        except ValueError:
            return f"Invalid mode: {mode}. Use: analyze_only, safe_cleanup, full_curate"
        
        maintenance_mode = MaintenanceMode(mode)
        result = self.maintenance_runner.run_maintenance(
            maintenance_mode,
            create_snapshot=False,
            check_schema=False,
            rebuild_indexes=False,
            check_drift=False,
            analyze_gaps=False,
        )
        
        if format == "json":
            return json.dumps(result.to_dict(), indent=2)
        
        return result.to_text()
    
    def rebuild_index(self, format: str = "text") -> str:
        """Rebuild resolution indexes."""
        from apps.knowledge.analytics.indexes import IndexHealthChecker
        checker = IndexHealthChecker(self.core)
        result = checker.rebuild_indexes()
        
        if format == "json":
            return json.dumps(result, indent=2)
        
        health = result.get("index_health", {})
        lines = [
            "INDEX REBUILD",
            "=============",
            "",
            f"Rebuilt: {result.get('rebuilt', False)}",
            f"Remaining Issues: {health.get('issue_count', 0)}",
            f"  Missing: {len(health.get('missing_entries', []))}",
            f"  Stale: {len(health.get('stale_entries', []))}",
            f"  Duplicate: {len(health.get('duplicate_entries', []))}",
            f"  Orphaned: {len(health.get('orphaned_entries', []))}",
        ]
        return "\n".join(lines)
    
    def snapshot(self, action: str = "create", snapshot_id: str = "", format: str = "text") -> str:
        """Manage snapshots."""
        if action == "create":
            snapshot = self.snapshot_manager.create_snapshot(tags=["manual"])
            if format == "json":
                return json.dumps({"snapshot_id": snapshot.snapshot_id, "timestamp": snapshot.timestamp}, indent=2)
            return f"Created snapshot: {snapshot.snapshot_id} at {snapshot.timestamp}"
        
        elif action == "list":
            snapshots = self.snapshot_manager.list_snapshots()
            if format == "json":
                return json.dumps(snapshots, indent=2)
            
            lines = ["SNAPSHOTS", "========="]
            for s in snapshots:
                lines.append(f"  {s['snapshot_id']} - {s['timestamp']} (facts: {s['fact_count']}, mappings: {s['mapping_count']}) [{', '.join(s['tags'])}]")
            return "\n".join(lines)
        
        elif action == "diff":
            if not snapshot_id:
                return "Error: snapshot_id required for diff"
            # Need two snapshot IDs - for now show latest vs specified
            snapshots = self.snapshot_manager.list_snapshots()
            if len(snapshots) < 2:
                return "Need at least 2 snapshots for diff"
            
            latest = snapshots[-1]["snapshot_id"]
            diff = self.snapshot_manager.diff_snapshots(snapshot_id, latest)
            if not diff:
                return f"Could not compute diff for {snapshot_id}"
            
            if format == "json":
                return json.dumps(diff.to_dict(), indent=2)
            return diff.to_text()
        
        elif action == "rollback":
            if not snapshot_id:
                return "Error: snapshot_id required for rollback"
            print(f"WARNING: Rolling back to {snapshot_id} will restore knowledge state.")
            print("This is a destructive operation. Are you sure? (yes/no)")
            confirm = input().strip().lower()
            if confirm != "yes":
                return "Rollback cancelled."
            
            result = self.snapshot_manager.rollback_to_snapshot(snapshot_id)
            if format == "json":
                return json.dumps(result, indent=2)
            
            if result.get("success"):
                return f"Rollback successful to {snapshot_id}"
            else:
                return f"Rollback failed: {result.get('error', 'unknown error')}"
        
        elif action == "cleanup":
            deleted = self.snapshot_manager.cleanup_old_snapshots()
            return f"Cleaned up {deleted} old snapshots"
        
        else:
            return f"Unknown snapshot action: {action}. Use: create, list, diff, rollback, cleanup"
    
    def drift(self, days: int = 7, format: str = "text") -> str:
        """Analyze knowledge drift."""
        alerts = self.drift_analyzer.check_drift_alerts(days)
        metrics = self.drift_analyzer.analyze_drift(days)
        distribution = self.drift_analyzer.get_resolution_distribution()
        
        if format == "json":
            return json.dumps({
                "alerts": alerts,
                "metrics": metrics.to_dict(),
                "distribution": distribution.to_dict(),
            }, indent=2)
        
        lines = [
            "KNOWLEDGE DRIFT ANALYSIS",
            "========================",
            "",
            f"Period: {days} days",
            "",
            f"New Mappings: {metrics.new_mappings}",
            f"New Patterns: {metrics.new_patterns}",
            f"New Clusters: {metrics.new_clusters}",
            f"New Conflicts: {metrics.new_conflicts}",
            "",
            "RESOLUTION DISTRIBUTION:",
        ]
        
        for source, pct in distribution.percentages.items():
            lines.append(f"  {source}: {pct:.1f}%")
        
        if alerts:
            lines.append("")
            lines.append("ALERTS:")
            for alert in alerts:
                lines.append(f"  [{alert['severity'].upper()}] {alert['message']}")
        
        return "\n".join(lines)
    
    def gaps(self, format: str = "text") -> str:
        """Analyze knowledge gaps."""
        roi = self.gap_analyzer.generate_roi_report()
        prioritization = self.gap_analyzer.get_learning_prioritization()
        
        if format == "json":
            return json.dumps({"roi": roi, "prioritization": prioritization}, indent=2)
        
        lines = [
            "KNOWLEDGE GAP ANALYSIS",
            "======================",
            "",
            f"Total Gaps: {roi['summary']['total_gaps']}",
            f"Priority 1: {roi['summary']['priority_1_count']}",
            f"Priority 2: {roi['summary']['priority_2_count']}",
            f"Estimated Impact: {roi['summary']['total_estimated_impact']} resolutions",
            f"LLM Calls Avoidable: {roi['summary']['total_llm_calls_avoidable']}",
            "",
            "TOP PRIORITY (P1):",
        ]
        
        for item in roi["top_priority"]:
            lines.append(f"  [{item['type']}] {item['description']}")
            lines.append(f"    Frequency: {item['frequency']}, Impact: {item['impact']}, LLM avoided: {item['llm_avoided']}")
        
        lines.append("")
        lines.append("NEXT PRIORITY (P2):")
        for item in roi["next_priority"]:
            lines.append(f"  [{item['type']}] {item['description']}")
            lines.append(f"    Frequency: {item['frequency']}, Impact: {item['impact']}, LLM avoided: {item['llm_avoided']}")
        
        lines.append("")
        lines.append("LEARNING PRIORITIZATION:")
        lines.append(f"  Rule Gaps: {len(prioritization['rule_gaps'])}")
        lines.append(f"  Entity Gaps: {len(prioritization['entity_gaps'])}")
        lines.append(f"  Fact Gaps: {len(prioritization['fact_gaps'])}")
        
        return "\n".join(lines)
    
    def schema(self, action: str = "check", format: str = "text") -> str:
        """Manage schema versions."""
        if action == "check":
            result = self.schema_manager.verify_compatibility()
            if format == "json":
                return json.dumps(result, indent=2)
            
            lines = [
                "SCHEMA VERSION CHECK",
                "====================",
                "",
                f"Compatible: {result['compatible']}",
                "",
            ]
            
            for name, info in result["details"].items():
                status = "OK" if info["compatible"] else "INCOMPATIBLE"
                lines.append(f"  {name}: v{info['current_version']} -> v{info['expected_version']} [{status}]")
            
            if result["incompatible_stores"]:
                lines.append("")
                lines.append("INCOMPATIBLE STORES:")
                for store in result["incompatible_stores"]:
                    lines.append(f"  {store['store']}: v{store['current']} -> v{store['expected']}")
            
            return "\n".join(lines)
        
        elif action == "migrate":
            result = self.schema_manager.run_migrations()
            if format == "json":
                return json.dumps(result, indent=2)
            
            lines = ["SCHEMA MIGRATIONS", "================="]
            for store, res in result.items():
                lines.append(f"  {store}: {res['status']}")
                if "migrations" in res:
                    for m in res["migrations"]:
                        lines.append(f"    {m['migration']}: {m['status']}")
            return "\n".join(lines)
        
        elif action == "history":
            history = self.schema_manager.get_migration_history()
            if format == "json":
                return json.dumps([m.to_dict() for m in history], indent=2)
            
            lines = ["MIGRATION HISTORY", "================="]
            for m in history:
                lines.append(f"  {m.version}: {m.description} (applied: {m.applied_at})")
            return "\n".join(lines)
        
        else:
            return f"Unknown schema action: {action}. Use: check, migrate, history"
    
    def maintenance(self, mode: str = "analyze_only", format: str = "text") -> str:
        """Run maintenance."""
        try:
            maintenance_mode = MaintenanceMode(mode)
        except ValueError:
            return f"Invalid mode: {mode}. Use: analyze_only, safe_cleanup, full_curate"
        
        result = self.maintenance_runner.run_maintenance(maintenance_mode)
        
        if format == "json":
            return json.dumps(result.to_dict(), indent=2)
        
        return result.to_text()
    
    def inventory(self, format: str = "text") -> str:
        """Show knowledge inventory."""
        from apps.knowledge.analytics.inventory import create_knowledge_inventory
        inventory = create_knowledge_inventory(self.core)
        
        if format == "json":
            return json.dumps(inventory.to_dict(), indent=2)
        
        lines = [
            "KNOWLEDGE INVENTORY",
            "===================",
            "",
            f"Timestamp: {inventory.timestamp}",
            f"Schema Version: {inventory.schema_version}",
            f"Knowledge Version: {inventory.knowledge_version}",
            f"Estimated Memory: {inventory.counts.estimated_memory_bytes / 1024:.1f} KB",
            "",
        ]
        
        counts = inventory.counts.to_dict()
        for key, value in counts.items():
            if key not in ("facts_by_source", "mappings_by_status", "patterns_by_status", 
                          "clusters_by_status", "candidates_by_status"):
                lines.append(f"  {key}: {value}")
        
        lines.append("")
        lines.append("BY SOURCE/STATUS:")
        for key in ["facts_by_source", "mappings_by_status", "patterns_by_status", 
                    "clusters_by_status", "candidates_by_status"]:
            if key in counts:
                lines.append(f"  {key}:")
                for k, v in counts[key].items():
                    lines.append(f"    {k}: {v}")
        
        return "\n".join(lines)


def main():
    """Main CLI entry point."""
    if len(sys.argv) < 2:
        print("Usage: python -m apps.knowledge.analytics.cli <command> [args...]")
        print("Commands: health, analyze, curate, rebuild-index, snapshot, drift, gaps, schema, maintenance, inventory")
        return
    
    cli = KnowledgeAnalyticsCLI()
    command = sys.argv[1]
    
    # Parse simple flags
    format_arg = "text"
    if "--json" in sys.argv:
        format_arg = "json"
        sys.argv.remove("--json")
    
    try:
        if command == "health":
            print(cli.health(format_arg))
        elif command == "analyze":
            print(cli.analyze(format_arg))
        elif command == "curate":
            mode = sys.argv[2] if len(sys.argv) > 2 else "analyze_only"
            dry_run = "--no-dry-run" not in sys.argv
            print(cli.curate(mode, dry_run, format_arg))
        elif command == "rebuild-index":
            print(cli.rebuild_index(format_arg))
        elif command == "snapshot":
            action = sys.argv[2] if len(sys.argv) > 2 else "create"
            snapshot_id = sys.argv[3] if len(sys.argv) > 3 else ""
            print(cli.snapshot(action, snapshot_id, format_arg))
        elif command == "drift":
            days = int(sys.argv[2]) if len(sys.argv) > 2 else 7
            print(cli.drift(days, format_arg))
        elif command == "gaps":
            print(cli.gaps(format_arg))
        elif command == "schema":
            action = sys.argv[2] if len(sys.argv) > 2 else "check"
            print(cli.schema(action, format_arg))
        elif command == "maintenance":
            mode = sys.argv[2] if len(sys.argv) > 2 else "analyze_only"
            print(cli.maintenance(mode, format_arg))
        elif command == "inventory":
            print(cli.inventory(format_arg))
        else:
            print(f"Unknown command: {command}")
            print("Commands: health, analyze, curate, rebuild-index, snapshot, drift, gaps, schema, maintenance, inventory")
    except Exception as e:
        print(f"Error: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()