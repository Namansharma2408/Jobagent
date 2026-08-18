#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from dataclasses import asdict, dataclass
from pathlib import Path

from playwright.sync_api import (
    TimeoutError as PlaywrightTimeoutError,
    sync_playwright,
)

from core.forms.engine import FormEngine


# ============================================================
# Result model
# ============================================================


@dataclass
class FormRunResult:
    form: str
    status: str
    passes: int = 0
    filled: int = 0
    fields: int = 0
    unresolved: list[str] | None = None
    actions: list[str] | None = None
    error: str = ""
    elapsed: float = 0.0
    screenshot: str = ""

    def __post_init__(self) -> None:
        if self.unresolved is None:
            self.unresolved = []

        if self.actions is None:
            self.actions = []


# ============================================================
# Logging
# ============================================================


class FormLogger:
    def __init__(
        self,
        root: Path,
    ) -> None:
        self.root = root
        self.log_dir = (
            root / "logs"
        )

        self.log_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.current_file = None

    def start(
        self,
        form_name: str,
    ) -> Path:
        path = (
            self.log_dir
            / f"{form_name}.log"
        )

        self.current_file = path

        path.write_text(
            "",
            encoding="utf-8",
        )

        return path

    def write(
        self,
        message: str,
    ) -> None:
        line = (
            f"[{time.strftime('%H:%M:%S')}] "
            f"{message}"
        )

        print(line, flush=True)

        if self.current_file is not None:
            with self.current_file.open(
                "a",
                encoding="utf-8",
            ) as file:
                file.write(
                    line + "\n"
                )

    def close(self) -> None:
        self.current_file = None


# ============================================================
# Browser helpers
# ============================================================


def visible_button(
    page,
    labels: tuple[str, ...],
):
    for label in labels:

        try:
            locator = page.get_by_role(
                "button",
                name=label,
                exact=True,
            )

            for index in range(
                locator.count()
            ):
                button = locator.nth(
                    index
                )

                if button.is_visible():
                    return button

        except Exception:
            continue

    # Fallback for plain buttons where role/name matching
    # does not behave as expected.
    try:

        buttons = page.locator(
            "button"
        )

        for index in range(
            buttons.count()
        ):

            button = buttons.nth(
                index
            )

            if not button.is_visible():
                continue

            try:
                text = (
                    button.inner_text()
                    .strip()
                    .lower()
                )
            except Exception:
                continue

            for label in labels:

                if text == label.lower():
                    return button

    except Exception:
        pass

    return None


def page_submitted(
    page,
) -> bool:
    try:

        if page.locator(
            "body[data-submitted='true']"
        ).count():
            return True

    except Exception:
        pass

    try:

        text = (
            page.locator(
                "#status"
            )
            .inner_text()
            .strip()
            .lower()
        )

        if (
            "submitted successfully"
            in text
        ):
            return True

    except Exception:
        pass

    return False


# ============================================================
# Single fixture runner
# ============================================================


def run_single_form(
    *,
    page,
    form_path: Path,
    logger: FormLogger,
    profile: dict,
    knowledge_path: str,
    ollama_model: str,
    max_passes: int,
    max_pages: int,
    screenshots_dir: Path,
) -> FormRunResult:

    started = time.monotonic()

    form_name = form_path.stem

    logger.write(
        "=" * 70
    )

    logger.write(
        f"FORM: {form_name}"
    )

    logger.write(
        f"FILE: {form_path}"
    )

    logger.write(
        "Opening fixture..."
    )

    actions: list[str] = []

    try:

        page.goto(
            form_path.resolve().as_uri(),
            wait_until="domcontentloaded",
            timeout=15_000,
        )

        page.wait_for_timeout(
            300
        )

        logger.write(
            f"Loaded URL: {page.url}"
        )

    except Exception as exc:

        elapsed = (
            time.monotonic()
            - started
        )

        logger.write(
            f"LOAD FAILED: "
            f"{type(exc).__name__}: {exc}"
        )

        return FormRunResult(
            form=form_name,
            status="failed",
            error=(
                f"Load failed: "
                f"{type(exc).__name__}: {exc}"
            ),
            elapsed=elapsed,
        )

    # --------------------------------------------------------
    # Create a fresh engine for every fixture.
    # This prevents state leakage between forms.
    # --------------------------------------------------------

    try:

        engine = FormEngine(
            profile=profile,
            knowledge_path=knowledge_path,
            ollama_model=ollama_model,
            max_passes=max_passes,
        )

    except Exception as exc:

        elapsed = (
            time.monotonic()
            - started
        )

        logger.write(
            f"ENGINE INIT FAILED: "
            f"{type(exc).__name__}: {exc}"
        )

        return FormRunResult(
            form=form_name,
            status="failed",
            error=(
                f"Engine init failed: "
                f"{type(exc).__name__}: {exc}"
            ),
            elapsed=elapsed,
        )

    total_passes = 0
    total_filled = 0
    total_fields = 0
    last_signature = ""

    # --------------------------------------------------------
    # Multi-page application loop
    # --------------------------------------------------------

    for page_number in range(
        1,
        max_pages + 1,
    ):

        logger.write(
            "-" * 60
        )

        logger.write(
            f"APPLICATION PAGE "
            f"{page_number}/{max_pages}"
        )

        try:

            result = engine.process(
                page
            )

        except Exception as exc:

            elapsed = (
                time.monotonic()
                - started
            )

            logger.write(
                f"FORM ENGINE FAILED: "
                f"{type(exc).__name__}: {exc}"
            )

            logger.write(
                traceback.format_exc()
            )

            screenshot_path = (
                screenshots_dir
                / f"{form_name}_page_{page_number}_error.png"
            )

            try:
                page.screenshot(
                    path=str(
                        screenshot_path
                    ),
                    full_page=True,
                )
            except Exception:
                screenshot_path = None

            return FormRunResult(
                form=form_name,
                status="failed",
                passes=total_passes,
                filled=total_filled,
                fields=total_fields,
                actions=actions,
                error=(
                    f"Form engine failed: "
                    f"{type(exc).__name__}: {exc}"
                ),
                elapsed=elapsed,
                screenshot=(
                    str(screenshot_path)
                    if screenshot_path
                    else ""
                ),
            )

        form_result = result.result

        total_passes += (
            form_result.passes
        )

        total_filled += (
            form_result.filled
        )

        total_fields = max(
            total_fields,
            len(
                form_result.snapshot.fields
            ),
        )

        logger.write(
            f"Engine result: "
            f"fields="
            f"{len(form_result.snapshot.fields)} "
            f"filled="
            f"{form_result.filled} "
            f"passes="
            f"{form_result.passes} "
            f"reason="
            f"{form_result.stopped_reason}"
        )

        logger.write(
            f"Signature: "
            f"{form_result.snapshot.signature}"
        )

        if (
            form_result.snapshot.signature
            == last_signature
        ):
            logger.write(
                "Signature unchanged from previous page iteration."
            )

        last_signature = (
            form_result.snapshot.signature
        )

        # ----------------------------------------------------
        # Log every discovered field.
        # ----------------------------------------------------

        for field in (
            form_result.snapshot.fields
        ):

            option_labels = [
                option.label
                for option in field.options
            ]

            logger.write(
                "FIELD "
                f"question={field.question!r} "
                f"kind={field.kind.value!r} "
                f"required={field.required} "
                f"value={field.value!r} "
                f"checked={field.checked} "
                f"options={option_labels!r}"
            )

        # ----------------------------------------------------
        # Unresolved
        # ----------------------------------------------------

        if form_result.unresolved:

            unresolved = [
                field.question
                for field
                in form_result.unresolved
            ]

            logger.write(
                "UNRESOLVED REQUIRED FIELDS:"
            )

            for question in unresolved:
                logger.write(
                    f"  - {question}"
                )

            screenshot_path = (
                screenshots_dir
                / f"{form_name}_page_{page_number}_unresolved.png"
            )

            try:

                page.screenshot(
                    path=str(
                        screenshot_path
                    ),
                    full_page=True,
                )

            except Exception:
                screenshot_path = None

            elapsed = (
                time.monotonic()
                - started
            )

            return FormRunResult(
                form=form_name,
                status="needs_review",
                passes=total_passes,
                filled=total_filled,
                fields=total_fields,
                unresolved=unresolved,
                actions=actions,
                error=(
                    "Required fields remained unresolved."
                ),
                elapsed=elapsed,
                screenshot=(
                    str(screenshot_path)
                    if screenshot_path
                    else ""
                ),
            )

        logger.write(
            "All detectable required fields "
            "are complete."
        )

        # ----------------------------------------------------
        # Submitted?
        # ----------------------------------------------------

        if page_submitted(
            page
        ):

            logger.write(
                "SUBMITTED detected."
            )

            elapsed = (
                time.monotonic()
                - started
            )

            return FormRunResult(
                form=form_name,
                status="passed",
                passes=total_passes,
                filled=total_filled,
                fields=total_fields,
                actions=actions,
                elapsed=elapsed,
            )

        # ----------------------------------------------------
        # Review
        # ----------------------------------------------------

        review = visible_button(
            page,
            (
                "Review",
            ),
        )

        if review is not None:

            logger.write(
                "Review button detected."
            )

            actions.append(
                "Review"
            )

            try:

                review.click(
                    timeout=5_000
                )

                page.wait_for_timeout(
                    300
                )

                logger.write(
                    "Review clicked."
                )

            except Exception as exc:

                logger.write(
                    f"Review click failed: "
                    f"{type(exc).__name__}: {exc}"
                )

                return FormRunResult(
                    form=form_name,
                    status="failed",
                    passes=total_passes,
                    filled=total_filled,
                    fields=total_fields,
                    actions=actions,
                    error=(
                        f"Review click failed: "
                        f"{type(exc).__name__}: {exc}"
                    ),
                    elapsed=(
                        time.monotonic()
                        - started
                    ),
                )

            # ------------------------------------------------
            # Synthetic forms expose Submit after Review.
            # ------------------------------------------------

            submit = visible_button(
                page,
                (
                    "Submit application",
                    "Submit",
                ),
            )

            if submit is not None:

                logger.write(
                    "Submit button detected."
                )

                actions.append(
                    "Submit"
                )

                try:

                    submit.click(
                        timeout=5_000
                    )

                    page.wait_for_timeout(
                        300
                    )

                except Exception as exc:

                    logger.write(
                        f"Submit click failed: "
                        f"{type(exc).__name__}: {exc}"
                    )

                    return FormRunResult(
                        form=form_name,
                        status="failed",
                        passes=total_passes,
                        filled=total_filled,
                        fields=total_fields,
                        actions=actions,
                        error=(
                            f"Submit click failed: "
                            f"{type(exc).__name__}: {exc}"
                        ),
                        elapsed=(
                            time.monotonic()
                            - started
                        ),
                    )

                if page_submitted(
                    page
                ):

                    logger.write(
                        "SUBMIT SUCCESS."
                    )

                    elapsed = (
                        time.monotonic()
                        - started
                    )

                    return FormRunResult(
                        form=form_name,
                        status="passed",
                        passes=total_passes,
                        filled=total_filled,
                        fields=total_fields,
                        actions=actions,
                        elapsed=elapsed,
                    )

                logger.write(
                    "Submit clicked but "
                    "submission was not verified."
                )

                screenshot_path = (
                    screenshots_dir
                    / f"{form_name}_submit_unverified.png"
                )

                try:
                    page.screenshot(
                        path=str(
                            screenshot_path
                        ),
                        full_page=True,
                    )
                except Exception:
                    screenshot_path = None

                return FormRunResult(
                    form=form_name,
                    status="failed",
                    passes=total_passes,
                    filled=total_filled,
                    fields=total_fields,
                    actions=actions,
                    error=(
                        "Submit clicked but "
                        "submission was not verified."
                    ),
                    elapsed=(
                        time.monotonic()
                        - started
                    ),
                    screenshot=(
                        str(screenshot_path)
                        if screenshot_path
                        else ""
                    ),
                )

            logger.write(
                "Review detected, but Submit was not found."
            )

            return FormRunResult(
                form=form_name,
                status="failed",
                passes=total_passes,
                filled=total_filled,
                fields=total_fields,
                actions=actions,
                error=(
                    "Review detected but Submit "
                    "was not found."
                ),
                elapsed=(
                    time.monotonic()
                    - started
                ),
            )

        # ----------------------------------------------------
        # Next
        # ----------------------------------------------------

        next_button = visible_button(
            page,
            (
                "Next",
            ),
        )

        if next_button is None:

            logger.write(
                "No Next/Review button detected."
            )

            screenshot_path = (
                screenshots_dir
                / f"{form_name}_page_{page_number}_no_navigation.png"
            )

            try:

                page.screenshot(
                    path=str(
                        screenshot_path
                    ),
                    full_page=True,
                )

            except Exception:
                screenshot_path = None

            elapsed = (
                time.monotonic()
                - started
            )

            return FormRunResult(
                form=form_name,
                status="failed",
                passes=total_passes,
                filled=total_filled,
                fields=total_fields,
                actions=actions,
                error=(
                    "Form complete but "
                    "Next/Review not found."
                ),
                elapsed=elapsed,
                screenshot=(
                    str(screenshot_path)
                    if screenshot_path
                    else ""
                ),
            )

        # ----------------------------------------------------
        # Click Next
        # ----------------------------------------------------

        logger.write(
            "Next button detected."
        )

        actions.append(
            "Next"
        )

        try:

            next_button.click(
                timeout=5_000
            )

            page.wait_for_timeout(
                300
            )

        except Exception as exc:

            logger.write(
                f"Next click failed: "
                f"{type(exc).__name__}: {exc}"
            )

            return FormRunResult(
                form=form_name,
                status="failed",
                passes=total_passes,
                filled=total_filled,
                fields=total_fields,
                actions=actions,
                error=(
                    f"Next click failed: "
                    f"{type(exc).__name__}: {exc}"
                ),
                elapsed=(
                    time.monotonic()
                    - started
                ),
            )

        logger.write(
            "Next clicked successfully."
        )

        # ----------------------------------------------------
        # Detect actual change
        # ----------------------------------------------------

        new_signature = ""

        try:

            for _ in range(20):

                page.wait_for_timeout(
                    150
                )

                try:

                    new_result = (
                        engine.scanner.scan(
                            page
                        )
                    )

                    new_signature = (
                        new_result.signature
                    )

                except Exception:
                    continue

                if (
                    new_signature
                    != last_signature
                ):
                    break

        except Exception:
            pass

        if (
            new_signature
            and new_signature
            == last_signature
        ):

            logger.write(
                "WARNING: form signature "
                "did not change after Next."
            )

            screenshot_path = (
                screenshots_dir
                / f"{form_name}_page_{page_number}_next_unchanged.png"
            )

            try:

                page.screenshot(
                    path=str(
                        screenshot_path
                    ),
                    full_page=True,
                )

            except Exception:
                screenshot_path = None

            elapsed = (
                time.monotonic()
                - started
            )

            return FormRunResult(
                form=form_name,
                status="failed",
                passes=total_passes,
                filled=total_filled,
                fields=total_fields,
                actions=actions,
                error=(
                    "Next clicked but form "
                    "signature did not change."
                ),
                elapsed=elapsed,
                screenshot=(
                    str(screenshot_path)
                    if screenshot_path
                    else ""
                ),
            )

        logger.write(
            "Form transition detected."
        )

    # --------------------------------------------------------
    # Page limit
    # --------------------------------------------------------

    elapsed = (
        time.monotonic()
        - started
    )

    logger.write(
        "Maximum synthetic form pages reached."
    )

    screenshot_path = (
        screenshots_dir
        / f"{form_name}_max_pages.png"
    )

    try:

        page.screenshot(
            path=str(
                screenshot_path
            ),
            full_page=True,
        )

    except Exception:
        screenshot_path = None

    return FormRunResult(
        form=form_name,
        status="failed",
        passes=total_passes,
        filled=total_filled,
        fields=total_fields,
        actions=actions,
        error=(
            f"Maximum pages reached "
            f"({max_pages})."
        ),
        elapsed=elapsed,
        screenshot=(
            str(screenshot_path)
            if screenshot_path
            else ""
        ),
    )


# ============================================================
# Main runner
# ============================================================


def main() -> int:

    parser = argparse.ArgumentParser(
        description=(
            "Run the real FormEngine against "
            "all synthetic HTML forms."
        )
    )

    parser.add_argument(
        "--forms",
        type=Path,
        default=Path(
            "tests/forms/generated"
        ),
        help="Synthetic form directory.",
    )

    parser.add_argument(
        "--profile",
        type=Path,
        default=Path(
            "config/profile.json"
        ),
    )

    parser.add_argument(
        "--knowledge",
        type=Path,
        default=Path(
            "config/knowledge.json"
        ),
    )

    parser.add_argument(
        "--ollama-model",
        default="gpt-oss:20b",
    )

    parser.add_argument(
        "--max-passes",
        type=int,
        default=5,
    )

    parser.add_argument(
        "--max-pages",
        type=int,
        default=10,
    )

    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run Chromium headless.",
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Run only first N forms. 0 = all.",
    )

    parser.add_argument(
        "--pattern",
        default="*.html",
        help="Fixture glob.",
    )

    parser.add_argument(
        "--stop-on-failure",
        action="store_true",
    )

    args = parser.parse_args()

    root = Path(".").resolve()

    forms_dir = (
        args.forms
        .resolve()
    )

    screenshots_dir = (
        root
        / "tests"
        / "form_results"
        / "screenshots"
    )

    screenshots_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    logs_root = (
        root
        / "tests"
        / "form_results"
    )

    logger = FormLogger(
        logs_root
    )

    # --------------------------------------------------------
    # Load profile
    # --------------------------------------------------------

    try:

        profile = json.loads(
            args.profile.read_text(
                encoding="utf-8"
            )
        )

        if not isinstance(
            profile,
            dict,
        ):

            raise ValueError(
                "Profile must be a JSON object."
            )

    except Exception as exc:

        print(
            "[runner] Could not load profile: "
            f"{type(exc).__name__}: {exc}",
            file=sys.stderr,
        )

        return 2

    # --------------------------------------------------------
    # Discover forms
    # --------------------------------------------------------

    forms = sorted(
        forms_dir.glob(
            args.pattern
        )
    )

    if args.limit > 0:
        forms = forms[
            :args.limit
        ]

    if not forms:

        print(
            f"[runner] No forms found in "
            f"{forms_dir}",
            file=sys.stderr,
        )

        return 2

    print(
        "=" * 80
    )

    print(
        "[runner] FORM FIXTURE TEST RUNNER"
    )

    print(
        f"[runner] forms directory: "
        f"{forms_dir}"
    )

    print(
        f"[runner] forms discovered: "
        f"{len(forms)}"
    )

    print(
        f"[runner] profile: "
        f"{args.profile}"
    )

    print(
        f"[runner] knowledge: "
        f"{args.knowledge}"
    )

    print(
        f"[runner] headless: "
        f"{args.headless}"
    )

    print(
        "=" * 80
    )

    results: list[
        FormRunResult
    ] = []

    # --------------------------------------------------------
    # Browser
    # --------------------------------------------------------

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=args.headless,
        )

        try:

            context = browser.new_context(
                viewport={
                    "width": 1440,
                    "height": 1000,
                }
            )

            # One fresh page per fixture.
            # This guarantees no DOM/state leakage.
            for index, form_path in enumerate(
                forms,
                start=1,
            ):

                print()
                print(
                    "=" * 80
                )

                print(
                    f"[runner] "
                    f"FORM {index}/{len(forms)}: "
                    f"{form_path.name}"
                )

                print(
                    "=" * 80
                )

                page = context.new_page()

                logger.start(
                    form_path.stem
                )

                try:

                    result = run_single_form(
                        page=page,
                        form_path=form_path,
                        logger=logger,
                        profile=profile,
                        knowledge_path=str(
                            args.knowledge
                        ),
                        ollama_model=(
                            args.ollama_model
                        ),
                        max_passes=(
                            args.max_passes
                        ),
                        max_pages=(
                            args.max_pages
                        ),
                        screenshots_dir=(
                            screenshots_dir
                        ),
                    )

                except Exception as exc:

                    logger.write(
                        "UNEXPECTED RUNNER ERROR: "
                        f"{type(exc).__name__}: {exc}"
                    )

                    logger.write(
                        traceback.format_exc()
                    )

                    result = FormRunResult(
                        form=form_path.stem,
                        status="failed",
                        error=(
                            f"{type(exc).__name__}: "
                            f"{exc}"
                        ),
                    )

                finally:

                    logger.close()

                    try:
                        page.close()
                    except Exception:
                        pass

                results.append(
                    result
                )

                status_symbol = {
                    "passed": "PASS",
                    "failed": "FAIL",
                    "needs_review": "REVIEW",
                }.get(
                    result.status,
                    result.status.upper(),
                )

                print(
                    f"[runner] RESULT: "
                    f"{status_symbol} "
                    f"{form_path.name}"
                )

                print(
                    f"[runner] elapsed="
                    f"{result.elapsed:.2f}s "
                    f"filled="
                    f"{result.filled} "
                    f"fields="
                    f"{result.fields} "
                    f"passes="
                    f"{result.passes}"
                )

                if result.unresolved:
                    print(
                        "[runner] unresolved="
                        f"{result.unresolved}"
                    )

                if result.error:
                    print(
                        "[runner] error="
                        f"{result.error}"
                    )

                if result.screenshot:
                    print(
                        "[runner] screenshot="
                        f"{result.screenshot}"
                    )

                if (
                    args.stop_on_failure
                    and result.status != "passed"
                ):

                    print(
                        "[runner] "
                        "Stopping on first failure."
                    )

                    break

        finally:

            try:
                context.close()
            except Exception:
                pass

            try:
                browser.close()
            except Exception:
                pass

    # --------------------------------------------------------
    # Save summary
    # --------------------------------------------------------

    passed = [
        result
        for result in results
        if result.status == "passed"
    ]

    failed = [
        result
        for result in results
        if result.status == "failed"
    ]

    needs_review = [
        result
        for result in results
        if result.status
        == "needs_review"
    ]

    total_time = sum(
        result.elapsed
        for result in results
    )

    summary = {
        "total": len(results),
        "passed": len(passed),
        "failed": len(failed),
        "needs_review": len(
            needs_review
        ),
        "total_elapsed": total_time,
        "results": [
            asdict(result)
            for result in results
        ],
    }

    summary_path = (
        root
        / "tests"
        / "form_results"
        / "summary.json"
    )

    summary_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    summary_path.write_text(
        json.dumps(
            summary,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # --------------------------------------------------------
    # Final console summary
    # --------------------------------------------------------

    print()
    print(
        "=" * 80
    )

    print(
        "[runner] FINAL SUMMARY"
    )

    print(
        f"[runner] Total: "
        f"{len(results)}"
    )

    print(
        f"[runner] Passed: "
        f"{len(passed)}"
    )

    print(
        f"[runner] Failed: "
        f"{len(failed)}"
    )

    print(
        f"[runner] Needs review: "
        f"{len(needs_review)}"
    )

    print(
        f"[runner] Total time: "
        f"{total_time:.2f}s"
    )

    print(
        f"[runner] Logs: "
        f"{logs_root}"
    )

    print(
        f"[runner] Screenshots: "
        f"{screenshots_dir}"
    )

    print(
        f"[runner] Summary: "
        f"{summary_path}"
    )

    if failed:

        print()
        print(
            "[runner] FAILED FORMS:"
        )

        for result in failed:

            print(
                f"  - {result.form}: "
                f"{result.error}"
            )

    if needs_review:

        print()
        print(
            "[runner] FORMS REQUIRING REVIEW:"
        )

        for result in needs_review:

            print(
                f"  - {result.form}: "
                f"{result.unresolved}"
            )

    print(
        "=" * 80
    )

    return (
        0
        if not failed
        and not needs_review
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )