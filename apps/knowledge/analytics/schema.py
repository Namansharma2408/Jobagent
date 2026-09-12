from __future__ import annotations

import json
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Callable

from apps.knowledge.core import KnowledgeCore


@dataclass
class Migration:
    """A schema migration definition."""
    version: str
    description: str
    source_version: str
    target_version: str
    up_function: str  # Name of function to apply migration
    down_function: str | None = None  # Name of function to rollback (optional)
    applied_at: str = ""
    checksum: str = ""  # For idempotency verification
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "description": self.description,
            "source_version": self.source_version,
            "target_version": self.target_version,
            "up_function": self.up_function,
            "down_function": self.down_function,
            "applied_at": self.applied_at,
            "checksum": self.checksum,
        }
    
    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Migration:
        return cls(**data)


@dataclass
class SchemaVersionInfo:
    """Schema version information for a data store."""
    store_name: str
    current_version: str
    expected_version: str
    migrations_applied: list[str] = field(default_factory=list)
    compatible: bool = True
    details: dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "store_name": self.store_name,
            "current_version": self.current_version,
            "expected_version": self.expected_version,
            "migrations_applied": self.migrations_applied,
            "compatible": self.compatible,
            "details": self.details,
        }


class SchemaVersionManager:
    """Manages schema versions and migrations for knowledge stores."""
    
    # Current expected schema versions
    EXPECTED_VERSIONS = {
        "facts": "1.0",
        "knowledge": "2.0",
        "semantic_mappings": "1.0",
        "patterns": "1.0",
        "clusters": "1.0",
        "entities": "1.0",
        "option_semantics": "1.0",
        "candidates": "1.0",
        "learning_stats": "1.0",
    }
    
    def __init__(self, core: KnowledgeCore) -> None:
        self.core = core
        self.core.initialize()
        self._migrations: dict[str, Migration] = {}
        self._migration_functions: dict[str, Callable] = {}
        self._register_default_migrations()
    
    def _register_default_migrations(self) -> None:
        """Register built-in migrations."""
        # Example migration: facts v0 -> v1 (add provenance)
        self.register_migration(Migration(
            version="facts_1.0",
            description="Add provenance tracking to facts",
            source_version="0.9",
            target_version="1.0",
            up_function="migrate_facts_add_provenance",
        ))
        
        # Example migration: knowledge v1 -> v2 (add generated_answers)
        self.register_migration(Migration(
            version="knowledge_2.0",
            description="Add generated_answers and indexes to knowledge store",
            source_version="1.0",
            target_version="2.0",
            up_function="migrate_knowledge_add_generated",
        ))
        
        # Example migration: semantic_mappings v0 -> v1 (add status field)
        self.register_migration(Migration(
            version="semantic_mappings_1.0",
            description="Add status, source, and usage tracking to semantic mappings",
            source_version="0.9",
            target_version="1.0",
            up_function="migrate_semantic_mappings_add_status",
        ))
    
    def register_migration(self, migration: Migration) -> None:
        """Register a migration."""
        self._migrations[migration.version] = migration
    
    def register_migration_function(self, name: str, func: Callable) -> None:
        """Register a migration function implementation."""
        self._migration_functions[name] = func
    
    def get_version_info(self) -> dict[str, SchemaVersionInfo]:
        """Get version info for all stores."""
        info = {}
        
        # Facts store
        info["facts"] = self._check_facts_version()
        
        # Legacy knowledge store
        info["knowledge"] = self._check_knowledge_version()
        
        # Semantic mappings (in-memory, but check persistence if any)
        info["semantic_mappings"] = self._check_semantic_mappings_version()
        
        # Patterns
        info["patterns"] = self._check_patterns_version()
        
        # Clusters
        info["clusters"] = self._check_clusters_version()
        
        # Entities
        info["entities"] = self._check_entities_version()
        
        # Option semantics
        info["option_semantics"] = self._check_option_semantics_version()
        
        # Candidates
        info["candidates"] = self._check_candidates_version()
        
        return info
    
    def _check_facts_version(self) -> SchemaVersionInfo:
        """Check facts store version."""
        fact_store = self.core.fact_store
        fact_store.load()
        data = fact_store._load()
        
        current_version = str(data.get("version", 1))
        expected = self.EXPECTED_VERSIONS["facts"]
        
        # Check if provenance exists on facts
        has_provenance = False
        for fact_data in data.get("facts", {}).values():
            if isinstance(fact_data, dict) and "provenance" in fact_data:
                has_provenance = True
                break
        
        return SchemaVersionInfo(
            store_name="facts",
            current_version=current_version,
            expected_version=expected,
            compatible=has_provenance and current_version == expected,
            details={"has_provenance": has_provenance, "fact_count": len(data.get("facts", {}))},
        )
    
    def _check_knowledge_version(self) -> SchemaVersionInfo:
        """Check legacy knowledge store version."""
        legacy_data = self.core.legacy_knowledge._load()
        current_version = str(legacy_data.get("version", 1))
        expected = self.EXPECTED_VERSIONS["knowledge"]
        
        has_generated = "generated_answers" in legacy_data
        has_indexes = "_index_built" in legacy_data or any(
            k.startswith("_index") for k in legacy_data.keys()
        )
        
        return SchemaVersionInfo(
            store_name="knowledge",
            current_version=current_version,
            expected_version=expected,
            compatible=current_version == expected,
            details={
                "has_generated_answers": has_generated,
                "has_indexes": has_indexes,
                "answer_count": len(legacy_data.get("answers", {})),
            },
        )
    
    def _check_semantic_mappings_version(self) -> SchemaVersionInfo:
        """Check semantic mappings version (in-memory)."""
        mappings = self.core.semantic_mapper.all_mappings()
        has_status = all(hasattr(m, 'status') for m in mappings)
        has_source = all(hasattr(m, 'source') for m in mappings)
        has_usage = all(hasattr(m, 'usage_count') for m in mappings)
        
        return SchemaVersionInfo(
            store_name="semantic_mappings",
            current_version="1.0" if (has_status and has_source and has_usage) else "0.9",
            expected_version=self.EXPECTED_VERSIONS["semantic_mappings"],
            compatible=has_status and has_source and has_usage,
            details={
                "mapping_count": len(mappings),
                "has_status": has_status,
                "has_source": has_source,
                "has_usage": has_usage,
            },
        )
    
    def _check_patterns_version(self) -> SchemaVersionInfo:
        """Check question patterns version."""
        patterns = self.core.semantic_mapper.all_patterns()
        has_status = all(hasattr(p, 'status') for p in patterns)
        has_entity_slot = all(hasattr(p, 'entity_slot') for p in patterns)
        has_evidence = all(hasattr(p, 'evidence') for p in patterns)
        
        return SchemaVersionInfo(
            store_name="patterns",
            current_version="1.0" if (has_status and has_entity_slot and has_evidence) else "0.9",
            expected_version=self.EXPECTED_VERSIONS["patterns"],
            compatible=has_status and has_entity_slot and has_evidence,
            details={
                "pattern_count": len(patterns),
                "has_status": has_status,
                "has_entity_slot": has_entity_slot,
                "has_evidence": has_evidence,
            },
        )
    
    def _check_clusters_version(self) -> SchemaVersionInfo:
        """Check semantic clusters version."""
        clusters = self.core.semantic_mapper.all_clusters()
        has_status = all(hasattr(c, 'status') for c in clusters)
        has_promoted_at = all(hasattr(c, 'promoted_at') for c in clusters)
        
        return SchemaVersionInfo(
            store_name="clusters",
            current_version="1.0" if (has_status and has_promoted_at) else "0.9",
            expected_version=self.EXPECTED_VERSIONS["clusters"],
            compatible=has_status and has_promoted_at,
            details={
                "cluster_count": len(clusters),
                "has_status": has_status,
                "has_promoted_at": has_promoted_at,
            },
        )
    
    def _check_entities_version(self) -> SchemaVersionInfo:
        """Check entities version."""
        entities = self.core.entity_registry.all_entities()
        has_status = all(hasattr(e, 'status') for e in entities)
        has_alias_usage = all(hasattr(a, 'usage_count') for e in entities for a in e.aliases)
        
        return SchemaVersionInfo(
            store_name="entities",
            current_version="1.0" if (has_status and has_alias_usage) else "0.9",
            expected_version=self.EXPECTED_VERSIONS["entities"],
            compatible=has_status and has_alias_usage,
            details={
                "entity_count": len(entities),
                "has_status": has_status,
                "has_alias_usage": has_alias_usage,
            },
        )
    
    def _check_option_semantics_version(self) -> SchemaVersionInfo:
        """Check option semantics version."""
        semantics = list(self.core.semantic_mapper._option_semantics.values())
        has_status = all(hasattr(s, 'status') for s in semantics)
        has_usage = all(hasattr(s, 'usage_count') for s in semantics)
        
        return SchemaVersionInfo(
            store_name="option_semantics",
            current_version="1.0" if (has_status and has_usage) else "0.9",
            expected_version=self.EXPECTED_VERSIONS["option_semantics"],
            compatible=has_status and has_usage,
            details={
                "semantic_count": len(semantics),
                "has_status": has_status,
                "has_usage": has_usage,
            },
        )
    
    def _check_candidates_version(self) -> SchemaVersionInfo:
        """Check learning candidates version."""
        candidates = self.core.learning_pipeline.get_all_candidates()
        has_status = all(hasattr(c, 'status') for c in candidates)
        has_evidence = all(hasattr(c, 'evidence') for c in candidates)
        has_validation_count = all(hasattr(c, 'validation_count') for c in candidates)
        
        return SchemaVersionInfo(
            store_name="candidates",
            current_version="1.0" if (has_status and has_evidence and has_validation_count) else "0.9",
            expected_version=self.EXPECTED_VERSIONS["candidates"],
            compatible=has_status and has_evidence and has_validation_count,
            details={
                "candidate_count": len(candidates),
                "has_status": has_status,
                "has_evidence": has_evidence,
                "has_validation_count": has_validation_count,
            },
        )
    
    def run_migrations(self, store_names: list[str] | None = None) -> dict[str, Any]:
        """Run pending migrations for specified stores."""
        results = {}
        version_info = self.get_version_info()
        
        for store_name, info in version_info.items():
            if store_names and store_name not in store_names:
                continue
            
            if info.compatible:
                results[store_name] = {"status": "up_to_date", "version": info.current_version}
                continue
            
            # Find applicable migrations
            applicable = self._find_applicable_migrations(store_name, info.current_version)
            
            if not applicable:
                results[store_name] = {
                    "status": "no_migration_path",
                    "current_version": info.current_version,
                    "expected_version": info.expected_version,
                }
                continue
            
            # Apply migrations in order
            store_results = []
            for migration in applicable:
                try:
                    result = self._apply_migration(migration)
                    store_results.append({"migration": migration.version, "status": "success", "result": result})
                except Exception as e:
                    store_results.append({"migration": migration.version, "status": "failed", "error": str(e)})
                    break
            
            results[store_name] = {
                "status": "completed" if all(r["status"] == "success" for r in store_results) else "partial",
                "migrations": store_results,
            }
        
        return results
    
    def _find_applicable_migrations(self, store_name: str, current_version: str) -> list[Migration]:
        """Find migrations applicable to a store."""
        applicable = []
        for migration in self._migrations.values():
            # Check if migration is for this store
            if not migration.version.startswith(store_name + "_"):
                continue
            # Check if source version matches
            if migration.source_version == current_version:
                applicable.append(migration)
        
        # Sort by version
        applicable.sort(key=lambda m: m.version)
        return applicable
    
    def _apply_migration(self, migration: Migration) -> dict[str, Any]:
        """Apply a single migration."""
        func = self._migration_functions.get(migration.up_function)
        if not func:
            raise ValueError(f"Migration function {migration.up_function} not registered")
        
        # Backup before migration
        backup_path = self._create_migration_backup(migration.version)
        
        # Apply migration
        result = func(self.core)
        
        # Record migration
        migration.applied_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self._record_migration(migration)
        
        return {"backup": backup_path, "result": result}
    
    def _create_migration_backup(self, migration_version: str) -> str:
        """Create backup before migration."""
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        backup_dir = Path(f"config/backups/migration_{migration_version}_{timestamp}")
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Backup all relevant files
        for path_attr in ["facts_path", "knowledge_path", "profile_path"]:
            path = getattr(self.core, path_attr, None)
            if path and Path(path).exists():
                import shutil
                shutil.copy2(path, backup_dir / Path(path).name)
        
        return str(backup_dir)
    
    def _record_migration(self, migration: Migration) -> None:
        """Record applied migration in a registry file."""
        registry_path = Path("config/migrations_registry.json")
        registry = {}
        
        if registry_path.exists():
            try:
                registry = json.loads(registry_path.read_text(encoding="utf-8"))
            except Exception:
                registry = {}
        
        if "applied" not in registry:
            registry["applied"] = []
        
        registry["applied"].append(migration.to_dict())
        registry["last_updated"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        
        registry_path.parent.mkdir(parents=True, exist_ok=True)
        registry_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    
    def get_migration_history(self) -> list[Migration]:
        """Get history of applied migrations."""
        registry_path = Path("config/migrations_registry.json")
        if not registry_path.exists():
            return []
        
        try:
            registry = json.loads(registry_path.read_text(encoding="utf-8"))
            return [Migration.from_dict(m) for m in registry.get("applied", [])]
        except Exception:
            return []
    
    def verify_compatibility(self) -> dict[str, Any]:
        """Verify all stores are compatible with current code."""
        version_info = self.get_version_info()
        
        all_compatible = all(info.compatible for info in version_info.values())
        incompatible = [
            {"store": name, "current": info.current_version, "expected": info.expected_version, "details": info.details}
            for name, info in version_info.items() if not info.compatible
        ]
        
        return {
            "compatible": all_compatible,
            "incompatible_stores": incompatible,
            "details": {name: info.to_dict() for name, info in version_info.items()},
        }


def create_schema_manager(core: KnowledgeCore) -> SchemaVersionManager:
    """Create a schema version manager."""
    return SchemaVersionManager(core)