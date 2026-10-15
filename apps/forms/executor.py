from __future__ import annotations

import logging
import os
from pathlib import Path

from playwright.sync_api import Locator, Page

from .models import FieldKind, FormField
from apps.applications.timing import TimingContext, create_timing_context

logger = logging.getLogger(__name__)


YES = {
    "yes",
    "true",
    "1",
    "y",
    "agree",
    "i agree",
    "checked",
    "on",
}

NO = {
    "no",
    "false",
    "0",
    "n",
    "disagree",
    "unchecked",
    "off",
}


def _norm(value: object) -> str:
    return " ".join(
        str(value or "")
        .strip()
        .lower()
        .split()
    )


def _should_log_performance() -> bool:
    return os.getenv("PERFORMANCE_DEBUG", "0") not in {"0", "false", "no", "off", ""}


def _pause(scope, page, ms: int) -> None:
    """Bounded settle wait that works for Page and Frame scopes.

    ``Frame`` has no ``wait_for_timeout``; prefer the owning page, then
    the scope itself, then a plain sleep. Never raises.
    """
    for candidate in (page, scope):
        try:
            if candidate is not None and hasattr(candidate, "wait_for_timeout"):
                candidate.wait_for_timeout(ms)
                return
        except Exception:
            continue
    try:
        import time as _time
        _time.sleep(ms / 1000.0)
    except Exception:
        pass


class FormExecutor:
    """
    Apply a resolved answer to the LIVE DOM.

    Contract:

        fill(...) -> (success, reason)

    The executor never claims success merely because Playwright did not
    throw. For important controls it verifies the browser state before
    returning success.
    """

    def _locator(
        self,
        scope,
        field: FormField,
    ) -> Locator | None:
        """Resolve a field locator against a Page *or* Frame scope.

        Frame-anchored fields (Phase 1: iframe-hosted ATS forms) must be
        located inside their frame — main-page locators go stale across
        the frame boundary. Both Page and Frame expose
        ``locator()``/``get_by_label()``.
        """

        if not field.locator:
            return None

        try:
            if field.locator.strategy == "css":
                locator = scope.locator(
                    field.locator.value
                )

            elif field.locator.strategy == "label":
                locator = scope.get_by_label(
                    field.locator.value,
                    exact=False,
                )

            else:
                return None

            for index in range(locator.count()):
                item = locator.nth(index)

                try:
                    if (
                        item.is_visible()
                        and item.is_enabled()
                    ):
                        return item
                except Exception:
                    continue

        except Exception:
            return None

        return None

    def fill(
        self,
        page: Page,
        field: FormField,
        answer: str,
        timing_ctx: TimingContext | None = None,
        pre_resolved_locator: Locator | None = None,
        scope=None,
    ) -> tuple[bool, str]:
        """Fill one field. ``scope`` (Frame) selects the DOM scope used
        for locators; waits still prefer ``page``. Defaults to ``page``."""

        ctx = timing_ctx or create_timing_context()

        with ctx.stage("executor.fill") as stage:
            stage.record_field(field.kind.value)
            stage.record_field(
                field.kind.value,
                required=field.required,
            )

            # ------------------------------------------------------------
            # LOCATOR
            # ------------------------------------------------------------

            work = scope if scope is not None else page
            if pre_resolved_locator is not None:
                locator = pre_resolved_locator
                ctx.count("executor.locator_reused")
            else:
                locator = self._locator(
                    work,
                    field,
                )
                ctx.count("executor.locator_resolved")

            # ------------------------------------------------------------
            # DEBUG LOGGING
            # ------------------------------------------------------------

            if _should_log_performance():

                print(
                    "[executor][debug] "
                    f"question={field.question!r} "
                    f"kind={field.kind.value!r} "
                    f"answer_len={len(str(answer or ''))}"
                )

                print(
                    "[executor][debug] "
                    f"locator_strategy="
                    f"{field.locator.strategy if field.locator else None!r} "
                    f"locator_value="
                    f"{field.locator.value if field.locator else None!r}"
                )

                if locator is not None:
                    try:
                        print(
                            "[executor][debug] "
                            f"tag={locator.evaluate('el => el.tagName')!r} "
                            f"type={locator.get_attribute('type')!r} "
                            f"name={locator.get_attribute('name')!r} "
                            f"id={locator.get_attribute('id')!r} "
                            f"value_present={bool(locator.input_value())} "
                            f"value_len={len(locator.input_value() or '')}"
                        )
                    except Exception as exc:
                        print(
                            "[executor][debug] "
                            "cannot inspect locator: "
                            f"{type(exc).__name__}: {exc}"
                        )

            if locator is None:
                try:
                    from apps.observability.field_trace import format_prefix

                    _p = format_prefix(field_id=getattr(field, "field_id", ""))
                except Exception:
                    _p = ""
                logger.error(
                    f"{_p} EXECUTOR_LOCATOR_MISSING CODE=EXECUTOR_LOCATOR_MISSING "
                    f"question={field.question!r} kind={field.kind.value!r}"
                )
                return (
                    False,
                    "CODE=EXECUTOR_LOCATOR_MISSING live locator unavailable",
                )

            try:

                # --------------------------------------------------------
                # Phase 0 item 6: capture BEFORE value for before/after
                # logging. Never log raw PII — mask at format site.
                # --------------------------------------------------------
                try:
                    from apps.observability.pii import mask_value as _mask_value

                    _hint = str(field.question or "")
                    if field.kind in {FieldKind.RADIO, FieldKind.CHECKBOX}:
                        try:
                            _before_raw = "checked" if locator.is_checked() else "unchecked"
                        except Exception:
                            _before_raw = "unknown"
                    else:
                        try:
                            _before_raw = locator.input_value()
                        except Exception:
                            _before_raw = ""
                    _before_logged = _mask_value(_before_raw, field_hint=_hint)
                except Exception:
                    _before_logged = "unknown"
                    _hint = str(field.question or "")

                try:
                    from apps.observability.field_trace import format_prefix as _fmt_prefix

                    _pfx = _fmt_prefix(field_id=getattr(field, "field_id", ""))
                except Exception:
                    _pfx = ""

                # ========================================================
                # SCROLL
                # ========================================================

                with ctx.stage("executor.scroll") as scroll_stage:
                    locator.scroll_into_view_if_needed(
                        timeout=3000
                    )

                # --------------------------------------------------------
                # CHECK IF ALREADY FILLED — skip if value matches live DOM
                # --------------------------------------------------------

                if self._already_filled(
                    locator,
                    field.kind,
                    answer,
                ):
                    stage.record_field("skip", reason="already_filled")
                    return (
                        True,
                        "already filled, skipped",
                    )

                # ========================================================
                # SELECT
                # ========================================================

                if field.kind == FieldKind.SELECT:

                    question = (
                        str(field.question or "")
                        .strip()
                        .lower()
                    )

                    is_phone_country_code = (
                        "phone country code" in question
                        or "phone calling code" in question
                        or "country calling code" in question
                        or "calling code" in question
                        or "country dialing code" in question
                        or "country dialling code" in question
                        or "isd code" in question
                        or "isd country code" in question
                    )

                    # ----------------------------------------------------
                    # PHONE COUNTRY CODE
                    #
                    # Do NOT use generic fuzzy matching here.
                    #
                    # Example:
                    #   +91 -> India (+91)
                    #   +591 -> Bolivia (+591)
                    #
                    # +91 must never match +591.
                    # ----------------------------------------------------

                    if is_phone_country_code:

                        target = str(
                            answer or ""
                        ).strip()

                        target_digits = "".join(
                            char
                            for char in target
                            if char.isdigit()
                        )

                        if not target_digits:
                            return (
                                False,
                                "invalid phone country code",
                            )

                        options = locator.locator(
                            "option"
                        )

                        chosen_value: str | None = None
                        chosen_label: str | None = None

                        for index in range(
                            options.count()
                        ):

                            option = options.nth(index)

                            try:
                                label = (
                                    option
                                    .inner_text()
                                    .strip()
                                )

                                value = (
                                    option.get_attribute(
                                        "value"
                                    )
                                    or ""
                                ).strip()

                            except Exception:
                                continue

                            label_digits = "".join(
                                char
                                for char in label
                                if char.isdigit()
                            )

                            value_digits = "".join(
                                char
                                for char in value
                                if char.isdigit()
                            )

                            # EXACT numeric match only.
                            if (
                                target_digits == label_digits
                                or target_digits == value_digits
                            ):
                                chosen_value = value
                                chosen_label = label
                                break

                        if chosen_value is None:
                            return (
                                False,
                                (
                                    "phone country code option "
                                    f"not found for {target!r}"
                                ),
                            )

                        # ------------------------------------------------
                        # Select exact DOM value.
                        # ------------------------------------------------

                        try:
                            locator.select_option(
                                value=chosen_value,
                                timeout=4000,
                            )
                        except Exception as first_error:

                            try:
                                locator.select_option(
                                    label=chosen_label,
                                    timeout=4000,
                                )

                            except Exception as second_error:

                                return (
                                    False,
                                    (
                                        "phone country code "
                                        "selection failed: "
                                        f"value={type(first_error).__name__}; "
                                        f"label={type(second_error).__name__}"
                                    ),
                                )

                        # ------------------------------------------------
                        # Verify selected option from LIVE DOM.
                        # ------------------------------------------------

                        try:
                            selected = locator.locator(
                                "option:checked"
                            )

                            if selected.count() == 0:
                                return (
                                    False,
                                    "phone country code verification failed",
                                )

                            selected = selected.first

                            selected_label = (
                                selected
                                .inner_text()
                                .strip()
                            )

                            selected_value = (
                                selected.get_attribute(
                                    "value"
                                )
                                or ""
                            ).strip()

                            selected_label_digits = "".join(
                                char
                                for char in selected_label
                                if char.isdigit()
                            )

                            selected_value_digits = "".join(
                                char
                                for char in selected_value
                                if char.isdigit()
                            )

                            if not (
                                target_digits
                                == selected_label_digits
                                or target_digits
                                == selected_value_digits
                            ):
                                return (
                                    False,
                                    (
                                        "phone country code "
                                        "verification failed: "
                                        f"expected={target!r} "
                                        f"selected={selected_label!r}"
                                    ),
                                )

                        except Exception as exc:
                            return (
                                False,
                                (
                                    "phone country code "
                                    "verification error: "
                                    f"{type(exc).__name__}: {exc}"
                                ),
                            )

                        if _should_log_performance():
                            print(
                                "[executor][select] "
                                f"phone_country_code "
                                f"answer={target!r} "
                                f"selected={chosen_label!r}"
                            )

                        ctx.count(
                            "executor.phone_country_code_selected"
                        )

                        return (
                            True,
                            f"selected: {chosen_label}",
                        )

                    # ----------------------------------------------------
                    # NORMAL SELECT
                    # ----------------------------------------------------

                    return self._select(
                        locator,
                        field,
                        answer,
                        timing_ctx=ctx,
                    )

                # ========================================================
                # RADIO
                # ========================================================

                if field.kind == FieldKind.RADIO:

                    ok, reason = self._radio(
                        work,
                        field,
                        answer,
                        timing_ctx=ctx,
                    )
                    try:
                        _after = self._read_live_value(locator, field.kind)
                        from apps.observability.pii import mask_value as _mv2

                        logger.log(
                            logging.INFO if ok else logging.ERROR,
                            f"{_pfx} EXECUTOR_RADIO "
                            f"CODE={'EXECUTOR_ALREADY_FILLED' if ok else 'EXECUTOR_RADIO_FAILED'} "
                            f"question={field.question!r} answer={_mv2(answer, field_hint=_hint)!r} "
                            f"before={_before_logged!r} after={_mv2(_after, field_hint=_hint)!r} "
                            f"result={'ok' if ok else 'fail'} reason={reason!r}",
                        )
                    except Exception:
                        pass
                    return ok, reason

                # ========================================================
                # CHECKBOX
                # ========================================================

                if field.kind == FieldKind.CHECKBOX:

                    return self._checkbox(
                        locator,
                        answer,
                        timing_ctx=ctx,
                    )

                # ========================================================
                # COMBOBOX
                # ========================================================

                if field.kind == FieldKind.COMBOBOX:

                    ok, reason = self._combobox(
                        work,
                        locator,
                        answer,
                        timing_ctx=ctx,
                    )
                    try:
                        _after = self._read_live_value(locator, field.kind)
                        from apps.observability.pii import mask_value as _mv3

                        logger.log(
                            logging.INFO if ok else logging.ERROR,
                            f"{_pfx} EXECUTOR_COMBOBOX "
                            f"CODE={'EXECUTOR_ALREADY_FILLED' if ok else 'EXECUTOR_COMBOBOX_FAILED'} "
                            f"question={field.question!r} answer={_mv3(answer, field_hint=_hint)!r} "
                            f"before={_before_logged!r} after={_mv3(_after, field_hint=_hint)!r} "
                            f"result={'ok' if ok else 'fail'} reason={reason!r}",
                        )
                    except Exception:
                        pass
                    return ok, reason

                # ========================================================
                # FILE
                # ========================================================

                if field.kind == FieldKind.FILE:

                    return self._file(
                        locator,
                        answer,
                        timing_ctx=ctx,
                    )

                # ========================================================
                # NORMAL INPUT / TEXTAREA / NUMBER / DATE / URL / EMAIL
                # ========================================================

                value = str(
                    answer or ""
                )

                with ctx.stage(
                    "executor.fill_input"
                ) as fill_stage:

                    try:
                        before_len = len(
                            locator.input_value()
                            or ""
                        )
                    except Exception:
                        before_len = -1

                    locator.fill(
                        value,
                        timeout=5000,
                    )

                    # Phase 5 item 34: value-settled poll instead of a
                    # blind sleep. React may commit the value a few
                    # frames after fill; read until it matches AND is
                    # stable across two consecutive reads (bounded).
                    import time as _time

                    actual = ""
                    _settle_deadline = _time.monotonic() + 1.0
                    _last = None
                    _stable_reads = 0
                    while _time.monotonic() < _settle_deadline:
                        try:
                            actual = locator.input_value()
                        except Exception:
                            break
                        if actual is not None and actual.strip() == value.strip():
                            if actual == _last:
                                _stable_reads += 1
                                if _stable_reads >= 1:
                                    break
                            else:
                                _stable_reads = 0
                            _last = actual
                            try:
                                _pause(work, page, 100)
                            except Exception:
                                break
                        else:
                            _last = actual
                            try:
                                _pause(work, page, 100)
                            except Exception:
                                break
                    else:
                        try:
                            actual = locator.input_value()
                        except Exception:
                            actual = actual or ""

                    matches = (
                        (actual or "").strip()
                        == value.strip()
                    )

                    if _should_log_performance():
                        print(
                            "[executor][fill] "
                            f"before_len={before_len} "
                            f"after_len={len(actual or '')} "
                            f"expected_len={len(value)} "
                            f"match={matches}"
                        )

                    fill_stage.record_field(
                        "fill",
                        match=matches,
                    )

                    if not matches:
                        return (
                            False,
                            (
                                "input verification failed: "
                                f"expected_len={len(value)} "
                                f"actual_len={len(actual)}"
                            ),
                        )

                return (
                    True,
                    "filled",
                )

            except Exception as exc:

                return (
                    False,
                    (
                        f"{type(exc).__name__}: "
                        f"{exc}"
                    ),
                )
                
            
    # ================================================================
    # SELECT
    # ================================================================

    def _select(
        self,
        locator: Locator,
        field: FormField,
        answer: str,
        timing_ctx: TimingContext | None = None,
    ) -> tuple[bool, str]:

        ctx = timing_ctx or create_timing_context()
        
        with ctx.stage("executor.select") as stage:
            target = _norm(answer)

            if not target:
                return (
                    False,
                    "empty select answer",
                )

            options = locator.locator("option")
            chosen_value: str | None = None
            chosen_label: str | None = None
            chosen_has_value = False

            # ------------------------------------------------------------
            # Match the actual DOM options.
            # ------------------------------------------------------------

            for index in range(options.count()):
                option = options.nth(index)

                try:
                    label = _norm(option.inner_text())
                    raw_value = option.get_attribute("value")
                    value = _norm(raw_value or "")

                except Exception:
                    continue

                if not label and not value:
                    continue

                # Exact value.
                if target == value:
                    chosen_value = raw_value or ""
                    chosen_has_value = raw_value is not None
                    chosen_label = option.inner_text().strip()
                    break

                # Exact label.
                if target == label:
                    chosen_value = raw_value or ""
                    chosen_has_value = raw_value is not None
                    chosen_label = option.inner_text().strip()
                    break

            # ------------------------------------------------------------
            # Fuzzy but deterministic matching.
            # ------------------------------------------------------------

            if chosen_value is None:
                for index in range(options.count()):
                    option = options.nth(index)

                    try:
                        label_raw = option.inner_text().strip()
                        value_raw = option.get_attribute("value") or ""
                        label = _norm(label_raw)
                        value = _norm(value_raw)

                    except Exception:
                        continue

                    if not label and not value:
                        continue

                    # Phase 1/4: boundary-aware prefix only (see
                    # validator._option_matches). Raw `target in label`
                    # matched `in` (value) against `India`, etc.
                    def _boundary_prefix(short: str, long: str) -> bool:
                        return bool(short) and long.startswith(short) and (
                            len(long) == len(short)
                            or not long[len(short)].isalnum()
                        )

                    if target and (
                        _boundary_prefix(target, label)
                        or _boundary_prefix(target, value)
                        or _boundary_prefix(label, target)
                        or _boundary_prefix(value, target)
                    ):
                        chosen_value = value_raw
                        try:
                            chosen_has_value = (
                                option.get_attribute("value") is not None)
                        except Exception:
                            chosen_has_value = False
                        chosen_label = label_raw
                        break

            if chosen_value is None:
                return (False, "select option not found")

            # ------------------------------------------------------------
            # Select by actual DOM value — or by label when the option
            # carries no value attribute (an empty value would select
            # the wrong, e.g. placeholder, option).
            # ------------------------------------------------------------

            try:
                if chosen_has_value:
                    locator.select_option(value=chosen_value, timeout=4000)
                else:
                    locator.select_option(label=chosen_label, timeout=4000)

            except Exception as first_error:
                try:
                    if chosen_has_value:
                        locator.select_option(label=chosen_label, timeout=4000)
                    else:
                        locator.select_option(value=chosen_value, timeout=4000)

                except Exception as second_error:
                    return (
                        False,
                        (
                            "select failed: "
                            f"value={type(first_error).__name__}; "
                            f"label={type(second_error).__name__}"
                        ),
                    )

            # ------------------------------------------------------------
            # Verify LIVE DOM immediately.
            # ------------------------------------------------------------

            try:
                actual_value = _norm(locator.input_value())
            except Exception as exc:
                return (
                    False,
                    (
                        "select state unreadable: "
                        f"{type(exc).__name__}: {exc}"
                    ),
                )

            expected_value = _norm(chosen_value)

            if actual_value == expected_value:
                return (
                    True,
                    "selected option",
                )

            # Some HTML controls have an empty value while the label is
            # the meaningful state. Check the selected option directly.

            try:
                selected = locator.locator("option:checked")

                if selected.count() > 0:
                    selected = selected.first

                    selected_label = _norm(selected.inner_text())
                    selected_value = _norm(selected.get_attribute("value") or "")

                    if (
                        selected_value == expected_value
                        or selected_label == _norm(chosen_label)
                    ):
                        return (
                            True,
                            "selected option",
                        )

            except Exception:
                pass

            return (
                False,
                "select verification failed: live value mismatch",
            )

    # ================================================================
    # RADIO
    # ================================================================

    def _radio(
        self,
        page: Page,
        field: FormField,
        answer: str,
        timing_ctx: TimingContext | None = None,
    ) -> tuple[bool, str]:

        ctx = timing_ctx or create_timing_context()
        
        with ctx.stage("executor.radio") as stage:
            target = _norm(answer)

            if field.name:
                safe_name = (
                    field.name
                    .replace("\\", "\\\\")
                    .replace("'", "\\'")
                )

                radios = page.locator(
                    "input[type='radio']"
                    f"[name='{safe_name}']"
                )

                for index in range(
                    radios.count()
                ):
                    radio = radios.nth(index)

                    try:
                        if (
                            not radio.is_visible()
                            or not radio.is_enabled()
                        ):
                            continue

                        value = _norm(
                            radio.get_attribute(
                                "value"
                            )
                            or ""
                        )

                        radio_id = (
                            radio.get_attribute("id")
                            or ""
                        )

                        label_text = ""

                        if radio_id:
                            label = page.locator(
                                f"label[for='{radio_id}']"
                            ).first

                            if label.count():
                                label_text = _norm(
                                    label.inner_text()
                                )

                        if (
                            target == value
                            or target == label_text
                        ):
                            radio.check(
                                timeout=4000
                            )

                            if radio.is_checked():
                                # Re-read the label to guard against
                                # checking the right node but logging the
                                # wrong text.
                                return (
                                    True,
                                    "radio selected",
                                )

                    except Exception:
                        continue

            # Phase 1 item 9: NO fallback. If the intended option cannot
            # be found, fail loudly so the field goes to HITL instead of
            # silently checking an arbitrary radio (wrong-data risk).
            logger.error(
                "EXECUTOR_RADIO_FAILED CODE=EXECUTOR_RADIO_FAILED "
                f"question={field.question!r} answer={answer!r} "
                "reason='radio option not found; refusing fallback'"
            )
            return (
                False,
                "CODE=EXECUTOR_RADIO_FAILED radio option not found",
            )

    # ================================================================
    # CHECKBOX
    # ================================================================

    def _checkbox(
        self,
        locator: Locator,
        answer: str,
        timing_ctx: TimingContext | None = None,
    ) -> tuple[bool, str]:

        ctx = timing_ctx or create_timing_context()
        
        with ctx.stage("executor.checkbox") as stage:
            value = _norm(answer)

            if value in YES:
                if not locator.is_checked():
                    locator.check(
                        timeout=4000
                    )

                if locator.is_checked():
                    return (
                        True,
                        "checked",
                    )

                return (
                    False,
                    "checkbox verification failed",
                )

            if value in NO:
                if locator.is_checked():
                    locator.uncheck(
                        timeout=4000
                    )

                if not locator.is_checked():
                    return (
                        True,
                        "unchecked",
                    )

                return (
                    False,
                    "checkbox verification failed",
                )

            return (
                False,
                "checkbox expects yes/no",
            )

    # ================================================================
    # FILE
    # ================================================================

    def _file(
        self,
        locator: Locator,
        answer: str,
        timing_ctx: TimingContext | None = None,
    ) -> tuple[bool, str]:

        ctx = timing_ctx or create_timing_context()

        with ctx.stage("executor.file") as stage:
            from apps.forms.upload_status import (
                FILE_SELECTED,
                UPLOAD_CONFIRMED,
                UPLOAD_CONTROL_UNSUPPORTED,
                UPLOAD_PENDING,
                UPLOAD_REJECTED,
                UPLOAD_UNVERIFIED,
                check_document,
                classify_upload,
                collect_upload_evidence,
            )

            # Control-type guard: custom drop-zones without a real
            # <input type=file> are unsupported (no blind retries).
            try:
                tag = (locator.evaluate("el => el.tagName") or "").lower()
                type_attr = (locator.get_attribute("type") or "").lower()
            except Exception:
                tag, type_attr = "", ""
            if tag != "input" or type_attr != "file":
                return (
                    False,
                    f"CODE=EXECUTOR_UPLOAD_UNSUPPORTED {UPLOAD_CONTROL_UNSUPPORTED}: "
                    "not an input[type=file]",
                )

            try:
                accept = locator.get_attribute("accept")
            except Exception:
                accept = None

            ok, reason = check_document(answer, accept=accept)
            if not ok:
                return (False, reason)

            path = Path(str(answer or "")).expanduser()
            expected_name = path.name

            try:
                locator.set_input_files(str(path))

                files = locator.evaluate(
                    """
                    el => Array.from(el.files || [])
                        .map(file => file.name)
                    """
                )

                if not files:
                    return (
                        False,
                        f"CODE=EXECUTOR_UPLOAD_FAILED {UPLOAD_UNVERIFIED}: "
                        "file upload verification failed",
                    )

                # Async-upload settle: poll for Lever-style confirmation
                # (.resume-upload-success / -filename / -failure) instead
                # of claiming success from el.files alone.
                import time as _time

                evidence: dict = {}
                status = FILE_SELECTED
                deadline = _time.monotonic() + 3.0
                while True:
                    evidence = collect_upload_evidence(locator)
                    status = classify_upload(evidence, expected_name)
                    if status in (UPLOAD_CONFIRMED, UPLOAD_REJECTED):
                        break
                    if _time.monotonic() >= deadline:
                        break
                    try:
                        _pause(locator, None, 250)
                    except Exception:
                        _time.sleep(0.25)
                    # Re-read in case the page replaced the node.
                    try:
                        files = locator.evaluate(
                            "el => Array.from(el.files || []).map(f => f.name)"
                        )
                        if not files:
                            status = UPLOAD_UNVERIFIED
                            break
                    except Exception:
                        break

                try:
                    stage.record_field("upload", status=status)
                except Exception:
                    pass
                try:
                    ctx.count(f"executor.upload.{status.lower()}", 1)
                except Exception:
                    pass

                if status == UPLOAD_REJECTED:
                    detail = str((evidence or {}).get("failure_text") or "")[:160]
                    return (
                        False,
                        f"CODE=EXECUTOR_UPLOAD_REJECTED {status}: "
                        f"{detail or 'server/UI rejected upload'}",
                    )
                if status == UPLOAD_CONFIRMED:
                    return (
                        True,
                        f"{status}: uploaded: {len(files)} file(s)",
                    )
                if status == UPLOAD_PENDING:
                    return (
                        True,
                        f"{status}: upload in progress: {expected_name}",
                    )
                # FILE_SELECTED on bare fixtures (no Lever confirmation
                # DOM): el.files is set, no failure shown. Report as
                # selected, not server-confirmed.
                return (
                    True,
                    f"{status}: {len(files)} file(s) selected "
                    f"({expected_name}); UI confirmation not observed",
                )

            except Exception as exc:
                return (
                    False,
                    (
                        f"file upload failed: "
                        f"{type(exc).__name__}: {exc}"
                    ),
                )

    # ================================================================
    # COMBOBOX
    # ================================================================

    def _combobox(
        self,
        page: Page,
        locator: Locator,
        answer: str,
        timing_ctx: TimingContext | None = None,
    ) -> tuple[bool, str]:

        ctx = timing_ctx or create_timing_context()

        with ctx.stage("executor.combobox") as stage:
            target = _norm(answer)
            if not target:
                return (False, "CODE=EXECUTOR_COMBOBOX_FAILED empty answer")

            def _scoped_options() -> Locator:
                """Phase 1 item 10: prefer dialog/listbox-scoped options.

                Falls back to page-wide search only for visibility
                filtering — never clicks an option outside the active
                dialog when a dialog exists.
                """
                try:
                    from apps.applications.easy_apply import get_open_dialog

                    dialog = get_open_dialog(page)
                    if dialog is not None:
                        try:
                            if dialog.locator("[role='option']").count() > 0:
                                return dialog.locator("[role='option']")
                        except Exception:
                            pass
                except Exception:
                    pass
                # Also try aria-controls scoping
                try:
                    controls = locator.get_attribute("aria-controls") or ""
                    if controls.strip():
                        first = controls.strip().split()[0]
                        scoped = page.locator(f"#{first} [role='option']")
                        try:
                            if scoped.count() > 0:
                                return scoped
                        except Exception:
                            pass
                except Exception:
                    pass
                return page.locator("[role='option']")

            def _click_exact(options: Locator) -> bool:
                for index in range(options.count()):
                    option = options.nth(index)
                    try:
                        if not option.is_visible():
                            continue
                    except Exception:
                        continue
                    try:
                        text = _norm(option.inner_text())
                    except Exception:
                        continue
                    # Phase 1 item 10: exact match only on first pass.
                    # Substring both-directions (`text in target`) let a
                    # short option like "No" match a long answer.
                    if text == target:
                        option.click(timeout=4000)
                        return True
                return False

            def _verify_selected() -> bool:
                try:
                    actual = _norm(locator.input_value())
                    if actual == target:
                        return True
                except Exception:
                    pass
                try:
                    selected = _scoped_options().filter(
                        has_text=answer.strip()[:64]
                    )
                    for index in range(min(selected.count(), 8)):
                        try:
                            if _norm(selected.nth(index).inner_text()) == target:
                                return True
                        except Exception:
                            continue
                except Exception:
                    pass
                return False

            try:
                locator.click(timeout=4000)
                _pause(page, None, 150)

                if _click_exact(_scoped_options()) and _verify_selected():
                    return (True, "combobox option selected")

                # Second pass: typed filter, then exact match only.
                try:
                    locator.fill(answer, timeout=3000)
                except Exception:
                    pass
                _pause(page, None, 200)

                if _click_exact(_scoped_options()) and _verify_selected():
                    return (True, "combobox searched and selected")

                try:
                    actual = _norm(locator.input_value())
                except Exception:
                    actual = ""
                if actual == target:
                    return (True, "combobox value filled")

            except Exception as exc:
                return (
                    False,
                    (
                        "CODE=EXECUTOR_COMBOBOX_FAILED combobox error: "
                        f"{type(exc).__name__}: {exc}"
                    ),
                )

            return (
                False,
                "CODE=EXECUTOR_COMBOBOX_FAILED combobox option not found",
            )

    def _read_live_value(self, locator: Locator, kind: FieldKind) -> str:
        """Best-effort live read for before/after logging (masked by caller)."""
        try:
            if kind in {FieldKind.RADIO, FieldKind.CHECKBOX}:
                return "checked" if locator.is_checked() else "unchecked"
            if kind == FieldKind.FILE:
                files = locator.evaluate(
                    "el => Array.from(el.files || []).map(f => f.name)"
                )
                if isinstance(files, list) and files:
                    return ",".join(str(f) for f in files[:3])
                return ""
            return str(locator.input_value() or "")
        except Exception:
            return "unknown"

    def _already_filled(
        self,
        locator: Locator,
        kind: FieldKind,
        answer: str,
    ) -> bool:
        """Check if the live DOM already has the target value filled in.

        Returns True if the field's current state matches the answer,
        so the caller can skip the fill action entirely.
        """

        try:
            if kind == FieldKind.SELECT:
                actual = str(locator.input_value() or "").strip()
                target = _norm(answer)
                return actual == target

            if kind == FieldKind.CHECKBOX:
                checked = locator.is_checked()
                value = _norm(answer)
                if value in YES:
                    return checked
                if value in NO:
                    return not checked
                return False

            if kind == FieldKind.RADIO:
                # Phase 1: presence ("any radio checked") is NOT proof the
                # target answer is filled. Never skip radio fills here —
                # let _radio verify the checked option's label/value.
                return False

            if kind == FieldKind.FILE:
                # Phase 1: presence ("any file") is NOT proof the right
                # file is attached. Compare basenames when possible.
                try:
                    files = locator.evaluate(
                        """
                        el => Array.from(el.files || [])
                            .map(file => file.name)
                        """
                    )
                except Exception:
                    return False
                if not files:
                    return False
                try:
                    expected_base = Path(str(answer or "").strip()).name.lower()
                except Exception:
                    return False
                if not expected_base:
                    return False
                return any(
                    str(f or "").lower() == expected_base
                    or expected_base in str(f or "").lower()
                    for f in (files if isinstance(files, list) else [])
                )

            actual = locator.input_value()
            if actual is None:
                return False
            actual_norm = _norm(actual)
            target = _norm(answer)
            return actual_norm == target
        except Exception:
            return False