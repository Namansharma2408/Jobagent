"""Upload evidence classification (Phase: live Lever upload validation).

Distinguishes Playwright-level file selection from application-level
upload confirmation. A file-input operation returning without an
exception is NOT success — it is only FILE_SELECTED until the UI
provides observable confirmation.
"""

from __future__ import annotations

import os
from pathlib import Path

FILE_SELECTED = "FILE_SELECTED"
UPLOAD_PENDING = "UPLOAD_PENDING"
UPLOAD_CONFIRMED = "UPLOAD_CONFIRMED"
UPLOAD_REJECTED = "UPLOAD_REJECTED"
UPLOAD_UNVERIFIED = "UPLOAD_UNVERIFIED"
UPLOAD_CONTROL_UNSUPPORTED = "UPLOAD_CONTROL_UNSUPPORTED"

# Conservative default when the control advertises no accept list.
DEFAULT_ALLOWED_EXTENSIONS = frozenset({"pdf", "doc", "docx", "txt", "rtf"})
# Lever/typical ATS ceiling; overridable per call.
DEFAULT_MAX_BYTES = 10 * 1024 * 1024


def parse_accept(accept: str | None) -> set[str]:
    """Parse an <input accept='...'> value into lowercase extensions."""
    if not accept:
        return set()
    exts: set[str] = set()
    for part in str(accept).split(","):
        part = part.strip().lower()
        if not part:
            continue
        if part.startswith("."):
            exts.add(part[1:])
        elif "/" in part:
            # MIME types: map the common document types.
            mime_map = {
                "application/pdf": "pdf",
                "application/msword": "doc",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
                "text/plain": "txt",
                "application/rtf": "rtf",
                "text/rtf": "rtf",
            }
            mapped = mime_map.get(part.split(";")[0].strip())
            if mapped:
                exts.add(mapped)
        elif part.replace(" ", "").isalnum():
            exts.add(part)
    return exts


def extension_allowed(path: Path, accept: str | None) -> bool:
    ext = path.suffix.lower().lstrip(".")
    if not ext:
        return False
    allowed = parse_accept(accept)
    if not allowed:
        return ext in DEFAULT_ALLOWED_EXTENSIONS
    return ext in allowed


def is_readable(path: Path) -> bool:
    try:
        return path.is_file() and os.access(str(path), os.R_OK)
    except Exception:
        return False


def check_document(
    answer: str,
    accept: str | None = None,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> tuple[bool, str]:
    """Pre-attach checks: exists, readable, extension, size."""
    path = Path(str(answer or "")).expanduser()
    if not path.is_file():
        return False, "file does not exist"
    if not is_readable(path):
        return False, "file unreadable"
    if not extension_allowed(path, accept):
        ext = path.suffix.lower() or "(none)"
        return False, f"file extension not accepted: {ext} accept={accept or 'default'}"
    try:
        size = path.stat().st_size
    except OSError as exc:
        return False, f"file size unreadable: {type(exc).__name__}"
    if size > max_bytes:
        return False, f"file exceeds size limit: {size} > {max_bytes}"
    if size == 0:
        return False, "file is empty"
    return True, "document checks passed"


def collect_upload_evidence(locator) -> dict:
    """Best-effort observable upload evidence (sanitized: names only)."""
    evidence: dict = {
        "files": [],
        "accept": None,
        "filename_displayed": "",
        "success_visible": False,
        "failure_text": "",
        "working_visible": False,
    }
    try:
        evidence["accept"] = locator.get_attribute("accept")
    except Exception:
        pass
    try:
        files = locator.evaluate(
            "el => Array.from(el.files || []).map(f => ({name: f.name, size: f.size, type: f.type}))"
        )
        if isinstance(files, list):
            evidence["files"] = [
                {"name": str(f.get("name", ""))[:120]}
                for f in files if isinstance(f, dict)
            ]
    except Exception:
        pass
    # Lever-style confirmation DOM near the input (class hooks observed
    # live: .resume-upload-filename / -success / -failure / -working).
    try:
        root = locator.locator("xpath=ancestor::form[1]")
        try:
            if root.count() == 0:
                raise Exception("no form ancestor")
        except Exception:
            root = None
        candidates = []
        if root is not None:
            candidates.append(root)
        # Fall back to page scope when form scoping is unavailable.
        # ``locator.page`` is a property (not callable) on Playwright
        # locators — handle both shapes.
        try:
            page_obj = getattr(locator, "page", None)
            if callable(page_obj):
                try:
                    page_obj = page_obj()
                except Exception:
                    page_obj = None
            if page_obj is not None and hasattr(page_obj, "locator"):
                candidates.append(page_obj)
        except Exception:
            pass
        for scope in candidates:
            try:
                fn = scope.locator(".resume-upload-filename")
                if fn.count() > 0:
                    try:
                        text = (fn.first.inner_text() or "").strip()[:120]
                        if text:
                            evidence["filename_displayed"] = text
                    except Exception:
                        pass
                ok = scope.locator(".resume-upload-success")
                try:
                    evidence["success_visible"] = evidence["success_visible"] or (
                        ok.count() > 0 and ok.first.is_visible()
                    )
                except Exception:
                    pass
                fail = scope.locator(".resume-upload-failure")
                try:
                    if fail.count() > 0 and fail.first.is_visible():
                        try:
                            evidence["failure_text"] = (
                                fail.first.inner_text() or "").strip()[:200]
                        except Exception:
                            evidence["failure_text"] = "upload failure shown"
                except Exception:
                    pass
                work = scope.locator(".resume-upload-working")
                try:
                    evidence["working_visible"] = evidence["working_visible"] or (
                        work.count() > 0 and work.first.is_visible()
                    )
                except Exception:
                    pass
            except Exception:
                continue
    except Exception:
        pass
    return evidence


def classify_upload(evidence: dict, expected_name: str = "") -> str:
    """Map evidence to FILE_SELECTED / PENDING / CONFIRMED / REJECTED / UNVERIFIED."""
    if evidence.get("failure_text"):
        return UPLOAD_REJECTED
    files = evidence.get("files") or []
    displayed = str(evidence.get("filename_displayed") or "")
    success = bool(evidence.get("success_visible"))
    working = bool(evidence.get("working_visible"))
    if not files:
        return UPLOAD_REJECTED if evidence.get("failure_text") else UPLOAD_UNVERIFIED
    if success:
        if expected_name and displayed:
            if expected_name.lower() in displayed.lower() or displayed.lower() in expected_name.lower():
                return UPLOAD_CONFIRMED
            return UPLOAD_CONFIRMED  # success badge is authoritative
        return UPLOAD_CONFIRMED if (displayed or success) else FILE_SELECTED
    if displayed:
        if expected_name and expected_name.lower() in displayed.lower():
            return UPLOAD_CONFIRMED
        return UPLOAD_CONFIRMED
    if working:
        return UPLOAD_PENDING
    # el.files set but no UI confirmation observed.
    return FILE_SELECTED
