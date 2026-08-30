from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from apps.knowledge.db import (
    Question,
    QuestionAlias,
    QuestionKeyword,
    engine,
    ensure_fts,
    get_session,
)
from apps.knowledge.store import KnowledgeStore

APPLIED_LOG = ROOT / "data" / "applied_jobs.json"
OUTREACH_LOG = ROOT / "data" / "outreach_log.json"
LOGS_DIR = ROOT / "logs"
CONFIG_DIR = ROOT / "config"
KNOWLEDGE_PATH = CONFIG_DIR / "knowledge.json"
SEMANTIC_INDEX_PATH = CONFIG_DIR / "semantic_index.json"
BACKUP_DIR = CONFIG_DIR / "backups"


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Rebuild the external-content FTS5 question index so retrieval is
    # in sync with the questions table. Never fatal: a failure here must
    # not take the whole dashboard down.
    try:
        created = ensure_fts(engine)
        print(
            f"[dashboard] fts index {'created' if created else 'refreshed'}"
        )
    except Exception as exc:
        print(
            f"[dashboard] fts bootstrap skipped: "
            f"{type(exc).__name__}: {exc}"
        )
    yield


app = FastAPI(title="Jobagent Dashboard", version="1.0.0", lifespan=lifespan)

AVAILABLE_BOARDS = ["linkedin", "glassdoor", "indeed", "wellfound", "ats"]

VALID_JOB_TYPES = ["Full-time", "Part-time", "Contract", "Internship", "Temporary", "Volunteer", "Freelance"]
VALID_PROVIDERS = ["greenhouse", "lever", "ashby", "workable"]

# statuses that mean the HR contact actually got a message/invite
# (mirrors core/outreach/linkedin_hr.py SUCCESS_STATUSES)
OUTREACH_CONTACTED_STATUSES = ("sent_note", "sent_message", "pending")


class RunState:
    def __init__(self) -> None:
        self.process: subprocess.Popen | None = None
        self.started_at: float | None = None
        self.command: list[str] = []
        self.log_file: Path | None = None
        self.lock = threading.Lock()
        self.last_exit_code: int | None = None
        self.last_finished_at: float | None = None


RUN = RunState()


class RunRequest(BaseModel):
    boards: list[str] = ["linkedin"]
    career_pages: bool = False
    career_url: str | None = None
    outreach: bool = False
    headless: bool = False
    auto_submit: bool = True
    limit: int | None = None  # None = use search_config default; 0 = unlimited


class SearchConfigUpdate(BaseModel):
    keywords: list[str]
    location: str
    job_type: list[str] = []
    min_salary: int = 0
    easy_apply_only: bool = True
    allow_external_applications: bool = False
    auto_submit: bool = True
    max_applications_per_run: int = 5
    max_pages_per_keyword: int = 3
    max_agent_steps_per_job: int = 15
    max_outreach_per_run: int | None = None
    outreach_role: str | None = None
    outreach_companies: list[str] | None = None


class CareerPageAdd(BaseModel):
    url: str
    comment: str | None = None


class KnowledgeEntry(BaseModel):
    key: str
    question: str
    answer: str


class PendingQuestionAnswer(BaseModel):
    key: str | None = None
    question: str | None = None
    answer: str
    kind: str | None = None
    options: list[str] = []


class QuestionUpsert(BaseModel):
    semantic_key: str
    question: str
    answer: str = ""
    canonical: str | None = None
    category: str | None = None
    technology: str | None = None
    aliases: list[str] = []
    keywords: list[str] = []


def _run_log_path() -> Path:
    LOGS_DIR.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return LOGS_DIR / f"run_dashboard_{ts}.log"


def _build_command(req: RunRequest) -> list[str]:
    boards = [b.strip().lower() for b in req.boards if b and b.strip()]
    for b in boards:
        if b not in AVAILABLE_BOARDS:
            raise HTTPException(status_code=400, detail=f"unknown board: {b}")

    cmd = [sys.executable, "-u", "main.py", "--boards", ",".join(boards) if boards else ""]
    if req.career_url:
        cmd += ["--career-url", req.career_url.strip()]
    elif req.career_pages:
        cmd.append("--career-pages")
    if req.outreach:
        cmd.append("--outreach")
    if req.headless:
        cmd.append("--headless")
    if req.auto_submit:
        cmd.append("--auto-submit")
    if req.limit is not None:
        if req.limit < 0:
            raise HTTPException(status_code=400, detail="limit must be >= 0 (0 = unlimited)")
        cmd += ["--limit", str(req.limit)]
    return cmd


@app.post("/api/run/start")
def run_start(req: RunRequest):
    with RUN.lock:
        if RUN.process is not None and RUN.process.poll() is None:
            raise HTTPException(status_code=409, detail="A run is already active. Stop it first.")
        if not req.boards and not req.career_pages and not req.career_url and not req.outreach:
            raise HTTPException(status_code=400, detail="Select at least one board or enable career pages / outreach.")

        cmd = _build_command(req)
        log_path = _run_log_path()
        env = {**os.environ, "PYTHONUNBUFFERED": "1"}
        try:
            RUN.process = subprocess.Popen(
                cmd,
                cwd=str(ROOT),
                stdout=open(log_path, "a", encoding="utf-8"),
                stderr=subprocess.STDOUT,
                env=env,
                start_new_session=True,
            )
        except OSError as exc:
            raise HTTPException(status_code=500, detail=f"failed to launch agent: {exc}")

        RUN.started_at = time.time()
        RUN.command = cmd
        RUN.log_file = log_path
        RUN.last_exit_code = None

    return {
        "started": True,
        "pid": RUN.process.pid,
        "command": cmd,
        "log_file": log_path.name,
    }


@app.post("/api/run/stop")
def run_stop():
    with RUN.lock:
        proc = RUN.process
        if proc is None or proc.poll() is not None:
            return {"stopped": False, "detail": "no active run"}
        try:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
        except OSError as exc:
            raise HTTPException(status_code=500, detail=f"failed to stop: {exc}")
        RUN.last_exit_code = proc.returncode
        RUN.last_finished_at = time.time()
        return {"stopped": True, "exit_code": proc.returncode}


@app.get("/api/run/status")
def run_status(lines: int = Query(120, ge=10, le=1000)):
    with RUN.lock:
        proc = RUN.process
        running = proc is not None and proc.poll() is None
        exit_code = None
        if proc is not None and proc.poll() is not None:
            exit_code = proc.returncode
            RUN.last_exit_code = exit_code
            RUN.last_finished_at = time.time()
        started_at = RUN.started_at
        command = RUN.command
        log_name = RUN.log_file.name if RUN.log_file else None

    tail: list[str] = []
    error_lines: list[str] = []
    if log_name:
        path = LOGS_DIR / log_name
        if path.exists():
            try:
                all_lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
                tail = all_lines[-lines:]
                error_lines = [
                    ln for ln in all_lines if re.search(r"error|exception|traceback|failed|critical|warn", ln, re.I)
                ][-50:]
            except OSError:
                pass

    return {
        "running": running,
        "exit_code": exit_code,
        "last_exit_code": RUN.last_exit_code,
        "started_at": datetime.fromtimestamp(started_at, tz=timezone.utc).isoformat() if started_at else None,
        "elapsed_seconds": round(time.time() - started_at, 1) if started_at and running else None,
        "command": command,
        "log_file": log_name,
        "lines": tail,
        "error_lines": error_lines,
    }


# ============================================================
# Config CRUD helpers
# ============================================================


def _backup_and_write(path: Path, content: str) -> str:
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backup_name = f"{path.name}.{datetime.now().strftime('%Y%m%d_%H%M%S')}.bak"
    if path.exists():
        shutil.copy2(path, BACKUP_DIR / backup_name)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.replace(path)
    return backup_name


def _read_json_config(name: str) -> dict:
    path = CONFIG_DIR / name
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"{name} not found")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=500, detail=f"{name} is invalid JSON: {exc}")


def _write_json_config(name: str, data: dict) -> dict:
    path = CONFIG_DIR / name
    backup = _backup_and_write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    return {"saved": True, "file": f"config/{name}", "backup": backup}


@app.get("/api/config/search")
def get_search_config():
    cfg = _read_json_config("search_config.json")
    return {"config": cfg, "available_boards": AVAILABLE_BOARDS, "valid_job_types": VALID_JOB_TYPES}


@app.put("/api/config/search")
def put_search_config(update: SearchConfigUpdate):
    current = _read_json_config("search_config.json")
    data = update.model_dump(exclude_none=False)
    # preserve keys we don't manage from the UI
    for key, value in current.items():
        if key not in data:
            data[key] = value
    if update.max_outreach_per_run is None:
        data.pop("max_outreach_per_run", None)
    else:
        data["max_outreach_per_run"] = update.max_outreach_per_run
    if update.outreach_role is None:
        data.pop("outreach_role", None)
    else:
        data["outreach_role"] = update.outreach_role
    if update.outreach_companies is None:
        data.pop("outreach_companies", None)
    else:
        data["outreach_companies"] = update.outreach_companies
    if not data.get("keywords"):
        raise HTTPException(status_code=400, detail="keywords cannot be empty")
    return _write_json_config("search_config.json", data)


@app.get("/api/config/ats")
def get_ats_config():
    return {"config": _read_json_config("ats_config.json"), "valid_providers": VALID_PROVIDERS}


@app.put("/api/config/ats")
def put_ats_config(config: dict):
    current = _read_json_config("ats_config.json")
    merged = {**current, **config}
    providers = merged.get("enabled_providers", [])
    bad = [p for p in providers if p not in VALID_PROVIDERS]
    if bad:
        raise HTTPException(status_code=400, detail=f"unknown providers: {bad}")
    return _write_json_config("ats_config.json", merged)


@app.get("/api/config/profile")
def get_profile():
    return {"config": _read_json_config("profile.json")}


@app.put("/api/config/profile")
def put_profile(config: dict):
    if not isinstance(config, dict):
        raise HTTPException(status_code=400, detail="profile must be a JSON object")
    if not config.get("email"):
        raise HTTPException(status_code=400, detail="profile.email is required")
    return _write_json_config("profile.json", config)


# ---- career pages (career_pages.txt) ----


def _parse_career_pages() -> list[dict]:
    """Return entries preserving comments: [{type: comment|url|blank, text}]."""
    path = CONFIG_DIR / "career_pages.txt"
    entries: list[dict] = []
    if not path.exists():
        return entries
    pending_comment: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if stripped.startswith("#"):
            pending_comment.append(stripped.lstrip("# ").strip())
            continue
        if not stripped:
            entries.append({"type": "blank"})
            continue
        entries.append({
            "type": "url",
            "url": stripped,
            "comment": pending_comment[-1] if pending_comment else None,
        })
        pending_comment = []
    return entries


@app.get("/api/config/career_pages")
def get_career_pages():
    entries = _parse_career_pages()
    pages = [e for e in entries if e["type"] == "url"]
    return {"pages": pages, "count": len(pages), "raw_entries": entries}


@app.post("/api/config/career_pages")
def add_career_page(item: CareerPageAdd):
    url = item.url.strip()
    if not url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="URL must start with http:// or https://")
    existing = {e["url"].rstrip("/") for e in _parse_career_pages() if e["type"] == "url"}
    if url.rstrip("/") in existing:
        raise HTTPException(status_code=409, detail="This career page already exists")
    path = CONFIG_DIR / "career_pages.txt"
    block = ""
    if item.comment:
        block += f"# {item.comment}\n"
    block += f"{url}\n"
    current = path.read_text(encoding="utf-8") if path.exists() else ""
    if current and not current.endswith("\n"):
        current += "\n"
    _backup_and_write(path, current + "\n" + block)
    return {"added": url}


@app.delete("/api/config/career_pages")
def delete_career_page(url: str = Query(...)):
    target = url.rstrip("/")
    path = CONFIG_DIR / "career_pages.txt"
    if not path.exists():
        raise HTTPException(status_code=404, detail="career_pages.txt not found")
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    kept: list[str] = []
    removed = False
    pending_comments: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#"):
            pending_comments.append(line)
            kept.append(line)
            continue
        if stripped and stripped.rstrip("/") == target:
            removed = True
            # also drop the comment lines directly above this URL
            while kept and kept[-1] in pending_comments:
                kept.pop()
                pending_comments.pop()
            continue
        pending_comments = []
        kept.append(line)
    if not removed:
        raise HTTPException(status_code=404, detail=f"URL not found: {url}")
    _backup_and_write(path, "".join(kept))
    return {"removed": url}


# ---- knowledge base (knowledge.json answers) ----


@app.get("/api/config/knowledge")
def get_knowledge(q: str | None = Query(None)):
    data = _read_json_config("knowledge.json")
    answers = data.get("answers", {})
    items = []
    needle = q.lower() if q else None
    for key, entry in answers.items():
        question = str(entry.get("question", ""))
        answer = str(entry.get("answer", ""))
        if needle and needle not in question.lower() and needle not in answer.lower() and needle not in key.lower():
            continue
        items.append({
            "key": key,
            "question": question.split("|")[0].strip(),
            "answer": answer,
            "source": entry.get("source"),
            "answer_status": entry.get("answer_status"),
        })
    return {
        "count": len(items),
        "total": len(answers),
        "entries": sorted(items, key=lambda e: e["key"]),
        "updated_at": data.get("updated_at"),
    }


@app.put("/api/config/knowledge")
def upsert_knowledge(entry: KnowledgeEntry):
    data = _read_json_config("knowledge.json")
    answers = data.setdefault("answers", {})
    existing = answers.get(entry.key, {})
    semantic_terms = existing.get("semantic_terms") or [
        entry.key.replace("_", " "),
        entry.question.lower(),
    ]
    answers[entry.key] = {
        **existing,
        "canonical": entry.key,
        "question": entry.question,
        "answer": entry.answer,
        "source": "manual",
        "confidence": 1.0,
        "semantic_key": entry.key,
        "answer_status": "answered",
        "semantic_terms": semantic_terms,
    }
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    return _write_json_config("knowledge.json", data)


@app.delete("/api/config/knowledge")
def delete_knowledge(key: str = Query(...)):
    data = _read_json_config("knowledge.json")
    answers = data.get("answers", {})
    if key not in answers:
        raise HTTPException(status_code=404, detail=f"knowledge key not found: {key}")
    del answers[key]
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    return _write_json_config("knowledge.json", data)


# ============================================================
# Pending questions (knowledge.json unknowns / placeholder answers)
# ============================================================


def _load_knowledge_document() -> dict:
    """Tolerant loader — unlike _read_json_config it tolerates a missing file."""
    if not KNOWLEDGE_PATH.exists():
        return {}
    try:
        return json.loads(KNOWLEDGE_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _atomic_write_knowledge(data: dict) -> None:
    # mirrors the tmp+replace pattern used by KnowledgeStore._save()
    tmp = KNOWLEDGE_PATH.with_suffix(KNOWLEDGE_PATH.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(KNOWLEDGE_PATH)


def _normalized_question(text: str) -> str:
    return " ".join(str(text or "").lower().split())


def _resolved_answer_keys(data: dict) -> tuple[set[str], set[str]]:
    """Canonical keys + normalized question texts that already have usable answers."""
    keys: set[str] = set()
    texts: set[str] = set()
    for key, entry in data.get("answers", {}).items():
        if not isinstance(entry, dict):
            continue
        status = str(entry.get("answer_status") or "").lower()
        if status == "dismissed":
            continue
        if not str(entry.get("answer") or "").strip() or status == "unanswered":
            continue
        keys.add(key)
        text = _normalized_question(entry.get("question") or key)
        if text:
            texts.add(text)
    return keys, texts


def _pending_question_items(data: dict) -> list[dict]:
    """
    Aggregate unresolved questions from knowledge.json.

    Sources merged under their canonical key:
      - unknown_questions[] recorded by the form engine at runtime
        (authoritative for ask counts / options / kind)
      - answers[] placeholder entries (empty answer or answer_status
        == 'unanswered') that have no unknown record

    Items whose question already resolves against a real answer
    (by key or normalized question text) are excluded.
    """
    resolved_keys, resolved_texts = _resolved_answer_keys(data)

    def _metadata_of(entry: dict) -> dict:
        metadata = entry.get("metadata")
        return metadata if isinstance(metadata, dict) else {}

    items: dict[str, dict] = {}

    # runtime-recorded unknown questions first (they carry counters)
    for key, entry in data.get("unknown_questions", {}).items():
        if not isinstance(entry, dict):
            continue
        if str(entry.get("status") or "needs_resolution").lower() == "dismissed":
            continue
        question = str(entry.get("question") or key).strip()
        normalized = _normalized_question(question)
        if key in resolved_keys or (normalized and normalized in resolved_texts):
            continue
        try:
            times_seen = int(float(entry.get("times_seen", 0) or 0))
        except (TypeError, ValueError):
            times_seen = 0
        metadata = _metadata_of(entry)
        items[key] = {
            "key": key,
            "question": question.split("|")[0].strip() or key,
            "kind": metadata.get("kind"),
            "options": [str(o) for o in metadata.get("options") or []],
            "asked_count": times_seen,
            "last_asked_at": entry.get("last_seen"),
            "suggested_answer": str(entry.get("suggested_answer") or "").strip(),
            "reason": str(metadata.get("reason") or "").strip() or None,
            "sources": ["unknown_question"],
        }

    # placeholder answers without an unknown record
    for key, entry in data.get("answers", {}).items():
        if not isinstance(entry, dict) or key in items:
            continue
        status = str(entry.get("answer_status") or "").lower()
        if status == "dismissed" or key in resolved_keys:
            continue
        question = str(entry.get("question") or key).strip()
        normalized = _normalized_question(question)
        if normalized and normalized in resolved_texts:
            continue
        metadata = _metadata_of(entry)
        items[key] = {
            "key": key,
            "question": question.split("|")[0].strip() or key,
            "kind": metadata.get("kind"),
            "options": [str(o) for o in metadata.get("options") or []],
            "asked_count": 0,
            "last_asked_at": entry.get("updated_at"),
            "suggested_answer": "",
            "reason": None,
            "sources": ["knowledge_answer"],
        }

    return sorted(
        list(items.values()),
        key=lambda i: (-i["asked_count"], str(i.get("last_asked_at") or ""), i["key"]),
    )


@app.get("/api/questions/pending")
def pending_questions(limit: int = Query(200, ge=1, le=1000)):
    data = _load_knowledge_document()
    items = _pending_question_items(data)
    return {
        "count": len(items),
        "questions": items[:limit],
        "knowledge_updated_at": data.get("updated_at"),
    }


def _finalize_answered_entry(canonical: str, preserved: dict) -> dict | None:
    """
    KnowledgeStore.save() owns the on-disk format; this only stamps the
    dashboard bookkeeping fields (answer_status + preserved semantic
    enrichment from any prior entry) onto the freshly saved entry.
    """
    data = _load_knowledge_document()
    entry = data.get("answers", {}).get(canonical)
    if not isinstance(entry, dict):
        return None
    entry["answer_status"] = "answered"
    entry.setdefault("semantic_key", canonical)
    for field, value in preserved.items():
        entry.setdefault(field, value)
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    _atomic_write_knowledge(data)
    return entry


@app.post("/api/questions/answer")
def answer_pending_question(item: PendingQuestionAnswer):
    answer = item.answer.strip()
    if not answer:
        raise HTTPException(status_code=400, detail="answer must not be empty")
    key = (item.key or "").strip()
    question = (item.question or "").strip()
    if not key and not question:
        raise HTTPException(status_code=400, detail="provide either 'key' or 'question'")

    data = _load_knowledge_document()
    answers = data.get("answers", {}) if isinstance(data.get("answers"), dict) else {}
    unknowns = data.get("unknown_questions", {}) if isinstance(data.get("unknown_questions"), dict) else {}

    entry = answers.get(key) if key else None
    if not isinstance(entry, dict):
        entry = None
    if entry is None and question:
        needle = _normalized_question(question)
        entry = next(
            (c for c in answers.values() if isinstance(c, dict) and _normalized_question(c.get("question") or "") == needle),
            None,
        )

    unknown_entry = unknowns.get(key) if key else None
    if not isinstance(unknown_entry, dict):
        unknown_entry = None
    if unknown_entry is None and question:
        needle = _normalized_question(question)
        unknown_entry = next(
            (c for c in unknowns.values() if isinstance(c, dict) and _normalized_question(c.get("question") or "") == needle),
            None,
        )

    if entry is not None:
        question = str(entry.get("question") or question or key).strip()
    elif unknown_entry is not None:
        question = str(unknown_entry.get("question") or question or key).strip()
    if not question:
        raise HTTPException(status_code=404, detail="pending question not found; provide 'key' or 'question'")

    metadata: dict = {}
    if isinstance(unknown_entry, dict) and isinstance(unknown_entry.get("metadata"), dict):
        metadata.update(unknown_entry["metadata"])
    metadata.pop("reason", None)
    if item.kind:
        metadata["kind"] = item.kind
    if item.options:
        metadata["options"] = item.options

    # save() rewrites the entry wholesale — keep semantic enrichment
    preserved = {f: entry[f] for f in ("semantic_key", "semantic_terms") if isinstance(entry, dict) and entry.get(f)}

    store = KnowledgeStore(KNOWLEDGE_PATH)
    store.save(question, answer, source="user", confidence=1.0, metadata=metadata)

    canonical = store.canonical(question)
    final = _finalize_answered_entry(canonical, preserved)
    if final is None:
        raise HTTPException(status_code=500, detail=f"knowledge entry missing after save: {canonical}")
    return {"saved": True, "key": canonical, "entry": final}


@app.delete("/api/questions/pending/{key}")
def dismiss_pending_question(key: str):
    """Dismiss without deleting history: mark status 'dismissed' in place."""
    data = _load_knowledge_document()
    changed = False

    unknowns = data.get("unknown_questions")
    if not isinstance(unknowns, dict):
        unknowns = {}
        data["unknown_questions"] = unknowns
    unknown_entry = unknowns.get(key)
    if isinstance(unknown_entry, dict) and str(unknown_entry.get("status") or "").lower() != "dismissed":
        unknown_entry["status"] = "dismissed"
        unknown_entry["dismissed_at"] = datetime.now(timezone.utc).isoformat()
        changed = True

    answers = data.get("answers")
    if not isinstance(answers, dict):
        answers = {}
        data["answers"] = answers
    answer_entry = answers.get(key)
    if isinstance(answer_entry, dict) and not str(answer_entry.get("answer") or "").strip():
        answer_entry["answer_status"] = "dismissed"
        changed = True

    if not changed:
        raise HTTPException(status_code=404, detail=f"pending question not found: {key}")
    data["updated_at"] = datetime.now(timezone.utc).isoformat()
    _atomic_write_knowledge(data)
    return {"dismissed": True, "key": key}


@app.get("/api/questions/index/status")
def questions_index_status():
    """Compare config/knowledge.json freshness against the semantic index artifact."""
    knowledge_mtime = KNOWLEDGE_PATH.stat().st_mtime if KNOWLEDGE_PATH.exists() else None
    index_mtime = SEMANTIC_INDEX_PATH.stat().st_mtime if SEMANTIC_INDEX_PATH.exists() else None

    def _iso(ts: float | None) -> str | None:
        return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat() if ts else None

    if knowledge_mtime is None:
        index_stale = False
    elif index_mtime is None:
        index_stale = True
    else:
        index_stale = knowledge_mtime > index_mtime

    return {
        "index_exists": index_mtime is not None,
        "index_stale": index_stale,
        "last_built_at": _iso(index_mtime),
        "knowledge_updated_at": _iso(knowledge_mtime),
    }


# ============================================================
# Question bank CRUD (SQLite: questions / aliases / keywords)
# ============================================================


def _question_to_dict(q: Question) -> dict:
    return {
        "id": q.id,
        "semantic_key": q.semantic_key,
        "canonical": q.canonical,
        "question": q.question,
        "answer": q.answer,
        "answer_status": q.answer_status,
        "source": q.source,
        "confidence": q.confidence,
        "category": q.category,
        "technology": q.technology,
        "frequency": q.frequency,
        "required_count": q.required_count,
        "optional_count": q.optional_count,
        "company_count": q.company_count,
        "question_id": q.question_id,
        "has_embedding": q.embedding is not None,
        "aliases": [a.alias for a in q.aliases],
        "keywords": [k.keyword for k in q.keywords],
        "created_at": q.created_at.isoformat() if q.created_at else None,
        "updated_at": q.updated_at.isoformat() if q.updated_at else None,
    }


@app.get("/api/questions/meta")
def questions_meta():
    session = get_session()
    try:
        categories = [
            row[0]
            for row in session.execute(
                select(Question.category)
                .where(Question.category.is_not(None))
                .distinct()
                .order_by(Question.category)
            )
        ]
        status_rows = session.execute(
            select(Question.answer_status, func.count()).group_by(Question.answer_status)
        )
        status_counts = {status: count for status, count in status_rows}
        total = session.scalar(select(func.count()).select_from(Question))
        return {
            "total": total,
            "status_counts": status_counts,
            "categories": categories,
        }
    finally:
        session.close()


@app.get("/api/questions")
def list_questions(
    q: str | None = Query(None),
    status: str | None = Query(None),
    category: str | None = Query(None),
    sort: str = Query("frequency", pattern="^(frequency|recent|alpha)$"),
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    session = get_session()
    try:
        stmt = select(Question).options(
            selectinload(Question.aliases), selectinload(Question.keywords)
        )
        if status:
            stmt = stmt.where(Question.answer_status == status)
        if category:
            stmt = stmt.where(Question.category == category)

        rows = list(session.scalars(stmt))
        needle = q.lower() if q else None
        if needle:
            def _matches(row: Question) -> bool:
                haystack = " ".join(
                    [
                        row.semantic_key or "",
                        row.canonical or "",
                        row.question or "",
                        row.answer or "",
                        row.category or "",
                        row.technology or "",
                        *[a.alias for a in row.aliases],
                        *[k.keyword for k in row.keywords],
                    ]
                ).lower()
                return needle in haystack
            rows = [row for row in rows if _matches(row)]

        total = len(rows)
        if sort == "frequency":
            rows.sort(key=lambda r: (-r.frequency, -(r.required_count + r.optional_count)))
        elif sort == "recent":
            rows.sort(key=lambda r: r.updated_at or r.created_at, reverse=True)
        else:
            rows.sort(key=lambda r: (r.question or "").lower())

        rows = rows[offset : offset + limit]
        return {"count": len(rows), "total": total, "questions": [_question_to_dict(r) for r in rows]}
    finally:
        session.close()


@app.post("/api/questions", status_code=201)
def create_question(item: QuestionUpsert):
    semantic_key = item.semantic_key.strip()
    if not semantic_key or not item.question.strip():
        raise HTTPException(status_code=400, detail="semantic_key and question are required")
    session = get_session()
    try:
        if session.scalar(select(Question).where(Question.semantic_key == semantic_key)):
            raise HTTPException(status_code=409, detail=f"semantic_key already exists: {semantic_key}")
        answer = item.answer.strip()
        question = Question(
            semantic_key=semantic_key,
            canonical=(item.canonical or "").strip() or semantic_key,
            question=item.question.strip(),
            answer=answer,
            answer_status="answered" if answer else "unanswered",
            source="dashboard",
            confidence=1.0 if answer else 0.0,
            category=(item.category or "").strip() or None,
            technology=(item.technology or "").strip() or None,
        )
        question.aliases = [QuestionAlias(alias=a.strip()) for a in item.aliases if a.strip()]
        question.keywords = [QuestionKeyword(keyword=k.strip()) for k in item.keywords if k.strip()]
        session.add(question)
        session.commit()
        session.refresh(question)
        return _question_to_dict(question)
    finally:
        session.close()


@app.put("/api/questions/{qid}")
def update_question(qid: int, item: QuestionUpsert):
    semantic_key = item.semantic_key.strip()
    if not semantic_key or not item.question.strip():
        raise HTTPException(status_code=400, detail="semantic_key and question are required")
    session = get_session()
    try:
        question = session.get(Question, qid)
        if question is None:
            raise HTTPException(status_code=404, detail=f"question not found: {qid}")
        duplicate = session.scalar(
            select(Question).where(Question.semantic_key == semantic_key, Question.id != qid)
        )
        if duplicate:
            raise HTTPException(status_code=409, detail=f"semantic_key already exists: {semantic_key}")

        text_changed = item.question.strip() != question.question
        question.semantic_key = semantic_key
        question.canonical = (item.canonical or "").strip() or semantic_key
        question.question = item.question.strip()
        answer = item.answer.strip()
        question.answer = answer
        question.answer_status = "answered" if answer else "unanswered"
        question.source = "dashboard"
        question.category = (item.category or "").strip() or None
        question.technology = (item.technology or "").strip() or None

        # question text drives the embedding — invalidate it so the next
        # migration/embedding run rebuilds it
        if text_changed:
            question.embedding = None
            question.embedding_model = None
            question.embedding_dimension = None
            question.embedding_updated_at = None

        question.aliases.clear()
        question.keywords.clear()
        session.flush()
        question.aliases = [QuestionAlias(alias=a.strip(), question_id=qid) for a in item.aliases if a.strip()]
        question.keywords = [QuestionKeyword(keyword=k.strip(), question_id=qid) for k in item.keywords if k.strip()]
        session.commit()
        session.refresh(question)
        return _question_to_dict(question)
    finally:
        session.close()


@app.delete("/api/questions/{qid}")
def delete_question(qid: int):
    session = get_session()
    try:
        question = session.get(Question, qid)
        if question is None:
            raise HTTPException(status_code=404, detail=f"question not found: {qid}")
        semantic_key = question.semantic_key
        session.delete(question)
        session.commit()
        return {"deleted": qid, "semantic_key": semantic_key}
    finally:
        session.close()


ERROR_PATTERNS: list[tuple[str, str, str, str]] = [
    (
        r"security|challenge|captcha|checkpoint",
        "warning",
        "LinkedIn showed a security challenge (CAPTCHA / checkpoint) and the agent stopped for safety.",
        "Run the agent in non-headless mode and solve the challenge manually; avoid very high application rates.",
    ),
    (
        r"Easy Apply not available",
        "info",
        "The job posting has no Easy Apply button, so it was skipped.",
        "Nothing to fix. Enable 'allow_external_applications' in search_config.json to also apply on company sites.",
    ),
    (
        r"TimeoutError|Timeout .*exceeded|timeout",
        "error",
        "A page element or navigation took too long to respond and the operation timed out.",
        "Usually a slow network or LinkedIn being unresponsive. Retry the job; if persistent, increase timeouts.",
    ),
    (
        r"Target page, context or browser has been closed|Target closed|Browser closed",
        "error",
        "The browser tab/context was closed while the agent was still working on the job.",
        "Often caused by a crash or manual interruption. Re-run the agent; check memory usage if it repeats.",
    ),
    (
        r"locator\.(click|fill|wait_for)",
        "error",
        "The agent could not find or interact with a form element (button/input) before timing out.",
        "LinkedIn's DOM likely changed or a modal blocked the click. Capture a screenshot with dom_debug.py and update selectors.",
    ),
    (
        r"Element is not visible|not attached to the DOM|intercept",
        "error",
        "An element existed but was hidden, removed, or covered by another element when clicked.",
        "Usually a loading overlay or an unexpected dialog. Retry; if consistent, add overlay-dismissal handling.",
    ),
    (
        r"net::ERR|NetError|ERR_NAME_NOT_RESOLVED|ERR_CONNECTION",
        "error",
        "A network-level failure occurred while loading a LinkedIn page.",
        "Check your internet connection / proxy / VPN settings and retry.",
    ),
    (
        r"LoginError|login failed|not logged in|signed out",
        "error",
        "LinkedIn authentication failed or the session expired mid-run.",
        "Re-login manually once via non-headless mode so data/browser_profile stores a fresh session.",
    ),
    (
        r"max.*steps|step limit|max_steps",
        "warning",
        "The agent hit its step limit before finishing this application.",
        "Raise 'max_agent_steps_per_job' in search_config.json, or the form may need answers missing from knowledge.json.",
    ),
    (
        r"ollama|llm|openrouter|provider",
        "warning",
        "The LLM answer provider failed while resolving a question.",
        "Ensure Ollama is running (or OpenRouter key is valid). Cached/knowledge answers are used first, so impact is limited.",
    ),
    (
        r"JSONDecodeError|Invalid JSON|corrupt",
        "error",
        "A state/config file could not be parsed as JSON.",
        "Restore from a backup or fix the malformed file mentioned in the message.",
    ),
    (
        r"limit reached|Daily.*limit",
        "info",
        "The configured per-run/daily application limit was reached, so the run stopped early.",
        "Expected behavior. Adjust 'max_applications_per_run' if you want more applications per run.",
    ),
    (
        r"answer_status|required question|unanswered|no answer",
        "warning",
        "A required form question had no confident answer available.",
        "Add the question/answer pair to config/knowledge.json so future forms can be filled automatically.",
    ),
]


def explain_error(note: str) -> dict:
    text = note or ""
    lowered = text.lower()
    for pattern, severity, explanation, suggestion in ERROR_PATTERNS:
        if re.search(pattern, lowered):
            return {
                "severity": severity,
                "explanation": explanation,
                "suggestion": suggestion,
            }
    if text:
        return {
            "severity": "error",
            "explanation": f"The agent raised an unexpected error: {text}",
            "suggestion": "Check the latest run log in logs/ for the full traceback around this failure.",
        }
    return {
        "severity": "info",
        "explanation": "No note recorded for this entry.",
        "suggestion": "",
    }


def load_entries() -> list[dict]:
    if not APPLIED_LOG.exists():
        return []
    try:
        rows = json.loads(APPLIED_LOG.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    if not isinstance(rows, list):
        return []
    return [r for r in rows if isinstance(r, dict)]


def load_outreach_entries() -> list[dict]:
    if not OUTREACH_LOG.exists():
        return []
    try:
        rows = json.loads(OUTREACH_LOG.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    if not isinstance(rows, list):
        return []
    return [r for r in rows if isinstance(r, dict)]


def parse_ts(value: str) -> datetime | None:
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None


@app.get("/")
def index():
    return FileResponse(ROOT / "dashboard" / "static" / "index.html")


@app.get("/api/summary")
def summary():
    entries = load_entries()
    now = datetime.now(timezone.utc)
    today = now.date().isoformat()

    status_counts = Counter(e.get("status", "unknown") for e in entries)
    applied_today = sum(
        1 for e in entries
        if e.get("status") == "applied" and str(e.get("timestamp", "")).startswith(today)
    )
    processed_today = sum(
        1 for e in entries
        if str(e.get("timestamp", "")).startswith(today)
    )

    trend = defaultdict(lambda: {"applied": 0, "skipped": 0, "failed": 0})
    for e in entries:
        ts = parse_ts(str(e.get("timestamp", "")))
        if not ts:
            continue
        day = ts.astimezone().date().isoformat()
        status = e.get("status", "unknown")
        if status in trend[day]:
            trend[day][status] += 1

    last_14_days = []
    for i in range(13, -1, -1):
        day = (now - timedelta(days=i)).date().isoformat()
        last_14_days.append({"date": day, **trend.get(day, {"applied": 0, "skipped": 0, "failed": 0})})

    by_source = Counter(e.get("application_type", "unknown") for e in entries)

    outreach_entries = load_outreach_entries()
    o_by_status = Counter(e.get("status", "unknown") for e in outreach_entries)
    o_total_contacted = sum(o_by_status.get(s, 0) for s in OUTREACH_CONTACTED_STATUSES)
    o_texted_today = sum(
        1 for e in outreach_entries
        if e.get("status") in OUTREACH_CONTACTED_STATUSES
        and str(e.get("timestamp", "")).startswith(today)
    )

    total = len(entries)
    success_rate = round(100 * status_counts.get("applied", 0) / total, 1) if total else 0.0

    config = {}
    try:
        config = json.loads((CONFIG_DIR / "search_config.json").read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        pass

    return {
        "total_processed": total,
        "status_counts": dict(status_counts),
        "applied_today": applied_today,
        "processed_today": processed_today,
        "success_rate": success_rate,
        "trend": last_14_days,
        "by_source": dict(by_source),
        "outreach": {
            "total_contacted": o_total_contacted,
            "texted_today": o_texted_today,
            "by_status": dict(o_by_status),
        },
        "config": {
            "keywords": config.get("keywords", []),
            "location": config.get("location", ""),
            "easy_apply_only": config.get("easy_apply_only", False),
            "auto_submit": config.get("auto_submit", False),
            "max_applications_per_run": config.get("max_applications_per_run"),
            "max_pages_per_keyword": config.get("max_pages_per_keyword"),
            "max_agent_steps_per_job": config.get("max_agent_steps_per_job"),
        },
        "generated_at": now.isoformat(),
    }


@app.get("/api/applications")
def applications(
    status: str | None = Query(None),
    q: str | None = Query(None),
    limit: int = Query(200, ge=1, le=2000),
):
    entries = load_entries()
    entries.sort(key=lambda e: str(e.get("timestamp", "")), reverse=True)
    result = []
    needle = q.lower() if q else None
    for e in entries:
        if status and e.get("status") != status:
            continue
        if needle:
            haystack = " ".join(
                str(e.get(k, "")) for k in ("title", "company", "note", "job_id")
            ).lower()
            if needle not in haystack:
                continue
        result.append(e)
        if len(result) >= limit:
            break
    return {"count": len(result), "applications": result}


@app.get("/api/outreach/summary")
def outreach_summary():
    entries = load_outreach_entries()
    now = datetime.now(timezone.utc)
    today = now.date().isoformat()

    by_status = Counter(e.get("status", "unknown") for e in entries)
    total_contacted = sum(by_status.get(s, 0) for s in OUTREACH_CONTACTED_STATUSES)
    texted_today = sum(
        1 for e in entries
        if e.get("status") in OUTREACH_CONTACTED_STATUSES
        and str(e.get("timestamp", "")).startswith(today)
    )

    per_company = Counter(
        (e.get("company") or "unknown")
        for e in entries if e.get("status") in OUTREACH_CONTACTED_STATUSES
    )
    top_companies = [
        {"company": company, "count": count}
        for company, count in per_company.most_common(10)
    ]

    trend: dict[str, dict] = defaultdict(lambda: {"texted": 0})
    for e in entries:
        if e.get("status") not in OUTREACH_CONTACTED_STATUSES:
            continue
        ts = parse_ts(str(e.get("timestamp", "")))
        if not ts:
            continue
        trend[ts.astimezone().date().isoformat()]["texted"] += 1

    # entries are bucketed by their LOCAL date (ts.astimezone()), so the
    # day labels must be generated from local time as well.
    local_now = now.astimezone()
    last_14_days = []
    for i in range(13, -1, -1):
        day = (local_now - timedelta(days=i)).date().isoformat()
        last_14_days.append({"date": day, **trend.get(day, {"texted": 0})})

    return {
        "total_contacted": total_contacted,
        "total_attempts": len(entries),
        "texted_today": texted_today,
        "by_status": dict(by_status),
        "top_companies": top_companies,
        "trend": last_14_days,
        "generated_at": now.isoformat(),
    }


@app.get("/api/outreach/contacts")
def outreach_contacts(
    status: str | None = None,
    q: str | None = None,
    limit: int = Query(200, ge=1, le=1000),
):
    entries = load_outreach_entries()
    entries.sort(key=lambda e: str(e.get("timestamp", "")), reverse=True)
    needle = q.lower() if q else None
    result = []
    for e in entries:
        if status and e.get("status") != status:
            continue
        if needle:
            haystack = " ".join(
                str(e.get(k, "")) for k in ("name", "company", "profile_url")
            ).lower()
            if needle not in haystack:
                continue
        result.append(e)
        if len(result) >= limit:
            break
    return {"count": len(result), "contacts": result}


@app.get("/api/errors")
def errors(limit: int = Query(100, ge=1, le=500)):
    entries = load_entries()
    failed = [e for e in entries if e.get("status") == "failed"]
    skipped_with_notes = [
        e for e in entries
        if e.get("status") == "skipped" and e.get("note")
        and not re.search(r"Easy Apply not available", str(e.get("note", "")), re.I)
    ]
    out = []
    for e in sorted(failed + skipped_with_notes, key=lambda x: str(x.get("timestamp", "")), reverse=True)[:limit]:
        info = explain_error(str(e.get("note", "")))
        out.append({
            "job_id": e.get("job_id"),
            "title": e.get("title"),
            "company": e.get("company"),
            "status": e.get("status"),
            "note": e.get("note"),
            "timestamp": e.get("timestamp"),
            "application_url": e.get("application_url"),
            **info,
        })
    severity_counts = Counter(o["severity"] for o in out)
    return {"count": len(out), "severity_counts": dict(severity_counts), "errors": out}


@app.get("/api/logs")
def list_logs():
    if not LOGS_DIR.exists():
        return {"logs": []}
    files = sorted(LOGS_DIR.glob("run_*.log"), reverse=True)
    return {
        "logs": [
            {
                "name": f.name,
                "size_bytes": f.stat().st_size,
                "modified": datetime.fromtimestamp(f.stat().st_mtime, tz=timezone.utc).isoformat(),
            }
            for f in files[:50]
        ]
    }


ERROR_LINE_RE = re.compile(
    r"error|exception|traceback|failed|critical|warn", re.I
)


@app.get("/api/logs/tail")
def tail_log(name: str | None = Query(None), lines: int = Query(300, ge=10, le=2000)):
    if name:
        safe = Path(name).name
        path = LOGS_DIR / safe
        if not path.exists() or path.parent != LOGS_DIR:
            raise HTTPException(status_code=404, detail="log file not found")
    else:
        files = sorted(LOGS_DIR.glob("run_*.log"), reverse=True) if LOGS_DIR.exists() else []
        if not files:
            return {"file": None, "lines": [], "error_lines": []}
        path = files[0]

    try:
        content = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    all_lines = content.splitlines()
    tail = all_lines[-lines:]
    error_lines = [
        ln for ln in all_lines[-3000:] if ERROR_LINE_RE.search(ln)
    ][-100:]

    return {
        "file": path.name,
        "total_lines": len(all_lines),
        "lines": tail,
        "error_lines": error_lines,
    }


app.mount("/static", StaticFiles(directory=ROOT / "dashboard" / "static"), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8501)
