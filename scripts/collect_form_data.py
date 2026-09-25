#!/usr/bin/env python3
"""
Collect LinkedIn Easy Apply form data without submitting applications.

The script uses the existing application/search/form stack and only adds
instrumentation around it. It does NOT modify core application code.

Output:
  data/form_collection.json
      Structured job + question + resolution data.

  data/form_collection_logs/
      Raw stdout/stderr for every inspected job.

Important:
  auto_submit is ALWAYS False.
  external applications are ALWAYS False.

Run:
  python scripts/collect_form_data.py
  python scripts/collect_form_data.py --limit 100
"""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Makes `python scripts/collect_form_data.py` work.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from apps.applications.application import DeterministicApplicationAgent
from apps.authagent.auth import LinkedInAuth
from apps.applications.sqlite_logger import AppliedJobsLogger
from apps.jobboards.search import stream_jobs


CONFIG_DIR = PROJECT_ROOT / "config"
DEFAULT_OUTPUT = PROJECT_ROOT / "data" / "form_collection.json"
DEFAULT_LOG_DIR = PROJECT_ROOT / "data" / "form_collection_logs"


class Tee:
    """Send output to both terminal and a file."""

    def __init__(self, *streams: Any) -> None:
        self.streams = streams

    def write(self, data: str) -> int:
        for stream in self.streams:
            try:
                stream.write(data)
                stream.flush()
            except Exception:
                pass
        return len(data)

    def flush(self) -> None:
        for stream in self.streams:
            try:
                stream.flush()
            except Exception:
                pass

    def isatty(self) -> bool:
        try:
            return any(stream.isatty() for stream in self.streams)
        except Exception:
            return False


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Missing config file: {path}")

    data = json.loads(path.read_text(encoding="utf-8"))

    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object")

    return data


def safe(value: Any) -> Any:
    """Convert project objects/enums/dataclasses into JSON-safe values."""

    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, Path):
        return str(value)

    if isinstance(value, dict):
        return {str(k): safe(v) for k, v in value.items()}

    if isinstance(value, (list, tuple, set)):
        return [safe(v) for v in value]

    enum_value = getattr(value, "value", None)
    if enum_value is not None and enum_value is not value:
        return safe(enum_value)

    try:
        fields = getattr(value, "__dataclass_fields__", None)
        if fields:
            return {
                name: safe(getattr(value, name))
                for name in fields
            }
    except Exception:
        pass

    try:
        return str(value)
    except Exception:
        return repr(value)


def field_info(field: Any) -> dict[str, Any]:
    """
    Capture the FormField without assuming one exact FormField schema.
    This keeps the collector compatible with the project's evolving models.
    """

    names = (
        "question",
        "label",
        "kind",
        "required",
        "canonical",
        "name",
        "id",
        "field_id",
        "selector",
        "locator",
        "options",
        "choices",
        "placeholder",
        "field_type",
        "input_type",
        "value",
    )

    result: dict[str, Any] = {}

    for name in names:
        try:
            value = getattr(field, name)
        except Exception:
            continue

        if callable(value) or value is None:
            continue

        result[name] = safe(value)

    try:
        fields = getattr(field, "__dataclass_fields__", None)
        if fields:
            for name in fields:
                if name in result:
                    continue
                try:
                    result[name] = safe(getattr(field, name))
                except Exception:
                    pass
    except Exception:
        pass

    return result


def resolution_info(resolution: Any) -> dict[str, Any]:
    if resolution is None:
        return {
            "answer": None,
            "source": None,
            "confidence": 0.0,
            "reason": "resolution returned None",
        }

    return {
        "answer": safe(getattr(resolution, "answer", None)),
        "source": safe(getattr(resolution, "source", None)),
        "confidence": safe(
            getattr(resolution, "confidence", 0.0)
        ),
        "reason": safe(
            getattr(resolution, "reason", "")
        ),
    }


def atomic_write(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    tmp.replace(path)


def load_collection(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {
            "version": "1.0",
            "created_at": now(),
            "updated_at": now(),
            "target_forms": 100,
            "forms": [],
        }

    try:
        data = json.loads(path.read_text(encoding="utf-8"))

        if not isinstance(data, dict):
            raise ValueError("collection root must be an object")

        if not isinstance(data.get("forms"), list):
            data["forms"] = []

        return data

    except Exception as exc:
        print(
            "[collector] Existing collection could not be read: "
            f"{type(exc).__name__}: {exc}"
        )

        return {
            "version": "1.0",
            "created_at": now(),
            "updated_at": now(),
            "target_forms": 100,
            "forms": [],
        }


def make_record(job: Any, index: int) -> dict[str, Any]:
    return {
        "collection_index": index,
        "started_at": now(),
        "finished_at": None,
        "elapsed_seconds": None,

        "job": {
            "job_id": safe(getattr(job, "job_id", None)),
            "title": safe(getattr(job, "title", "")),
            "company": safe(getattr(job, "company", "")),
            "url": safe(getattr(job, "url", "")),
            "location": safe(getattr(job, "location", None)),
            "job_type": safe(getattr(job, "job_type", None)),
        },

        "status": None,
        "note": None,
        "application_url": None,

        # Every resolution attempt made by DynamicFormRunner.
        "questions": [],

        # Final FormEngine result/snapshot when available.
        "engine_result": None,

        "instrumentation": {
            "runner_available": False,
            "resolve_available": False,
        },

        "error": None,
        "log_file": None,
    }


def instrument_agent(
    agent: Any,
    record: dict[str, Any],
) -> None:
    """
    Instrument the existing FormEngine.

    We do not alter core/forms/*.py.

    DynamicFormRunner._resolve() is the ideal observation point because
    it returns the final resolution after the normal resolver/fallback path.
    """

    engine = getattr(agent, "form_engine", None)
    runner = getattr(engine, "runner", None)

    if runner is None:
        return

    record["instrumentation"]["runner_available"] = True

    # ------------------------------------------------------------
    # Capture every resolution attempt.
    # ------------------------------------------------------------

    original_resolve = getattr(runner, "_resolve", None)

    if callable(original_resolve):
        record["instrumentation"]["resolve_available"] = True

        def wrapped_resolve(field: Any) -> Any:
            started = time.monotonic()

            try:
                resolution = original_resolve(field)

                record["questions"].append(
                    {
                        "timestamp": now(),
                        "elapsed_ms": round(
                            (time.monotonic() - started) * 1000,
                            2,
                        ),
                        "field": field_info(field),
                        "resolution": resolution_info(resolution),
                        "status": "resolved",
                    }
                )

                return resolution

            except Exception as exc:
                record["questions"].append(
                    {
                        "timestamp": now(),
                        "elapsed_ms": round(
                            (time.monotonic() - started) * 1000,
                            2,
                        ),
                        "field": field_info(field),
                        "resolution": {
                            "answer": None,
                            "source": None,
                            "confidence": 0.0,
                            "reason": (
                                f"{type(exc).__name__}: {exc}"
                            ),
                        },
                        "status": "error",
                        "error": traceback.format_exc(),
                    }
                )
                raise

        runner._resolve = wrapped_resolve

    # ------------------------------------------------------------
    # Capture final FormEngine result.
    # ------------------------------------------------------------

    original_process = getattr(engine, "process", None)

    if not callable(original_process):
        return

    def wrapped_process(page: Any) -> Any:
        started = time.monotonic()

        result = original_process(page)

        record["instrumentation"]["engine_elapsed_ms"] = round(
            (time.monotonic() - started) * 1000,
            2,
        )

        try:
            form_result = getattr(
                result,
                "result",
                None,
            )

            unresolved = getattr(
                form_result,
                "unresolved",
                [],
            ) or []

            record["engine_result"] = {
                "type": type(result).__name__,
                "filled": safe(
                    getattr(form_result, "filled", None)
                ),
                "passes": safe(
                    getattr(form_result, "passes", None)
                ),
                "stopped_reason": safe(
                    getattr(
                        form_result,
                        "stopped_reason",
                        None,
                    )
                ),
                "unresolved": [
                    field_info(field)
                    for field in unresolved
                ],
            }

            snapshot = getattr(
                form_result,
                "snapshot",
                None,
            )

            if snapshot is not None:
                fields = getattr(
                    snapshot,
                    "fields",
                    [],
                ) or []

                record["engine_result"]["snapshot"] = {
                    "field_count": len(fields),
                    "fields": [
                        field_info(field)
                        for field in fields
                    ],
                }

        except Exception as exc:
            record["engine_result_error"] = (
                f"{type(exc).__name__}: {exc}"
            )

        return result

    engine.process = wrapped_process


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Collect Easy Apply questions and resolutions "
            "without submitting applications."
        )
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=100,
        help="Number of unique forms to collect.",
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Structured JSON output path.",
    )

    parser.add_argument(
        "--log-dir",
        type=Path,
        default=DEFAULT_LOG_DIR,
        help="Per-job raw log directory.",
    )

    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run browser headless.",
    )

    parser.add_argument(
        "--max-pages-per-keyword",
        type=int,
        default=None,
        help="Override search_config.json value.",
    )

    parser.add_argument(
        "--max-agent-steps",
        type=int,
        default=None,
        help="Override max_agent_steps_per_job.",
    )

    parser.add_argument(
        "--include-previously-processed",
        action="store_true",
        help=(
            "Do not skip jobs already recorded by "
            "AppliedJobsLogger."
        ),
    )

    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if args.limit <= 0:
        raise ValueError("--limit must be greater than zero")

    profile = load_json(
        CONFIG_DIR / "profile.json"
    )

    search_config = load_json(
        CONFIG_DIR / "search_config.json"
    )

    collection = load_collection(
        args.output
    )

    forms: list[dict[str, Any]] = collection["forms"]

    collected_ids = {
        str(form.get("job", {}).get("job_id"))
        for form in forms
        if form.get("job", {}).get("job_id")
    }

    processed_logger = AppliedJobsLogger()

    collection["target_forms"] = args.limit

    print("=" * 72)
    print("EASY APPLY FORM COLLECTION")
    print("=" * 72)
    print(f"Target:              {args.limit}")
    print(f"Already collected:   {len(forms)}")
    print(f"Remaining:            {max(0, args.limit - len(forms))}")
    print("Auto submit:         FALSE")
    print("External apps:       FALSE")
    print(f"Output:              {args.output}")
    print(f"Raw logs:            {args.log_dir}")
    print("=" * 72)

    if len(forms) >= args.limit:
        print("[collector] Target already reached.")
        return 0

    keywords = search_config.get(
        "keywords",
        [],
    )

    if not keywords:
        raise ValueError(
            "search_config.json has no keywords"
        )

    max_pages = (
        args.max_pages_per_keyword
        if args.max_pages_per_keyword is not None
        else search_config.get(
            "max_pages_per_keyword",
            3,
        )
    )

    max_steps = (
        args.max_agent_steps
        if args.max_agent_steps is not None
        else search_config.get(
            "max_agent_steps_per_job",
            10,
        )
    )

    auth = LinkedInAuth(
        headless=args.headless
    )

    processed_this_run = 0
    skipped = 0
    errors = 0

    try:
        auth.start()
        page = auth.login()

        for job in stream_jobs(
            page=page,
            keywords=keywords,
            location=search_config.get(
                "location",
                "",
            ),
            job_types=search_config.get(
                "job_types",
                [],
            ),
            min_salary=search_config.get(
                "min_salary",
                0,
            ),
            easy_apply_only=False,
            max_pages_per_keyword=max_pages,
        ):

            if len(forms) >= args.limit:
                break

            job_id = str(
                getattr(job, "job_id", "")
            ).strip()

            if not job_id:
                skipped += 1
                continue

            if job_id in collected_ids:
                skipped += 1
                continue

            if (
                not args.include_previously_processed
                and processed_logger.already_processed(job_id)
            ):
                print(
                    f"[collector] Already processed: {job_id}"
                )
                skipped += 1
                continue

            index = len(forms) + 1

            record = make_record(
                job,
                index,
            )

            args.log_dir.mkdir(
                parents=True,
                exist_ok=True,
            )

            safe_id = "".join(
                c
                for c in job_id
                if c.isalnum() or c in "-_"
            )

            log_path = (
                args.log_dir
                / f"{index:03d}_{safe_id}.log"
            )

            record["log_file"] = str(
                log_path
            )

            print()
            print("-" * 72)
            print(
                f"[collector] FORM "
                f"{index}/{args.limit}"
            )
            print(
                f"[collector] "
                f"{getattr(job, 'title', '')} | "
                f"{getattr(job, 'company', '')}"
            )
            print("-" * 72)

            started = time.monotonic()

            try:
                with log_path.open(
                    "w",
                    encoding="utf-8",
                ) as log:

                    stdout_tee = Tee(
                        sys.stdout,
                        log,
                    )
                    stderr_tee = Tee(
                        sys.stderr,
                        log,
                    )

                    with contextlib.redirect_stdout(
                        stdout_tee
                    ), contextlib.redirect_stderr(
                        stderr_tee
                    ):

                        print(
                            f"[collector] Started {record['started_at']}"
                        )

                        # NEVER change this to True during collection.
                        agent = DeterministicApplicationAgent(
                            page=page,
                            profile=profile,
                            auto_submit=False,
                            external_applications=False,
                            max_steps=max_steps,
                            knowledge_path=(
                                CONFIG_DIR
                                / "knowledge.json"
                            ),
                        )

                        instrument_agent(
                            agent,
                            record,
                        )

                        result = agent.run(job)

                        record["status"] = safe(
                            getattr(
                                result,
                                "status",
                                None,
                            )
                        )

                        record["note"] = safe(
                            getattr(
                                result,
                                "note",
                                None,
                            )
                        )

                        record["application_url"] = safe(
                            getattr(
                                result,
                                "application_url",
                                None,
                            )
                        )

                        print(
                            "[collector] Result: "
                            f"{record['status']} | "
                            f"{record['note']}"
                        )

            except KeyboardInterrupt:
                record["error"] = {
                    "type": "KeyboardInterrupt",
                    "message": "Interrupted by user.",
                }
                raise

            except Exception as exc:
                errors += 1

                record["error"] = {
                    "type": type(exc).__name__,
                    "message": str(exc),
                    "traceback": traceback.format_exc(),
                }

                print(
                    "[collector] Error: "
                    f"{type(exc).__name__}: {exc}"
                )

            finally:
                record["finished_at"] = now()
                record["elapsed_seconds"] = round(
                    time.monotonic() - started,
                    3,
                )

                # Save after EVERY job so Ctrl+C/crashes don't lose
                # previously collected forms.
                forms.append(record)
                collected_ids.add(job_id)

                collection["updated_at"] = now()

                atomic_write(
                    args.output,
                    collection,
                )

                processed_this_run += 1

                print(
                    f"[collector] Saved "
                    f"{len(forms)}/{args.limit}"
                )

            # Keep the collection run reasonably paced.
            time.sleep(2.0)

    except KeyboardInterrupt:
        print()
        print(
            "[collector] Interrupted. "
            "Completed records were already saved."
        )

    finally:
        try:
            auth.stop()
        except Exception as exc:
            print(
                "[collector] Browser shutdown warning: "
                f"{type(exc).__name__}: {exc}"
            )

    # ------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------

    status_counts: dict[str, int] = {}
    total_questions = 0
    resolved = 0
    unresolved = 0

    source_counts: dict[str, int] = {}

    for form in forms:
        status = str(
            form.get("status") or "unknown"
        )

        status_counts[status] = (
            status_counts.get(status, 0) + 1
        )

        for item in form.get("questions", []):
            total_questions += 1

            resolution = item.get(
                "resolution",
                {},
            )

            answer = resolution.get(
                "answer"
            )

            if answer is None or not str(answer).strip():
                unresolved += 1
            else:
                resolved += 1

            source = str(
                resolution.get(
                    "source",
                    "unknown",
                )
            )

            source_counts[source] = (
                source_counts.get(source, 0) + 1
            )

    collection["summary"] = {
        "forms_collected": len(forms),
        "target_forms": args.limit,
        "remaining": max(
            0,
            args.limit - len(forms),
        ),
        "processed_this_run": processed_this_run,
        "skipped": skipped,
        "errors": errors,
        "status_counts": status_counts,
        "resolution": {
            "total_attempts": total_questions,
            "resolved": resolved,
            "unresolved": unresolved,
            "source_counts": source_counts,
        },
        "updated_at": now(),
    }

    collection["updated_at"] = now()

    atomic_write(
        args.output,
        collection,
    )

    print()
    print("=" * 72)
    print("COLLECTION SUMMARY")
    print("=" * 72)
    print(
        f"Forms:                 {len(forms)}/{args.limit}"
    )
    print(
        f"Resolution attempts:   {total_questions}"
    )
    print(
        f"Resolved:              {resolved}"
    )
    print(
        f"Unresolved:            {unresolved}"
    )
    print(
        f"Job errors:            {errors}"
    )
    print(
        f"JSON:                  {args.output}"
    )
    print(
        f"Raw logs:              {args.log_dir}"
    )
    print("=" * 72)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
