#!/usr/bin/env python3
"""JobAgent persistent knowledge-graph indexer.

Builds and validates a deterministic, offline, Obsidian-compatible
Markdown knowledge graph for the whole repository.

Design rules (see ``docs/knowledge_graph/ARCHITECTURE.md``):

* The repository source code stays the single source of truth.  This
  tool only *describes* structure; it never changes runtime behaviour.
* Extraction uses the Python standard library (``ast``) for Python and a
  bounded, explicitly-approximate scanner for other languages.
* Generation is deterministic: no wall-clock timestamps, no randomness,
  no network, no LLM.  Two builds over unchanged inputs produce byte
  identical output.
* Curated notes are never written by this tool.  Everything generated
  lives under ``docs/knowledge_graph/generated/``.
* Freshness is decided by content hashes, not modification times.

Usage::

    python scripts/knowledge_graph.py build
    python scripts/knowledge_graph.py check
    python scripts/knowledge_graph.py report
    python scripts/knowledge_graph.py show apps/browser/manager.py
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

# --------------------------------------------------------------------------
# Layout
# --------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parent.parent

#: The Obsidian vault root.  The repository root itself is the vault (see
#: ``docs/knowledge_graph/START_HERE.md`` -> "Vault location").
VAULT_ROOT = REPO_ROOT

#: Curated + generated knowledge notes live here.
KG_DIR = REPO_ROOT / "docs" / "knowledge_graph"

#: Everything this tool writes lives here.  Never outside.
GENERATED_DIR = KG_DIR / "generated"
MODULES_DIR = GENERATED_DIR / "modules"
MANIFEST_PATH = GENERATED_DIR / "manifest.json"

SCHEMA_VERSION = 1

#: Directories (by name) that are never indexed.
EXCLUDED_DIR_NAMES = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
    ".tox",
    ".eggs",
    "data",
    "logs",
    "screenshots",
    "debug_dom",
    "build",
    "dist",
    "htmlcov",
    "coverage",
    ".obsidian",
    ".idea",
    ".vscode",
    "site-packages",
}

#: Repository-relative prefixes that are never indexed.
EXCLUDED_REL_PREFIXES = {
    "docs/knowledge_graph",  # the vault itself
    "tests/forms/generated",  # large generated fixture corpus
    "tests/form_results",  # runner output, not fixtures
    "static",
    "templates",
}

#: Roots that are scanned for first-party code.
INDEX_ROOTS = ("apps", "jobagent_django", "scripts", "tests", "config")

#: Configuration files that are architectural (not personal/local data).
#: Everything else under ``config/`` is applicant data, answers, snapshots
#: or backups and is deliberately NOT indexed.
CONFIG_ALLOWLIST = (
    "config/automation.yaml",
    "config/ats_config.json",
    "config/career_pages.txt",
    "config/people_campaign.yaml",
    "config/profile.example.json",
    "config/search_config.example.json",
)

#: Repository-root level first-party Python entry points.
ROOT_PY_FILES = (
    "main.py",
    "supervisor.py",
    "manage.py",
    "orchestrator.py",
    "dom-debug.py",
    "dom_debug.py",
    "dryrun_job.py",
    "find.py",
)

#: Languages parsed exactly.
EXACT_LANGUAGES = {".py": "python"}

#: Languages parsed with the bounded approximate scanner.
APPROX_LANGUAGES = {
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".sh": "shell",
    ".bash": "shell",
}

#: Configuration-like files tracked as configuration entries.
CONFIG_LANGUAGES = {
    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".ini": "ini",
    ".cfg": "ini",
    ".env": "dotenv",
}

#: Non-code assets that are counted but not turned into module notes.
NON_CODE_EXTENSIONS = {
    ".html",
    ".css",
    ".csv",
    ".md",
    ".txt",
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".svg",
    ".ico",
    ".woff",
    ".woff2",
    ".ttf",
    ".mp4",
    ".webm",
    ".zip",
    ".gz",
    ".sqlite3",
    ".db",
    ".log",
    ".lock",
}

#: Curated subsystem notes, keyed by subsystem token.
SUBSYSTEM_NOTES: dict[str, str] = {
    "browser": "systems/Browser",
    "discovery": "systems/Discovery",
    "jobboards": "systems/Applications",
    "applications": "systems/Applications",
    "forms": "systems/Applications",
    "external_applications": "systems/Applications",
    "authagent": "systems/Browser",
    "pacing": "systems/Pacing-and-Retries",
    "core": "systems/Pacing-and-Retries",
    "knowledge": "systems/Knowledge-and-Answers",
    "questions": "systems/Knowledge-and-Answers",
    "graph": "systems/Knowledge-and-Answers",
    "profile": "systems/Knowledge-and-Answers",
    "llm": "systems/Knowledge-and-Answers",
    "notifications": "systems/Knowledge-and-Answers",
    "observability": "systems/Pacing-and-Retries",
    "configs": "systems/Persistence",
    "discovery_ats": "sources/ATS-Providers",
    "outreach": "systems/Applications",
    "runs": "systems/Persistence",
    "analytics": "systems/Persistence",
    "ops": "systems/Persistence",
    "dashboard": "systems/Persistence",
    "scripts": "systems/Persistence",
    "tests": "TESTING_MAP",
    "django": "systems/Persistence",
    "root": "SYSTEM_MAP",
}

#: Curated notes that describe a source area, used for the "architecture
#: notes" pointer on module notes.
ARCHITECTURE_NOTES: tuple[str, ...] = (
    "SYSTEM_MAP",
    "ARCHITECTURE",
    "DATA_MODEL",
    "EXECUTION_FLOWS",
    "TESTING_MAP",
    "SAFETY_AND_POLICIES",
    "FAILURE_MODES",
    "KNOWN_ISSUES",
)

#: Extra curated notes that are relevant for a given subsystem.
ARCHITECTURE_NOTES_BY_SUBSYSTEM: dict[str, tuple[str, ...]] = {
    "browser": ("EXECUTION_FLOWS", "SAFETY_AND_POLICIES"),
    "authagent": ("SAFETY_AND_POLICIES",),
    "jobboards": ("EXECUTION_FLOWS", "SAFETY_AND_POLICIES"),
    "discovery": ("EXECUTION_FLOWS", "DATA_MODEL"),
    "applications": ("EXECUTION_FLOWS", "SAFETY_AND_POLICIES"),
    "forms": ("EXECUTION_FLOWS",),
    "external_applications": ("EXECUTION_FLOWS",),
    "pacing": ("SAFETY_AND_POLICIES", "FAILURE_MODES"),
    "core": ("SAFETY_AND_POLICIES", "FAILURE_MODES"),
    "observability": ("FAILURE_MODES",),
    "knowledge": ("DATA_MODEL",),
    "questions": ("DATA_MODEL",),
    "graph": ("DATA_MODEL",),
    "profile": ("DATA_MODEL",),
    "llm": ("ARCHITECTURE",),
    "notifications": ("EXECUTION_FLOWS",),
    "configs": ("DATA_MODEL",),
    "runs": ("DATA_MODEL",),
    "analytics": ("DATA_MODEL",),
    "outreach": ("SAFETY_AND_POLICIES",),
    "tests": ("TESTING_MAP",),
}


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------


def rel(path: Path) -> str:
    """Repository-relative POSIX path."""
    return path.resolve().relative_to(REPO_ROOT).as_posix()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sanitize_id(path: str) -> str:
    """Deterministic, readable note id derived from a repository path.

    ``apps/browser/manager.py`` -> ``apps__browser__manager``.
    """
    stem = path[:-3] if path.endswith(".py") else path
    stem = stem.replace("/", "__")
    stem = stem.replace("__init__", "init")
    cleaned = re.sub(r"[^0-9A-Za-z_]+", "_", stem).strip("_")
    return cleaned or "root"


def first_line(text: str | None) -> str:
    if not text:
        return ""
    for line in text.strip().splitlines():
        line = line.strip()
        if line:
            return line
    return ""


def collapse(text: str | None, limit: int = 240) -> str:
    if not text:
        return ""
    value = " ".join(text.split())
    if len(value) > limit:
        value = value[: limit - 1].rstrip() + "…"
    return value


def yaml_scalar(value: str) -> str:
    """Quote a YAML scalar safely (always quoted for stability)."""
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


# --------------------------------------------------------------------------
# Facts
# --------------------------------------------------------------------------


@dataclass
class SymbolFacts:
    name: str
    kind: str  # class | function | method | command | script
    line: int
    bases: list[str] = field(default_factory=list)
    decorators: list[str] = field(default_factory=list)
    signature: str = ""
    doc: str = ""
    methods: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = {
            "name": self.name,
            "kind": self.kind,
            "line": self.line,
        }
        if self.bases:
            data["bases"] = self.bases
        if self.decorators:
            data["decorators"] = self.decorators
        if self.signature:
            data["signature"] = self.signature
        if self.doc:
            data["doc"] = self.doc
        if self.methods:
            data["methods"] = self.methods
        return data


@dataclass
class FileFacts:
    path: str
    kind: str  # module | test | script | config
    subsystem: str
    language: str
    extraction: str  # exact | approximate | none
    sha256: str
    size: int
    docstring: str = ""
    symbols: list[SymbolFacts] = field(default_factory=list)
    imports: list[str] = field(default_factory=list)  # repo-relative source paths
    import_details: list[dict[str, Any]] = field(default_factory=list)
    entry_points: list[dict[str, Any]] = field(default_factory=list)
    env_vars: list[str] = field(default_factory=list)
    config_refs: list[str] = field(default_factory=list)
    tables: list[str] = field(default_factory=list)
    models: list[dict[str, Any]] = field(default_factory=list)
    limitations: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "kind": self.kind,
            "subsystem": self.subsystem,
            "language": self.language,
            "extraction": self.extraction,
            "sha256": self.sha256,
            "size": self.size,
            "docstring": first_line(self.docstring),
            "symbols": [s.to_dict() for s in self.symbols],
            "imports": sorted(set(self.imports)),
            "import_details": self.import_details,
            "entry_points": self.entry_points,
            "env_vars": self.env_vars,
            "config_refs": self.config_refs,
            "tables": self.tables,
            "models": self.models,
            "limitations": self.limitations,
        }


# --------------------------------------------------------------------------
# Discovery
# --------------------------------------------------------------------------


def is_excluded(rel_path: str) -> bool:
    for prefix in EXCLUDED_REL_PREFIXES:
        if rel_path == prefix or rel_path.startswith(prefix + "/"):
            return True
    return False


def discover_files() -> tuple[list[str], list[str], list[str]]:
    """Return (code_files, config_files, non_code_files) repo-relative paths."""
    code: list[str] = []
    config: list[str] = []
    other: list[str] = []

    candidates: list[Path] = []
    for root in INDEX_ROOTS:
        base = REPO_ROOT / root
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if path.is_dir():
                continue
            candidates.append(path)
    for name in ROOT_PY_FILES:
        path = REPO_ROOT / name
        if path.is_file():
            candidates.append(path)

    for path in candidates:
        rel_path = rel(path)
        if is_excluded(rel_path):
            continue
        if any(part in EXCLUDED_DIR_NAMES for part in Path(rel_path).parts[:-1]):
            continue
        if "__pycache__" in Path(rel_path).parts:
            continue
        suffix = path.suffix.lower()
        if suffix in EXACT_LANGUAGES or suffix in APPROX_LANGUAGES:
            if rel_path.startswith("config/"):
                continue
            code.append(rel_path)
        elif suffix in CONFIG_LANGUAGES or path.name.startswith(".env"):
            if rel_path in CONFIG_ALLOWLIST:
                config.append(rel_path)
            elif rel_path.startswith("config/"):
                # Applicant data, answers, snapshots and backups are not
                # indexed: they are personal data, not architecture.
                continue
            else:
                other.append(rel_path)
        elif suffix in NON_CODE_EXTENSIONS:
            other.append(rel_path)
        else:
            other.append(rel_path)

    code.sort()
    config.sort()
    other.sort()
    return code, config, other


def subsystem_for(rel_path: str) -> str:
    parts = Path(rel_path).parts
    if parts[0] == "apps" and len(parts) > 1:
        return parts[1]
    if parts[0] == "jobagent_django":
        return "django"
    if parts[0] == "tests":
        return "tests"
    if parts[0] == "scripts":
        return "scripts"
    return "root"


def is_test_path(rel_path: str) -> bool:
    parts = Path(rel_path).parts
    if parts[0] != "tests":
        return False
    name = Path(rel_path).name
    return name.startswith("test_") or name.endswith("_test.py")


def script_kind(rel_path: str) -> str:
    if is_test_path(rel_path):
        return "test"
    if rel_path.startswith("scripts/"):
        return "script"
    return "module"


# --------------------------------------------------------------------------
# Python analysis
# --------------------------------------------------------------------------

_ENV_PATTERNS = (
    re.compile(r"os\.environ\.get\(\s*[\"']([A-Za-z_][A-Za-z0-9_]*)[\"']"),
    re.compile(r"os\.getenv\(\s*[\"']([A-Za-z_][A-Za-z0-9_]*)[\"']"),
    re.compile(r"os\.environ\[\s*[\"']([A-Za-z_][A-Za-z0-9_]*)[\"']"),
)

_CONFIG_REF_RE = re.compile(r"[\"']((?:config|data)/[A-Za-z0-9_./-]+\.(?:json|ya?ml|txt|db|sqlite3))[\"']")

_CREATE_TABLE_RE = re.compile(
    r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[\"'`]?([A-Za-z_][A-Za-z0-9_]*)",
    re.IGNORECASE,
)

_ENTRY_DECORATORS = (
    "register_board",
    "register_ats_provider",
    "receiver",
    "shared_task",
    "task",
    "app.command",
    "api",
    "require_http_methods",
)


def _module_package(rel_path: str) -> str:
    """Dotted package name for a module file."""
    parts = Path(rel_path).with_suffix("").parts
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def _resolve_dotted(dotted: str) -> str | None:
    """Resolve a dotted module name to a repository-relative file path."""
    if not dotted:
        return None
    parts = dotted.split(".")
    base = REPO_ROOT.joinpath(*parts)
    if base.with_suffix(".py").is_file():
        return rel(base.with_suffix(".py"))
    init = base / "__init__.py"
    if init.is_file():
        return rel(init)
    return None


def _resolve_relative(rel_path: str, level: int, module: str | None) -> str | None:
    """Resolve a relative import to a repository-relative file path."""
    package_parts = Path(rel_path).with_suffix("").parts
    if package_parts[-1] == "__init__":
        package_parts = package_parts[:-1]
    else:
        package_parts = package_parts[:-1]
    if level > 1:
        cut = level - 1
        if cut > len(package_parts):
            return None
        package_parts = package_parts[:-cut]
    base_parts = list(package_parts)
    if module:
        base_parts = base_parts + module.split(".")
    return _resolve_dotted(".".join(base_parts))


def _decorator_name(node: ast.expr) -> str:
    try:
        return ast.unparse(node)
    except Exception:  # pragma: no cover - defensive
        return "<decorator>"


def _signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    try:
        args = ast.unparse(node.args)
    except Exception:  # pragma: no cover - defensive
        return "()"
    prefix = "async " if isinstance(node, ast.AsyncFunctionDef) else ""
    return f"{prefix}{node.name}({args})"


def analyse_python(rel_path: str, source: str) -> FileFacts:
    facts = FileFacts(
        path=rel_path,
        kind=script_kind(rel_path),
        subsystem=subsystem_for(rel_path),
        language="python",
        extraction="exact",
        sha256=sha256_text(source),
        size=len(source.encode("utf-8")),
    )
    try:
        with warnings.catch_warnings():
            # Source files may contain invalid escape sequences in regular
            # expressions; that is a lint concern, not a parse error.
            warnings.simplefilter("ignore", DeprecationWarning)
            warnings.simplefilter("ignore", SyntaxWarning)
            tree = ast.parse(source)
    except SyntaxError as exc:
        facts.extraction = "approximate"
        facts.limitations = (
            f"Python syntax error at line {exc.lineno}: {exc.msg}. "
            "Only regex-derived facts are available for this file."
        )
        return facts

    facts.docstring = ast.get_docstring(tree) or ""
    facts.env_vars = sorted({m.group(1) for pat in _ENV_PATTERNS for m in pat.finditer(source)})
    facts.config_refs = sorted({m.group(1) for m in _CONFIG_REF_RE.finditer(source)})
    facts.tables = sorted({m.group(1) for m in _CREATE_TABLE_RE.finditer(source)})

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                target = _resolve_dotted(alias.name)
                if target:
                    facts.imports.append(target)
                    facts.import_details.append(
                        {"target": target, "dotted": alias.name, "line": node.lineno}
                    )
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            candidates: list[str] = []
            if node.level:
                base = _resolve_relative(rel_path, node.level, module or None)
                if base:
                    candidates.append(base)
            else:
                if module:
                    resolved = _resolve_dotted(module)
                    if resolved:
                        candidates.append(resolved)
                for alias in node.names:
                    if module:
                        resolved = _resolve_dotted(f"{module}.{alias.name}")
                        if resolved:
                            candidates.append(resolved)
                    else:
                        resolved = _resolve_dotted(alias.name)
                        if resolved:
                            candidates.append(resolved)
            for target in dict.fromkeys(candidates):
                facts.imports.append(target)
                facts.import_details.append(
                    {
                        "target": target,
                        "dotted": module or ".",
                        "line": node.lineno,
                    }
                )

    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            bases = [ast.unparse(b) for b in node.bases]
            decorators = [_decorator_name(d) for d in node.decorator_list]
            methods = [
                m.name
                for m in node.body
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            symbol = SymbolFacts(
                name=node.name,
                kind="class",
                line=node.lineno,
                bases=bases,
                decorators=decorators,
                doc=collapse(ast.get_docstring(node), 200),
                methods=methods,
            )
            facts.symbols.append(symbol)
            model_info = _model_info(node, bases)
            if model_info:
                facts.models.append(model_info)
            if not node.name.startswith("_"):
                facts.entry_points.append(
                    {
                        "name": node.name,
                        "kind": "public_class",
                        "line": node.lineno,
                        "via": ",".join(decorators),
                    }
                )
            for decorator in decorators:
                if any(token in decorator for token in _ENTRY_DECORATORS):
                    facts.entry_points.append(
                        {
                            "name": node.name,
                            "kind": "registered",
                            "line": node.lineno,
                            "via": decorator,
                        }
                    )
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            decorators = [_decorator_name(d) for d in node.decorator_list]
            symbol = SymbolFacts(
                name=node.name,
                kind="function",
                line=node.lineno,
                decorators=decorators,
                signature=_signature(node),
                doc=collapse(ast.get_docstring(node), 200),
            )
            facts.symbols.append(symbol)
            if not node.name.startswith("_"):
                facts.entry_points.append(
                    {
                        "name": node.name,
                        "kind": "public_function",
                        "line": node.lineno,
                        "via": ",".join(decorators),
                    }
                )
            for decorator in decorators:
                if any(token in decorator for token in _ENTRY_DECORATORS):
                    facts.entry_points.append(
                        {
                            "name": node.name,
                            "kind": "registered",
                            "line": node.lineno,
                            "via": decorator,
                        }
                    )

    # Django management commands are registered by file name.
    parts = Path(rel_path).parts
    if (
        "management" in parts
        and "commands" in parts
        and Path(rel_path).parent.name == "commands"
        and Path(rel_path).stem != "__init__"
    ):
        command = Path(rel_path).stem
        facts.entry_points.append(
            {
                "name": command,
                "kind": "management_command",
                "line": 1,
                "via": "django.management",
            }
        )

    # Django AppConfigs are registered by INSTALLED_APPS, not by an import.
    if Path(rel_path).name == "apps.py" and Path(rel_path).parent.parent.name == "apps":
        facts.entry_points.append(
            {
                "name": Path(rel_path).parent.name,
                "kind": "django_app_config",
                "line": 1,
                "via": "django.INSTALLED_APPS",
            }
        )

    if "__main__" in source:
        facts.entry_points.append(
            {"name": "__main__", "kind": "script", "line": 1, "via": "__main__"}
        )

    if not facts.limitations:
        facts.limitations = (
            "Static analysis only. Import edges prove a module reference, "
            "not that a symbol is executed at runtime. Decorated, injected "
            "and dynamically dispatched call sites are not resolved."
        )
    return facts


def _model_info(node: ast.ClassDef, bases: list[str]) -> dict[str, Any] | None:
    joined = " ".join(bases)
    db_table = None
    managed = True
    tablename = None
    for stmt in node.body:
        if isinstance(stmt, ast.ClassDef) and stmt.name == "Meta":
            for meta_stmt in stmt.body:
                if isinstance(meta_stmt, ast.Assign):
                    for target in meta_stmt.targets:
                        if isinstance(target, ast.Name):
                            if target.id == "db_table":
                                try:
                                    db_table = ast.literal_eval(meta_stmt.value)
                                except Exception:
                                    db_table = None
                            elif target.id == "managed":
                                try:
                                    managed = bool(ast.literal_eval(meta_stmt.value))
                                except Exception:
                                    managed = True
        elif isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                if isinstance(target, ast.Name) and target.id == "__tablename__":
                    try:
                        tablename = ast.literal_eval(stmt.value)
                    except Exception:
                        tablename = None
    if "models.Model" in joined or joined.strip() == "Model":
        return {
            "name": node.name,
            "framework": "django",
            "db_table": db_table,
            "managed": managed,
            "line": node.lineno,
        }
    if "Base" in joined and tablename:
        return {
            "name": node.name,
            "framework": "sqlalchemy",
            "db_table": tablename,
            "managed": True,
            "line": node.lineno,
        }
    return None


# --------------------------------------------------------------------------
# Approximate analysis for non-Python code
# --------------------------------------------------------------------------

_JS_IMPORT_RE = re.compile(
    r"""(?:^|\n)\s*(?:import\s+(?:[^'"]+?\s+from\s+)?|export\s+[^'"]*?\s+from\s+|require\(\s*)['"]([^'"]+)['"]""",
)
_JS_DEF_RE = re.compile(
    r"^\s*(?:export\s+)?(?:async\s+)?(?:function|class)\s+([A-Za-z_$][\w$]*)",
    re.MULTILINE,
)
_SH_DEF_RE = re.compile(r"^\s*(?:function\s+)?([A-Za-z_][\w]*)\s*\(\)\s*\{", re.MULTILINE)


def analyse_approximate(rel_path: str, source: str) -> FileFacts:
    suffix = Path(rel_path).suffix.lower()
    facts = FileFacts(
        path=rel_path,
        kind=script_kind(rel_path),
        subsystem=subsystem_for(rel_path),
        language=APPROX_LANGUAGES.get(suffix, "unknown"),
        extraction="approximate",
        sha256=sha256_text(source),
        size=len(source.encode("utf-8")),
    )
    if suffix in (".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx"):
        for match in _JS_IMPORT_RE.finditer(source):
            target = match.group(1)
            if target.startswith("."):
                resolved = _resolve_dotted(target.lstrip("./").replace("/", "."))
                if resolved:
                    facts.imports.append(resolved)
        for match in _JS_DEF_RE.finditer(source):
            facts.symbols.append(
                SymbolFacts(
                    name=match.group(1),
                    kind="function",
                    line=source[: match.start()].count("\n") + 1,
                )
            )
    elif suffix in (".sh", ".bash"):
        for match in _SH_DEF_RE.finditer(source):
            facts.symbols.append(
                SymbolFacts(
                    name=match.group(1),
                    kind="function",
                    line=source[: match.start()].count("\n") + 1,
                )
            )
    facts.limitations = (
        "Approximate extraction only: this language has no standard-library "
        "parser, so imports and definitions are found with a bounded text "
        "scanner. Verify every edge against the source before relying on it."
    )
    return facts


# --------------------------------------------------------------------------
# Index
# --------------------------------------------------------------------------


@dataclass
class Index:
    files: dict[str, FileFacts] = field(default_factory=dict)
    config_files: dict[str, dict[str, Any]] = field(default_factory=dict)
    non_code: list[str] = field(default_factory=list)
    note_ids: dict[str, str] = field(default_factory=dict)
    note_paths: dict[str, str] = field(default_factory=dict)
    collisions: list[dict[str, Any]] = field(default_factory=list)
    parse_failures: list[dict[str, Any]] = field(default_factory=list)

    def dependents(self, path: str) -> list[str]:
        return sorted(
            other for other, facts in self.files.items() if path in facts.imports
        )

    def tests_for(self, path: str) -> list[str]:
        return sorted(
            other
            for other, facts in self.files.items()
            if facts.kind == "test" and path in facts.imports
        )

    def modules_for_test(self, test_path: str) -> list[str]:
        facts = self.files.get(test_path)
        if not facts:
            return []
        return sorted(set(facts.imports))


def build_index() -> Index:
    index = Index()
    code, config, other = discover_files()

    for rel_path in code:
        abs_path = REPO_ROOT / rel_path
        try:
            source = abs_path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            index.parse_failures.append({"path": rel_path, "error": str(exc)})
            continue
        suffix = Path(rel_path).suffix.lower()
        if suffix in EXACT_LANGUAGES:
            facts = analyse_python(rel_path, source)
        else:
            facts = analyse_approximate(rel_path, source)
        if facts.extraction == "approximate" and suffix in EXACT_LANGUAGES:
            index.parse_failures.append(
                {"path": rel_path, "error": facts.limitations}
            )
        index.files[rel_path] = facts

    # Empty package markers carry no structure and would only add noise to
    # the Obsidian graph. They stay out of the index entirely.
    for rel_path in sorted(index.files):
        facts = index.files[rel_path]
        if not rel_path.endswith("__init__.py"):
            continue
        if (
            not facts.symbols
            and not facts.imports
            and not facts.entry_points
            and not facts.models
        ):
            del index.files[rel_path]

    for rel_path in config:
        abs_path = REPO_ROOT / rel_path
        try:
            data = abs_path.read_bytes()
        except OSError:
            continue
        index.config_files[rel_path] = {
            "sha256": sha256_bytes(data),
            "size": len(data),
            "language": CONFIG_LANGUAGES.get(Path(rel_path).suffix.lower(), "config"),
        }

    index.non_code = other

    # Deterministic note ids, with collision handling.
    base_ids: dict[str, list[str]] = {}
    for rel_path in sorted(index.files):
        base_ids.setdefault(sanitize_id(rel_path), []).append(rel_path)
    for base, paths in sorted(base_ids.items()):
        if len(paths) == 1:
            index.note_ids[paths[0]] = base
            continue
        index.collisions.append({"base": base, "paths": sorted(paths)})
        for path in sorted(paths):
            index.note_ids[path] = f"{base}__{sha256_text(path)[:8]}"

    return index


# --------------------------------------------------------------------------
# Relationships
# --------------------------------------------------------------------------


def heuristic_tests_for(index: Index, path: str) -> list[str]:
    """Name-based test candidates (weak evidence, reported separately)."""
    stem = Path(path).stem
    tokens = {t for t in re.split(r"[^0-9A-Za-z]+", stem) if len(t) > 3}
    if not tokens:
        return []
    result = []
    for test_path, facts in index.files.items():
        if facts.kind != "test":
            continue
        if path in facts.imports:
            continue
        test_stem = Path(test_path).stem
        if any(token.lower() in test_stem.lower() for token in tokens):
            result.append(test_path)
    return sorted(result)


# --------------------------------------------------------------------------
# Note rendering
# --------------------------------------------------------------------------


def link_to(note_ref: str, label: str | None = None) -> str:
    """Build an Obsidian wikilink to a curated or generated index note.

    Curated and index notes are addressed with a **vault-root-relative
    path** so the link resolves no matter which file contains it. This
    also avoids the case-insensitive collision between
    ``docs/source_registry.md`` and ``docs/knowledge_graph/SOURCE_REGISTRY.md``.
    """
    target = f"docs/knowledge_graph/{note_ref}"
    if label and label != target:
        return f"[[{target}|{label}]]"
    return f"[[{target}]]"


def module_link(index: Index, path: str) -> str:
    """Link to a generated module note by its unique basename."""
    note_id = index.note_ids.get(path)
    if not note_id:
        return path
    return f"[[{note_id}|{path}]]"


def render_module_note(index: Index, rel_path: str, facts: FileFacts) -> str:
    dependents = index.dependents(rel_path)
    tests = index.tests_for(rel_path)
    heuristic = heuristic_tests_for(index, rel_path)

    lines: list[str] = []
    lines.append("---")
    lines.append("kind: source-module")
    lines.append(f"source_path: {rel_path}")
    lines.append("generated: true")
    lines.append("status: indexed")
    lines.append("evidence_type: static_analysis")
    lines.append(f"subsystem: {facts.subsystem}")
    lines.append(f"language: {facts.language}")
    lines.append(f"extraction: {facts.extraction}")
    lines.append(f"sha256: {facts.sha256}")
    lines.append("---")
    lines.append("")
    lines.append(f"# {rel_path}")
    lines.append("")
    if facts.docstring:
        summary = collapse(facts.docstring, 400)
        lines.append(f"> {summary}")
        lines.append("")
    lines.append(
        f"Generated structural note. Source file is authoritative: "
        f"`{rel_path}` (sha256 `{facts.sha256[:16]}…`)."
    )
    lines.append("")

    # ---- metadata table
    lines.append("## Metadata")
    lines.append("")
    lines.append("| Property | Value |")
    lines.append("| --- | --- |")
    lines.append(f"| Repository path | `{rel_path}` |")
    lines.append(f"| Subsystem | `{facts.subsystem}` |")
    lines.append(f"| Language | `{facts.language}` |")
    lines.append(f"| Extraction | `{facts.extraction}` |")
    lines.append(f"| Role | `{facts.kind}` |")
    lines.append(f"| Source size | {facts.size} bytes |")
    lines.append(f"| Source sha256 | `{facts.sha256}` |")
    lines.append("")

    # ---- entry points
    lines.append("## Entry points")
    lines.append("")
    if facts.entry_points:
        for entry in facts.entry_points:
            via = entry.get("via") or ""
            suffix = f" — via `{via}`" if via else ""
            lines.append(
                f"- `{entry['name']}` ({entry['kind']}, line {entry['line']}){suffix}"
            )
    else:
        lines.append("- No public entry point detected by static analysis.")
    lines.append("")

    # ---- classes
    classes = [s for s in facts.symbols if s.kind == "class"]
    lines.append("## Classes")
    lines.append("")
    if classes:
        for symbol in classes:
            bases = f" — inherits {', '.join(symbol.bases)}" if symbol.bases else ""
            doc = f" — {symbol.doc}" if symbol.doc else ""
            lines.append(
                f"- `{symbol.name}` (line {symbol.line}){bases}{doc}"
            )
            if symbol.methods:
                lines.append(f"  - methods: {', '.join('`' + m + '`' for m in symbol.methods)}")
    else:
        lines.append("- None.")
    lines.append("")

    # ---- functions
    functions = [s for s in facts.symbols if s.kind == "function"]
    lines.append("## Functions")
    lines.append("")
    if functions:
        for symbol in functions:
            doc = f" — {symbol.doc}" if symbol.doc else ""
            lines.append(f"- `{symbol.signature}` (line {symbol.line}){doc}")
    else:
        lines.append("- None.")
    lines.append("")

    # ---- models / tables
    if facts.models or facts.tables:
        lines.append("## Data model")
        lines.append("")
        for model in facts.models:
            table = model.get("db_table") or "(default table)"
            lines.append(
                f"- `{model['name']}` — {model['framework']} model, table `{table}`"
            )
        for table in facts.tables:
            lines.append(f"- SQL table `{table}` created or referenced here.")
        lines.append("")

    # ---- imports
    lines.append("## Imports (first-party)")
    lines.append("")
    if facts.imports:
        for target in sorted(set(facts.imports)):
            lines.append(f"- {module_link(index, target)} — evidence: `static_import`")
    else:
        lines.append("- No first-party imports detected.")
    lines.append("")

    # ---- dependents
    lines.append("## Dependents")
    lines.append("")
    if dependents:
        for target in dependents:
            lines.append(f"- {module_link(index, target)} — evidence: `static_import`")
    else:
        lines.append(
            "- No first-party module imports this file directly "
            "(it may still be reached dynamically)."
        )
    lines.append("")

    # ---- tests
    lines.append("## Related tests")
    lines.append("")
    if tests:
        for test in tests:
            lines.append(f"- {module_link(index, test)} — evidence: `test_reference`")
    else:
        lines.append("- No test imports this module directly.")
    if heuristic:
        lines.append("")
        lines.append(
            "Name-based candidates (weak evidence, not verified by imports):"
        )
        for test in heuristic:
            lines.append(f"- {module_link(index, test)} — evidence: `name_heuristic`")
    lines.append("")

    # ---- configuration
    lines.append("## Configuration referenced")
    lines.append("")
    if facts.env_vars or facts.config_refs:
        if facts.env_vars:
            lines.append("Environment variables:")
            for name in facts.env_vars:
                lines.append(f"- `{name}`")
            lines.append("")
        if facts.config_refs:
            lines.append("Config/data paths:")
            for ref in facts.config_refs:
                lines.append(f"- `{ref}`")
            lines.append("")
    else:
        lines.append("- None detected statically.")
        lines.append("")

    # ---- architecture
    subsystem_note = SUBSYSTEM_NOTES.get(facts.subsystem)
    lines.append("## Architecture notes")
    lines.append("")
    if subsystem_note:
        lines.append(f"- Subsystem: {link_to(subsystem_note)}")
    extra = ARCHITECTURE_NOTES_BY_SUBSYSTEM.get(facts.subsystem, ())
    for note in ("SYSTEM_MAP", "ARCHITECTURE", *extra):
        if note not in extra:
            lines.append(f"- {link_to(note)}")
    lines.append("")

    # ---- limitations
    lines.append("## Extraction limitations")
    lines.append("")
    lines.append(facts.limitations)
    lines.append("")
    return "\n".join(lines) + "\n"


def render_modules_index(index: Index) -> str:
    lines: list[str] = []
    lines.append("---")
    lines.append("kind: generated-index")
    lines.append("generated: true")
    lines.append("status: indexed")
    lines.append("evidence_type: static_analysis")
    lines.append("scope: source-modules")
    lines.append("---")
    lines.append("")
    lines.append("# Module index")
    lines.append("")
    lines.append(
        "Every indexed first-party source file, grouped by subsystem. "
        "Each entry links to the generated note for that file."
    )
    lines.append("")
    by_subsystem: dict[str, list[str]] = {}
    for path in sorted(index.files):
        by_subsystem.setdefault(index.files[path].subsystem, []).append(path)
    for subsystem in sorted(by_subsystem):
        note = SUBSYSTEM_NOTES.get(subsystem)
        heading = f"## `{subsystem}`"
        if note:
            heading += f" — {link_to(note)}"
        lines.append(heading)
        lines.append("")
        for path in by_subsystem[subsystem]:
            facts = index.files[path]
            summary = collapse(facts.docstring, 110)
            suffix = f" — {summary}" if summary else ""
            lines.append(f"- {module_link(index, path)}{suffix}")
        lines.append("")
    return "\n".join(lines) + "\n"


def render_tests_index(index: Index) -> str:
    lines: list[str] = []
    lines.append("---")
    lines.append("kind: generated-index")
    lines.append("generated: true")
    lines.append("status: indexed")
    lines.append("evidence_type: static_analysis")
    lines.append("scope: source-tests")
    lines.append("---")
    lines.append("")
    lines.append("# Test index")
    lines.append("")
    lines.append(
        "Test files and the first-party modules they import. "
        "The import link is the strongest available static signal; it does "
        "not prove the test exercises every symbol in the module."
    )
    lines.append("")
    tests = [p for p in sorted(index.files) if index.files[p].kind == "test"]
    lines.append(f"Indexed test files: **{len(tests)}**")
    lines.append("")
    for test_path in tests:
        facts = index.files[test_path]
        lines.append(f"## {module_link(index, test_path)}")
        lines.append("")
        summary = collapse(facts.docstring, 160)
        if summary:
            lines.append(f"> {summary}")
            lines.append("")
        modules = index.modules_for_test(test_path)
        if modules:
            lines.append("Imports under test:")
            for module in modules:
                lines.append(f"- {module_link(index, module)} — evidence: `test_reference`")
        else:
            lines.append("No first-party imports detected (dynamic or fixture-driven test).")
        lines.append("")
        if facts.symbols:
            names = [s.name for s in facts.symbols if s.kind in ("function", "class")]
            if names:
                lines.append(f"Test functions: {len(names)}")
                lines.append("")
    return "\n".join(lines) + "\n"


def render_dependencies_index(index: Index) -> str:
    lines: list[str] = []
    lines.append("---")
    lines.append("kind: generated-index")
    lines.append("generated: true")
    lines.append("status: indexed")
    lines.append("evidence_type: static_analysis")
    lines.append("scope: dependency-edges")
    lines.append("---")
    lines.append("")
    lines.append("# Dependency edges")
    lines.append("")
    lines.append(
        "Directed first-party import edges (`importer` -> `imported`). "
        "Evidence category: `static_import`. An import proves a reference, "
        "not an executed call."
    )
    lines.append("")
    edges: list[tuple[str, str]] = []
    for path in sorted(index.files):
        for target in sorted(set(index.files[path].imports)):
            edges.append((path, target))
    lines.append(f"Total edges: **{len(edges)}**")
    lines.append("")
    for importer, imported in edges:
        lines.append(
            f"- {module_link(index, importer)} → {module_link(index, imported)}"
        )
    lines.append("")
    return "\n".join(lines) + "\n"


def render_config_index(index: Index) -> str:
    lines: list[str] = []
    lines.append("---")
    lines.append("kind: generated-index")
    lines.append("generated: true")
    lines.append("status: indexed")
    lines.append("evidence_type: static_analysis")
    lines.append("scope: configuration-files")
    lines.append("---")
    lines.append("")
    lines.append("# Configuration index")
    lines.append("")
    lines.append(
        "Configuration and data files that are part of the first-party "
        "repository. Secrets and local credential stores are excluded."
    )
    lines.append("")
    lines.append(
        f"- {link_to('generated/INDEX', 'Generated index')}"
    )
    lines.append(
        f"- {link_to('SYSTEM_MAP', 'SYSTEM_MAP')} — which subsystem reads what"
    )
    lines.append(
        f"- {link_to('systems/Pacing-and-Retries', 'Pacing and retries')} — "
        "`config/automation.yaml`"
    )
    lines.append("")
    env_map: dict[str, list[str]] = {}
    for path in sorted(index.files):
        for name in index.files[path].env_vars:
            env_map.setdefault(name, []).append(path)
    lines.append("## Environment variables read by first-party code")
    lines.append("")
    if env_map:
        for name in sorted(env_map):
            readers = ", ".join(
                f"{module_link(index, p)}" for p in env_map[name][:6]
            )
            lines.append(f"- `{name}` — read by {readers}")
    else:
        lines.append("- None detected.")
    lines.append("")
    lines.append("## Configuration files")
    lines.append("")
    if index.config_files:
        for path in sorted(index.config_files):
            meta = index.config_files[path]
            lines.append(
                f"- `{path}` — {meta['language']}, sha256 `{meta['sha256'][:16]}…`"
            )
    else:
        lines.append("- None.")
    lines.append("")
    lines.append("## Excluded by design")
    lines.append("")
    lines.append(
        "Applicant data, secrets and runtime state are **not** indexed: "
        "`.env`, `config/profile.json`, `config/facts.json`, "
        "`config/knowledge.json`, `config/answer_cache.json`, "
        "`config/semantic_index.json`, `config/backups/`, "
        "`config/snapshots/`, `data/` (including the browser profile) and "
        "`logs/`."
    )
    lines.append("")
    return "\n".join(lines) + "\n"


def render_generated_index(index: Index) -> str:
    lines: list[str] = []
    lines.append("---")
    lines.append("kind: generated-index")
    lines.append("generated: true")
    lines.append("status: indexed")
    lines.append("evidence_type: static_analysis")
    lines.append("scope: graph-root")
    lines.append("---")
    lines.append("")
    lines.append("# Generated graph index")
    lines.append("")
    lines.append(
        "Machine-generated portion of the knowledge graph. Every note here "
        "is rewritten by `python scripts/knowledge_graph.py build`; curated "
        "notes elsewhere in the vault are never touched by the generator."
    )
    lines.append("")
    lines.append("## Indexes")
    lines.append("")
    lines.append(f"- {link_to('generated/MODULES', 'MODULES')} — module index")
    lines.append(f"- {link_to('generated/TESTS', 'TESTS')} — test index")
    lines.append(f"- {link_to('generated/DEPENDENCIES', 'DEPENDENCIES')} — dependency edges")
    lines.append(f"- {link_to('generated/CONFIG_INDEX', 'CONFIG_INDEX')} — configuration index")
    lines.append("")
    lines.append("## Curated entry points")
    lines.append("")
    lines.append(f"- {link_to('START_HERE', 'START_HERE')}")
    lines.append(f"- {link_to('SYSTEM_MAP', 'SYSTEM_MAP')}")
    lines.append(f"- {link_to('ARCHITECTURE', 'ARCHITECTURE')}")
    lines.append(f"- {link_to('EXECUTION_FLOWS', 'EXECUTION_FLOWS')}")
    lines.append(f"- {link_to('DATA_MODEL', 'DATA_MODEL')}")
    lines.append(f"- {link_to('TESTING_MAP', 'TESTING_MAP')}")
    lines.append(f"- {link_to('SAFETY_AND_POLICIES', 'SAFETY_AND_POLICIES')}")
    lines.append(f"- {link_to('FAILURE_MODES', 'FAILURE_MODES')}")
    lines.append(f"- {link_to('KNOWN_ISSUES', 'KNOWN_ISSUES')}")
    lines.append(f"- {link_to('SOURCE_REGISTRY', 'SOURCE_REGISTRY')}")
    lines.append(f"- {link_to('decisions/INDEX', 'Architecture decisions')}")
    lines.append(
        f"- {link_to('KNOWLEDGE_GRAPH_IMPLEMENTATION_REPORT', 'Implementation report')}"
    )
    lines.append("")
    lines.append("## Statistics")
    lines.append("")
    lines.append(f"- Indexed source files: **{len(index.files)}**")
    lines.append(f"- Indexed test files: **{sum(1 for f in index.files.values() if f.kind == 'test')}**")
    lines.append(f"- Configuration files: **{len(index.config_files)}**")
    lines.append(f"- Non-code assets (counted, not indexed): **{len(index.non_code)}**")
    lines.append("")
    return "\n".join(lines) + "\n"


def render_manifest(index: Index) -> str:
    payload = {
        "schema_version": SCHEMA_VERSION,
        "generator": "scripts/knowledge_graph.py",
        "vault_root": ".",
        "knowledge_dir": "docs/knowledge_graph",
        "counts": {
            "source_files": len(index.files),
            "test_files": sum(1 for f in index.files.values() if f.kind == "test"),
            "config_files": len(index.config_files),
            "non_code_assets": len(index.non_code),
            "notes": len(index.note_ids),
        },
        "notes": {
            path: f"docs/knowledge_graph/generated/modules/{index.note_ids[path]}.md"
            for path in sorted(index.note_ids)
        },
        "files": {path: index.files[path].to_dict() for path in sorted(index.files)},
        "config_files": {path: index.config_files[path] for path in sorted(index.config_files)},
        "collisions": index.collisions,
        "parse_failures": index.parse_failures,
    }
    return json.dumps(payload, indent=2, sort_keys=True) + "\n"


# --------------------------------------------------------------------------
# Link validation
# --------------------------------------------------------------------------

_LINK_RE = re.compile(r"\[\[([^\]\|#]+)(?:[#\|][^\]]*)?\]\]")


def iter_vault_markdown() -> Iterable[Path]:
    """Yield Markdown files inside the vault, pruning excluded directories."""
    stack = [VAULT_ROOT]
    while stack:
        current = stack.pop()
        try:
            entries = sorted(current.iterdir())
        except OSError:
            continue
        for entry in entries:
            if entry.is_dir():
                if entry.name in EXCLUDED_DIR_NAMES:
                    continue
                if entry.name in {"venv", ".venv"}:
                    continue
                stack.append(entry)
            elif entry.suffix.lower() == ".md":
                yield entry


def collect_vault_notes() -> dict[str, list[str]]:
    """Map note basename -> list of vault-relative paths."""
    result: dict[str, list[str]] = {}
    for path in sorted(iter_vault_markdown()):
        rel_path = path.relative_to(VAULT_ROOT).as_posix()
        result.setdefault(path.stem, []).append(rel_path)
    return result


def validate_links(index: Index) -> tuple[list[str], list[str]]:
    """Return (unresolved_links, ambiguous_links)."""
    notes = collect_vault_notes()
    unresolved: list[str] = []
    ambiguous: list[str] = []
    for path in sorted(KG_DIR.rglob("*.md")):
        rel_path = rel(path)
        text = path.read_text(encoding="utf-8", errors="replace")
        for match in _LINK_RE.finditer(text):
            target = match.group(1).strip()
            if not target:
                continue
            if "/" in target:
                if not (VAULT_ROOT / f"{target}.md").exists():
                    unresolved.append(f"{rel_path} -> [[{target}]]")
            else:
                hits = notes.get(target, [])
                if not hits:
                    unresolved.append(f"{rel_path} -> [[{target}]]")
                elif len(hits) > 1:
                    ambiguous.append(
                        f"{rel_path} -> [[{target}]] matches {', '.join(hits)}"
                    )
    return sorted(set(unresolved)), sorted(set(ambiguous))


# --------------------------------------------------------------------------
# Build / check
# --------------------------------------------------------------------------


def generated_outputs(index: Index) -> dict[str, str]:
    """Return {vault-relative output path: content} for the whole build."""
    outputs: dict[str, str] = {}
    for path in sorted(index.files):
        note_id = index.note_ids[path]
        outputs[f"docs/knowledge_graph/generated/modules/{note_id}.md"] = render_module_note(
            index, path, index.files[path]
        )
    outputs["docs/knowledge_graph/generated/MODULES.md"] = render_modules_index(index)
    outputs["docs/knowledge_graph/generated/TESTS.md"] = render_tests_index(index)
    outputs["docs/knowledge_graph/generated/DEPENDENCIES.md"] = render_dependencies_index(index)
    outputs["docs/knowledge_graph/generated/CONFIG_INDEX.md"] = render_config_index(index)
    outputs["docs/knowledge_graph/generated/INDEX.md"] = render_generated_index(index)
    outputs["docs/knowledge_graph/generated/manifest.json"] = render_manifest(index)
    return outputs


def _guard_output(rel_path: str) -> None:
    if not rel_path.startswith("docs/knowledge_graph/generated/"):
        raise RuntimeError(
            f"refusing to write outside generated/: {rel_path}"
        )


def existing_generated_outputs() -> dict[str, str]:
    result: dict[str, str] = {}
    if not GENERATED_DIR.exists():
        return result
    for path in sorted(GENERATED_DIR.rglob("*")):
        if not path.is_file():
            continue
        rel_path = rel(path)
        if rel_path.endswith("manifest.json"):
            continue
        try:
            result[rel_path] = path.read_text(encoding="utf-8")
        except OSError:
            continue
    return result


def command_build(args: argparse.Namespace) -> int:
    index = build_index()
    outputs = generated_outputs(index)

    written: list[str] = []
    unchanged: list[str] = []
    for rel_path, content in sorted(outputs.items()):
        _guard_output(rel_path)
        target = VAULT_ROOT / rel_path
        if target.exists() and target.read_text(encoding="utf-8") == content:
            unchanged.append(rel_path)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        written.append(rel_path)

    removed: list[str] = []
    for rel_path in sorted(existing_generated_outputs()):
        if rel_path not in outputs:
            target = VAULT_ROOT / rel_path
            if target.exists():
                target.unlink()
                removed.append(rel_path)

    unresolved, ambiguous = validate_links(index)

    print(f"[knowledge-graph] indexed {len(index.files)} source files")
    print(
        f"[knowledge-graph] {sum(1 for f in index.files.values() if f.kind == 'test')} "
        "test files, "
        f"{len(index.config_files)} config files"
    )
    print(f"[knowledge-graph] wrote {len(written)} note(s), {len(unchanged)} unchanged")
    if removed:
        print(f"[knowledge-graph] removed {len(removed)} stale note(s):")
        for rel_path in removed:
            print(f"  - {rel_path}")
    if index.collisions:
        print(f"[knowledge-graph] note-id collisions ({len(index.collisions)}):")
        for collision in index.collisions:
            print(f"  - {collision['base']}: {', '.join(collision['paths'])}")
    if index.parse_failures:
        print(f"[knowledge-graph] files with extraction problems ({len(index.parse_failures)}):")
        for failure in index.parse_failures:
            print(f"  - {failure['path']}: {failure['error']}")
    if unresolved:
        print(f"[knowledge-graph] unresolved links ({len(unresolved)}):")
        for item in unresolved:
            print(f"  - {item}")
    if ambiguous:
        print(f"[knowledge-graph] ambiguous links ({len(ambiguous)}):")
        for item in ambiguous:
            print(f"  - {item}")
    print("[knowledge-graph] build complete")
    return 1 if unresolved else 0


def command_check(args: argparse.Namespace) -> int:
    index = build_index()
    outputs = generated_outputs(index)
    existing = existing_generated_outputs()

    problems: list[str] = []
    missing: list[str] = []
    deleted: list[str] = []
    changed: list[str] = []

    for rel_path, content in sorted(outputs.items()):
        if rel_path.endswith("manifest.json"):
            continue
        target = VAULT_ROOT / rel_path
        if not target.exists():
            missing.append(rel_path)
            continue
        current = target.read_text(encoding="utf-8")
        if current != content:
            changed.append(rel_path)
    for rel_path in sorted(existing):
        if rel_path not in outputs:
            deleted.append(rel_path)

    manifest_path = VAULT_ROOT / "docs/knowledge_graph/generated/manifest.json"
    if not manifest_path.exists():
        problems.append("generated manifest is missing")
    else:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            problems.append(f"generated manifest is malformed: {exc}")
            manifest = None
        if manifest is not None:
            if manifest.get("schema_version") != SCHEMA_VERSION:
                problems.append(
                    "generated manifest schema_version "
                    f"{manifest.get('schema_version')} != {SCHEMA_VERSION}"
                )
            for path, meta in sorted(manifest.get("files", {}).items()):
                facts = index.files.get(path)
                if facts is None:
                    problems.append(f"manifest lists unknown source file: {path}")
                    continue
                if facts.sha256 != meta.get("sha256"):
                    problems.append(
                        f"stale source hash for {path} "
                        f"(manifest {str(meta.get('sha256'))[:12]}…, "
                        f"current {facts.sha256[:12]}…)"
                    )

    for rel_path in missing:
        problems.append(f"missing generated note: {rel_path}")
    for rel_path in changed:
        problems.append(f"stale generated note (content differs): {rel_path}")
    for rel_path in deleted:
        problems.append(f"stale generated note (source removed or renamed): {rel_path}")
    for failure in index.parse_failures:
        problems.append(f"extraction problem: {failure['path']}: {failure['error']}")

    warnings: list[str] = []
    for collision in index.collisions:
        warnings.append(
            "source-note mapping collision on "
            f"'{collision['base']}': {', '.join(collision['paths'])} "
            "(resolved with a deterministic hash suffix)"
        )

    unresolved, ambiguous = validate_links(index)
    for item in unresolved:
        problems.append(f"unresolved link: {item}")
    for item in ambiguous:
        problems.append(f"ambiguous link: {item}")

    for path in sorted(KG_DIR.rglob("*.md")):
        rel_path = rel(path)
        if not path.read_text(encoding="utf-8", errors="replace").startswith("---"):
            problems.append(f"malformed note metadata (missing frontmatter): {rel_path}")

    if warnings and getattr(args, "strict", False):
        problems.extend(warnings)

    print(f"[knowledge-graph] indexed {len(index.files)} source files")
    print(f"[knowledge-graph] missing notes: {len(missing)}")
    print(f"[knowledge-graph] stale notes: {len(changed) + len(deleted)}")
    print(f"[knowledge-graph] unresolved links: {len(unresolved)}")
    if warnings:
        print(f"[knowledge-graph] warnings ({len(warnings)}):")
        for warning in warnings:
            print(f"  - {warning}")
    if problems:
        print(f"[knowledge-graph] FAILED with {len(problems)} problem(s):")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("[knowledge-graph] knowledge graph is up to date")
    return 0


def command_report(args: argparse.Namespace) -> int:
    index = build_index()
    outputs = generated_outputs(index)
    existing = existing_generated_outputs()

    missing = [
        rel_path
        for rel_path in outputs
        if not rel_path.endswith("manifest.json")
        and not (VAULT_ROOT / rel_path).exists()
    ]
    stale = [
        rel_path
        for rel_path in outputs
        if not rel_path.endswith("manifest.json")
        and (VAULT_ROOT / rel_path).exists()
        and (VAULT_ROOT / rel_path).read_text(encoding="utf-8") != outputs[rel_path]
    ]
    orphans = [rel_path for rel_path in existing if rel_path not in outputs]
    unresolved, ambiguous = validate_links(index)

    curated = [
        rel(p)
        for p in sorted(KG_DIR.rglob("*.md"))
        if not rel(p).startswith("docs/knowledge_graph/generated/")
    ]

    edge_count = sum(len(set(f.imports)) for f in index.files.values())
    source_test_pairs = sum(len(index.tests_for(path)) for path in index.files)
    non_python = sorted(
        {p for p in index.files if index.files[p].language != "python"}
    )

    print("JobAgent knowledge graph report")
    print("=" * 60)
    print(f"Repository root      : {REPO_ROOT}")
    print(f"Vault root           : {VAULT_ROOT}")
    print(f"Knowledge directory  : {rel(KG_DIR)}")
    print("")
    print("Sources")
    print(f"  indexed source files : {len(index.files)}")
    print(f"  indexed test files   : {sum(1 for f in index.files.values() if f.kind == 'test')}")
    print(f"  configuration files  : {len(index.config_files)}")
    print(f"  non-code assets      : {len(index.non_code)}")
    print(f"  non-Python sources   : {len(non_python)}")
    print("")
    print("Notes")
    print(f"  curated notes        : {len(curated)}")
    print(f"  generated notes      : {len(outputs) - 1}")
    print(f"  missing generated    : {len(missing)}")
    print(f"  stale generated      : {len(stale)}")
    print(f"  orphaned generated   : {len(orphans)}")
    print("")
    print("Graph")
    print(f"  dependency edges     : {edge_count}")
    print(f"  source->test links   : {source_test_pairs}")
    print(f"  unresolved links     : {len(unresolved)}")
    print(f"  ambiguous links      : {len(ambiguous)}")
    print(f"  note-id collisions   : {len(index.collisions)}")
    print(f"  extraction problems  : {len(index.parse_failures)}")
    print("")
    print("Indexer limitations")
    print("  - Python is parsed exactly with the standard-library ast module.")
    print("  - Other languages use a bounded text scanner and are marked")
    print("    'approximate'; their edges must be verified by hand.")
    print("  - Import edges prove a reference, not an executed call.")
    print("  - Dynamically dispatched, decorated and injected call sites are")
    print("    not resolved; use registered_entry_point evidence instead.")
    print("  - Test mapping is import-based; name heuristics are weak only.")
    print("  - Generated notes contain no wall-clock timestamps, so a rebuild")
    print("    over unchanged sources produces byte-identical output.")
    print("")

    if missing:
        print("Missing generated notes:")
        for item in missing:
            print(f"  - {item}")
    if stale:
        print("Stale generated notes:")
        for item in stale:
            print(f"  - {item}")
    if orphans:
        print("Orphaned generated notes:")
        for item in orphans:
            print(f"  - {item}")
    if unresolved:
        print("Unresolved links:")
        for item in unresolved:
            print(f"  - {item}")
    if ambiguous:
        print("Ambiguous links:")
        for item in ambiguous:
            print(f"  - {item}")
    if index.parse_failures:
        print("Extraction problems:")
        for failure in index.parse_failures:
            print(f"  - {failure['path']}: {failure['error']}")
    return 0


def command_show(args: argparse.Namespace) -> int:
    raw = args.path
    candidate = (REPO_ROOT / raw).resolve()
    try:
        rel_path = candidate.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        print(f"[knowledge-graph] path escapes the repository: {raw}")
        return 2
    if not candidate.exists() or not candidate.is_file():
        print(f"[knowledge-graph] not a file: {raw}")
        return 2

    index = build_index()
    facts = index.files.get(rel_path)
    if facts is None:
        print(f"[knowledge-graph] file is not indexed: {rel_path}")
        print("  (it may be excluded by the indexing rules)")
        return 2

    note_id = index.note_ids[rel_path]
    print(f"Repository path : {rel_path}")
    print(f"Generated note  : docs/knowledge_graph/generated/modules/{note_id}.md")
    print(f"Subsystem       : {facts.subsystem}")
    print(f"Language        : {facts.language} ({facts.extraction})")
    print(f"SHA256          : {facts.sha256}")
    print("")
    print("Entry points")
    for entry in facts.entry_points[:20]:
        print(f"  - {entry['name']} ({entry['kind']}, line {entry['line']})")
    print("")
    print("Dependencies (imports)")
    for target in sorted(set(facts.imports)):
        print(f"  - {target}")
    print("")
    print("Dependents (importers)")
    for target in index.dependents(rel_path):
        print(f"  - {target}")
    print("")
    print("Related tests")
    tests = index.tests_for(rel_path)
    if tests:
        for test in tests:
            print(f"  - {test}")
    else:
        print("  (none import this module directly)")
    heuristic = heuristic_tests_for(index, rel_path)
    if heuristic:
        print("  name-based candidates (weak):")
        for test in heuristic:
            print(f"    - {test}")
    return 0


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="knowledge_graph.py",
        description=(
            "Build and validate the JobAgent Obsidian knowledge graph. "
            "Offline, deterministic, and free of runtime side effects."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    build_cmd = sub.add_parser("build", help="Regenerate the structural graph.")
    build_cmd.set_defaults(func=command_build)

    check_cmd = sub.add_parser(
        "check", help="Validate graph freshness without writing files."
    )
    check_cmd.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings (such as note-id collisions) as failures.",
    )
    check_cmd.set_defaults(func=command_check)

    report_cmd = sub.add_parser("report", help="Human-readable graph summary.")
    report_cmd.set_defaults(func=command_report)

    show_cmd = sub.add_parser(
        "show", help="Show the note, dependencies and tests for one file."
    )
    show_cmd.add_argument("path", help="Repository-relative path.")
    show_cmd.set_defaults(func=command_show)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
