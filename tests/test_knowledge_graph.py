"""Regression tests for the JobAgent knowledge-graph indexer.

These tests cover graph *integrity* (discovery, edges, links, freshness,
determinism, exclusions, safety). They deliberately do not try to judge
whether the curated prose is good — that is a manual review.

The indexer module is loaded from its path so the test does not depend on
``scripts/`` being an importable package.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "knowledge_graph.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("kg_under_test", SCRIPT_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["kg_under_test"] = module
    spec.loader.exec_module(module)
    return module


kg = _load_module()


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def index():
    return kg.build_index()


CURATED_STUBS = (
    "START_HERE.md",
    "SYSTEM_MAP.md",
    "ARCHITECTURE.md",
    "DATA_MODEL.md",
    "EXECUTION_FLOWS.md",
    "SOURCE_REGISTRY.md",
    "TESTING_MAP.md",
    "SAFETY_AND_POLICIES.md",
    "FAILURE_MODES.md",
    "KNOWN_ISSUES.md",
    "CHANGELOG.md",
    "KNOWLEDGE_GRAPH_IMPLEMENTATION_REPORT.md",
    "decisions/INDEX.md",
    "systems/Browser.md",
    "systems/Discovery.md",
    "systems/Applications.md",
    "systems/Persistence.md",
    "systems/Pacing-and-Retries.md",
    "systems/Knowledge-and-Answers.md",
    "sources/LinkedIn.md",
    "sources/Indeed.md",
    "sources/ATS-Providers.md",
)


@pytest.fixture()
def sandbox(tmp_path, monkeypatch):
    """A throwaway copy of the repository used for build/check tests.

    The real repository is never modified by these tests.
    """
    root = tmp_path / "repo"
    root.mkdir()
    (root / "apps").mkdir()
    (root / "apps" / "pkg").mkdir()
    (root / "apps" / "pkg" / "__init__.py").write_text("", encoding="utf-8")
    (root / "apps" / "pkg" / "core.py").write_text(
        '"""Core module."""\n\n'
        "import os\n\n"
        "from apps.pkg import helper\n\n"
        "NAME = 'x'\n\n"
        "def run():\n"
        "    return helper.go()\n",
        encoding="utf-8",
    )
    (root / "apps" / "pkg" / "helper.py").write_text(
        '"""Helper module."""\n\n'
        "def go():\n"
        "    return 1\n",
        encoding="utf-8",
    )
    (root / "tests").mkdir()
    (root / "tests" / "test_core.py").write_text(
        "from apps.pkg.core import run\n\n\ndef test_run():\n    assert run() == 1\n",
        encoding="utf-8",
    )
    (root / "venv").mkdir()
    (root / "venv" / "ignored.py").write_text("x = 1\n", encoding="utf-8")
    (root / "__pycache__").mkdir()
    (root / "__pycache__" / "junk.py").write_text("x = 1\n", encoding="utf-8")

    # Minimal curated notes so the generated links resolve in the sandbox.
    for name in CURATED_STUBS:
        target = root / "docs" / "knowledge_graph" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"---\nkind: stub\ngenerated: false\n---\n\n# {name}\n", encoding="utf-8")

    monkeypatch.setattr(kg, "REPO_ROOT", root)
    monkeypatch.setattr(kg, "VAULT_ROOT", root)
    monkeypatch.setattr(kg, "KG_DIR", root / "docs" / "knowledge_graph")
    monkeypatch.setattr(kg, "GENERATED_DIR", root / "docs" / "knowledge_graph" / "generated")
    monkeypatch.setattr(kg, "MODULES_DIR", root / "docs" / "knowledge_graph" / "generated" / "modules")
    monkeypatch.setattr(kg, "MANIFEST_PATH", root / "docs" / "knowledge_graph" / "generated" / "manifest.json")
    return root


# ---------------------------------------------------------------------------
# 1. Python modules are discovered correctly
# ---------------------------------------------------------------------------


def test_python_modules_discovered(index):
    assert "apps/discovery/sources/engine.py" in index.files
    assert "main.py" in index.files
    assert "tests/test_discovery_engine.py" in index.files
    assert index.files["apps/discovery/sources/engine.py"].language == "python"
    assert index.files["apps/discovery/sources/engine.py"].extraction == "exact"


def test_tests_are_classified_as_tests(index):
    assert index.files["tests/test_discovery_engine.py"].kind == "test"
    assert index.files["apps/discovery/sources/engine.py"].kind == "module"
    assert index.files["scripts/health_check_career_pages.py"].kind == "script"


# ---------------------------------------------------------------------------
# 2. First-party imports become graph edges
# ---------------------------------------------------------------------------


def test_first_party_imports_become_edges(index):
    facts = index.files["apps/discovery/sources/engine.py"]
    assert "apps/discovery/sources/registry.py" in facts.imports
    assert "apps/discovery/models.py" in facts.imports
    assert "apps/discovery/ats/base.py" in facts.imports


def test_third_party_imports_are_not_edges(index):
    facts = index.files["apps/discovery/sources/engine.py"]
    assert not any(target.startswith("django/") for target in facts.imports)
    assert not any(target.startswith("requests") for target in facts.imports)


def test_dependents_are_the_reverse_of_imports(index):
    dependents = index.dependents("apps/discovery/providers/base.py")
    assert "apps/discovery/ats/base.py" in dependents


# ---------------------------------------------------------------------------
# 3. Classes and functions are indexed
# ---------------------------------------------------------------------------


def test_classes_and_functions_are_indexed(index):
    facts = index.files["apps/discovery/sources/engine.py"]
    names = {symbol.name for symbol in facts.symbols}
    assert "DiscoveryEngine" in names
    assert "select_sources" in names or "validate_report" in names


def test_public_entry_points_detected(index):
    facts = index.files["apps/discovery/sources/engine.py"]
    entry_names = {entry["name"] for entry in facts.entry_points}
    assert "DiscoveryEngine" in entry_names


def test_django_models_are_detected(index):
    facts = index.files["apps/discovery/models.py"]
    tables = {model.get("db_table") for model in facts.models}
    assert "discovered_jobs" in tables


def test_management_commands_are_registered_entry_points(index):
    facts = index.files["apps/discovery/management/commands/ats_discover.py"]
    kinds = {entry["kind"] for entry in facts.entry_points}
    assert "management_command" in kinds


# ---------------------------------------------------------------------------
# 4. Test files map to source modules
# ---------------------------------------------------------------------------


def test_test_files_map_to_modules(index):
    modules = index.modules_for_test("tests/test_discovery_engine.py")
    assert "apps/discovery/sources/engine.py" in modules


def test_related_tests_for_a_module(index):
    tests = index.tests_for("apps/discovery/sources/engine.py")
    assert "tests/test_discovery_engine.py" in tests


# ---------------------------------------------------------------------------
# 5. Path-derived note identifiers are unique
# ---------------------------------------------------------------------------


def test_note_ids_are_unique(index):
    ids = list(index.note_ids.values())
    assert len(ids) == len(set(ids))


def test_note_id_is_path_derived(index):
    assert index.note_ids["apps/browser/manager.py"] == "apps__browser__manager"
    assert index.note_ids["apps/discovery/sources/engine.py"] == (
        "apps__discovery__sources__engine"
    )


def test_collisions_are_detected_and_resolved():
    index = kg.build_index()
    for collision in index.collisions:
        ids = [index.note_ids[p] for p in collision["paths"]]
        assert len(set(ids)) == len(ids)
        assert all(note_id != collision["base"] for note_id in ids)


# ---------------------------------------------------------------------------
# 6. Internal links resolve
# ---------------------------------------------------------------------------


def test_generated_links_resolve():
    index = kg.build_index()
    outputs = kg.generated_outputs(index)
    unresolved, ambiguous = kg.validate_links(index)
    assert unresolved == []
    assert ambiguous == []
    assert outputs


def test_curated_notes_exist_for_every_linked_note():
    kg_dir = REPO_ROOT / "docs" / "knowledge_graph"
    required = [
        "START_HERE.md",
        "SYSTEM_MAP.md",
        "ARCHITECTURE.md",
        "DATA_MODEL.md",
        "EXECUTION_FLOWS.md",
        "SOURCE_REGISTRY.md",
        "TESTING_MAP.md",
        "SAFETY_AND_POLICIES.md",
        "FAILURE_MODES.md",
        "KNOWN_ISSUES.md",
        "CHANGELOG.md",
        "KNOWLEDGE_GRAPH_IMPLEMENTATION_REPORT.md",
        "decisions/INDEX.md",
        "systems/Browser.md",
        "systems/Discovery.md",
        "systems/Applications.md",
        "systems/Persistence.md",
        "systems/Pacing-and-Retries.md",
        "systems/Knowledge-and-Answers.md",
        "sources/LinkedIn.md",
        "sources/Indeed.md",
        "sources/ATS-Providers.md",
    ]
    for name in required:
        assert (kg_dir / name).is_file(), f"missing curated note: {name}"


def test_no_note_is_isolated():
    """Every note must link somewhere — no orphan file summaries."""
    import re

    kg_dir = REPO_ROOT / "docs" / "knowledge_graph"
    pattern = re.compile(r"\[\[([^\]|#]+)")
    orphans = [
        str(path.relative_to(REPO_ROOT))
        for path in sorted(kg_dir.rglob("*.md"))
        if not pattern.findall(path.read_text(encoding="utf-8"))
    ]
    assert orphans == []


def test_curated_notes_are_reachable_from_start_here():
    """START_HERE must link into every curated area of the vault."""
    import re

    kg_dir = REPO_ROOT / "docs" / "knowledge_graph"
    start = (kg_dir / "START_HERE.md").read_text(encoding="utf-8")
    targets = {m.strip() for m in re.findall(r"\[\[([^\]|#]+)", start)}
    for expected in (
        "docs/knowledge_graph/SYSTEM_MAP",
        "docs/knowledge_graph/ARCHITECTURE",
        "docs/knowledge_graph/EXECUTION_FLOWS",
        "docs/knowledge_graph/DATA_MODEL",
        "docs/knowledge_graph/SOURCE_REGISTRY",
        "docs/knowledge_graph/SAFETY_AND_POLICIES",
        "docs/knowledge_graph/FAILURE_MODES",
        "docs/knowledge_graph/KNOWN_ISSUES",
        "docs/knowledge_graph/TESTING_MAP",
        "docs/knowledge_graph/decisions/INDEX",
        "docs/knowledge_graph/generated/INDEX",
        "docs/knowledge_graph/systems/Browser",
        "docs/knowledge_graph/systems/Discovery",
        "docs/knowledge_graph/systems/Applications",
        "docs/knowledge_graph/systems/Persistence",
        "docs/knowledge_graph/systems/Pacing-and-Retries",
        "docs/knowledge_graph/systems/Knowledge-and-Answers",
        "docs/knowledge_graph/sources/LinkedIn",
        "docs/knowledge_graph/sources/Indeed",
        "docs/knowledge_graph/sources/ATS-Providers",
    ):
        assert expected in targets, f"START_HERE does not link to {expected}"


# ---------------------------------------------------------------------------
# 7. Excluded directories are not indexed
# ---------------------------------------------------------------------------


def test_excluded_directories_are_not_indexed(index):
    for path in index.files:
        assert not path.startswith("venv/")
        assert not path.startswith(".venv/")
        assert not path.startswith("node_modules/")
        assert "__pycache__" not in path
        assert not path.startswith("data/")
        assert not path.startswith("logs/")
        assert not path.startswith("docs/knowledge_graph/")


def test_excluded_config_files_are_not_indexed():
    index = kg.build_index()
    for path in index.config_files:
        assert path in kg.CONFIG_ALLOWLIST
    assert "config/profile.json" not in index.files
    assert "config/knowledge.json" not in index.files
    assert ".env" not in index.files


def test_env_file_is_never_scanned():
    index = kg.build_index()
    assert not any(path.endswith(".env") for path in index.files)


# ---------------------------------------------------------------------------
# 8-9. Freshness: changed hash and deleted source
# ---------------------------------------------------------------------------


def test_changed_source_hash_causes_freshness_failure(sandbox, capsys):
    args = kg.build_parser().parse_args(["build"])
    kg.command_build(args)
    assert kg.command_check(args) == 0

    source = sandbox / "apps" / "pkg" / "core.py"
    source.write_text(source.read_text(encoding="utf-8") + "\n# changed\n", encoding="utf-8")

    assert kg.command_check(args) == 1
    output = capsys.readouterr().out
    assert "stale" in output


def test_deleted_source_is_reported(sandbox, capsys):
    args = kg.build_parser().parse_args(["build"])
    kg.command_build(args)
    assert kg.command_check(args) == 0

    (sandbox / "apps" / "pkg" / "helper.py").unlink()
    assert kg.command_check(args) == 1
    output = capsys.readouterr().out
    assert "stale generated note" in output or "deleted" in output


def test_missing_generated_note_is_reported(sandbox):
    args = kg.build_parser().parse_args(["build"])
    kg.command_build(args)
    note = sandbox / "docs" / "knowledge_graph" / "generated" / "modules"
    for path in note.glob("*.md"):
        path.unlink()
    assert kg.command_check(args) == 1


# ---------------------------------------------------------------------------
# 10. Determinism
# ---------------------------------------------------------------------------


def test_build_is_deterministic(sandbox):
    args = kg.build_parser().parse_args(["build"])
    kg.command_build(args)
    generated = sandbox / "docs" / "knowledge_graph" / "generated"
    first = {
        path.relative_to(generated).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(generated.rglob("*"))
        if path.is_file()
    }
    kg.command_build(args)
    second = {
        path.relative_to(generated).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(generated.rglob("*"))
        if path.is_file()
    }
    assert first == second
    assert first


def test_generated_notes_contain_no_timestamps(sandbox):
    args = kg.build_parser().parse_args(["build"])
    kg.command_build(args)
    generated = sandbox / "docs" / "knowledge_graph" / "generated"
    for path in generated.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        assert "generated_at" not in text
        assert "updated_at" not in text


# ---------------------------------------------------------------------------
# 11. Curated notes are preserved
# ---------------------------------------------------------------------------


def test_build_never_writes_curated_notes(sandbox):
    curated = sandbox / "docs" / "knowledge_graph" / "START_HERE.md"
    curated.parent.mkdir(parents=True, exist_ok=True)
    curated.write_text("# curated\n", encoding="utf-8")
    curated_dir = sandbox / "docs" / "knowledge_graph" / "systems"
    curated_dir.mkdir(parents=True, exist_ok=True)
    (curated_dir / "Browser.md").write_text("# browser curated\n", encoding="utf-8")

    args = kg.build_parser().parse_args(["build"])
    kg.command_build(args)

    assert curated.read_text(encoding="utf-8") == "# curated\n"
    assert (curated_dir / "Browser.md").read_text(encoding="utf-8") == "# browser curated\n"


def test_generator_refuses_to_write_outside_generated_dir():
    with pytest.raises(RuntimeError):
        kg._guard_output("docs/knowledge_graph/START_HERE.md")
    with pytest.raises(RuntimeError):
        kg._guard_output("apps/browser/manager.py")
    kg._guard_output("docs/knowledge_graph/generated/INDEX.md")


def test_real_repository_curated_notes_are_not_generated():
    generated = REPO_ROOT / "docs" / "knowledge_graph" / "generated"
    curated = REPO_ROOT / "docs" / "knowledge_graph"
    for path in curated.rglob("*.md"):
        if generated in path.parents:
            continue
        text = path.read_text(encoding="utf-8")
        assert "generated: true" not in text.split("---")[1] if "---" in text else True


# ---------------------------------------------------------------------------
# 12. Malformed / unsupported sources produce a diagnostic
# ---------------------------------------------------------------------------


def test_malformed_python_produces_a_diagnostic(sandbox, capsys):
    broken = sandbox / "apps" / "pkg" / "broken.py"
    broken.write_text("def (:\n", encoding="utf-8")
    index = kg.build_index()
    assert "apps/pkg/broken.py" in {failure["path"] for failure in index.parse_failures}
    facts = index.files["apps/pkg/broken.py"]
    assert facts.extraction == "approximate"
    assert facts.limitations


def test_unsupported_language_is_reported_as_approximate(sandbox):
    script = sandbox / "scripts_dir"
    script.mkdir()
    (script / "tool.js").write_text(
        "import x from 'y';\nfunction go() { return 1; }\n", encoding="utf-8"
    )
    facts = kg.analyse_approximate("scripts_dir/tool.js", "import x from 'y';\n")
    assert facts.extraction == "approximate"
    assert "approximate" in facts.limitations.lower()


def test_report_lists_extraction_limitations(capsys):
    args = kg.build_parser().parse_args(["report"])
    kg.command_report(args)
    output = capsys.readouterr().out
    assert "Indexer limitations" in output
    assert "approximate" in output


# ---------------------------------------------------------------------------
# 13. `check` does not write files
# ---------------------------------------------------------------------------


def test_check_does_not_write_files(sandbox):
    args = kg.build_parser().parse_args(["build"])
    kg.command_build(args)
    generated = sandbox / "docs" / "knowledge_graph" / "generated"
    before = {
        path.relative_to(generated).as_posix(): path.read_bytes()
        for path in sorted(generated.rglob("*"))
        if path.is_file()
    }
    before_mtimes = {
        path.relative_to(generated).as_posix(): path.stat().st_mtime_ns
        for path in sorted(generated.rglob("*"))
        if path.is_file()
    }
    kg.command_check(args)
    after = {
        path.relative_to(generated).as_posix(): path.read_bytes()
        for path in sorted(generated.rglob("*"))
        if path.is_file()
    }
    after_mtimes = {
        path.relative_to(generated).as_posix(): path.stat().st_mtime_ns
        for path in sorted(generated.rglob("*"))
        if path.is_file()
    }
    assert before == after
    assert before_mtimes == after_mtimes


# ---------------------------------------------------------------------------
# 14. Path traversal is rejected
# ---------------------------------------------------------------------------


def test_show_rejects_path_traversal(capsys):
    args = kg.build_parser().parse_args(["show", "../../etc/passwd"])
    assert kg.command_show(args) == 2
    assert "escapes the repository" in capsys.readouterr().out


def test_show_rejects_absolute_outside_path(capsys):
    args = kg.build_parser().parse_args(["show", "/etc/passwd"])
    assert kg.command_show(args) == 2


def test_show_accepts_a_valid_repository_path(capsys):
    args = kg.build_parser().parse_args(["show", "apps/browser/manager.py"])
    assert kg.command_show(args) == 0
    output = capsys.readouterr().out
    assert "apps/browser/manager.py" in output
    assert "Dependencies" in output
    assert "Related tests" in output


# ---------------------------------------------------------------------------
# 15. The generator never launches a browser or submits an application
# ---------------------------------------------------------------------------


def test_generator_source_contains_no_browser_or_submit_calls():
    text = SCRIPT_PATH.read_text(encoding="utf-8")
    for forbidden in (
        "playwright",
        "sync_playwright",
        "subprocess",
        "requests.get",
        "urlopen",
        "django.setup",
        "os.system",
    ):
        assert forbidden not in text, f"generator must not use {forbidden}"


def test_generator_does_not_import_jobagent_modules():
    text = SCRIPT_PATH.read_text(encoding="utf-8")
    for forbidden in (
        "from apps.",
        "import apps.",
        "from django",
        "import django",
    ):
        assert forbidden not in text, f"generator must not import {forbidden}"


def test_build_does_not_touch_the_database_or_browser_profile(sandbox):
    args = kg.build_parser().parse_args(["build"])
    kg.command_build(args)
    assert not (sandbox / "data").exists()
    assert not (sandbox / "data" / "browser_profile").exists()


# ---------------------------------------------------------------------------
# 16. Existing behaviour is unaffected
# ---------------------------------------------------------------------------


def test_repository_source_files_are_untouched_by_the_generator():
    """The generator must not modify anything outside generated/."""
    index = kg.build_index()
    outputs = kg.generated_outputs(index)
    for rel_path in outputs:
        assert rel_path.startswith("docs/knowledge_graph/generated/")


def test_manifest_lists_source_hashes(index):
    manifest = json.loads(kg.render_manifest(index))
    assert manifest["schema_version"] == kg.SCHEMA_VERSION
    sample = manifest["files"]["apps/browser/manager.py"]
    assert sample["sha256"] == index.files["apps/browser/manager.py"].sha256
    assert manifest["counts"]["source_files"] == len(index.files)


def test_existing_jobagent_modules_still_import():
    """The knowledge graph must not break the existing package."""
    sys.path.insert(0, str(REPO_ROOT))
    try:
        import apps.discovery.identity as identity  # noqa: F401
        import apps.discovery.sources.registry as registry  # noqa: F401
        from apps.pacing.state_machine import ApplicationState

        assert ApplicationState.QUEUED.value == "QUEUED"
    finally:
        sys.path.remove(str(REPO_ROOT))
