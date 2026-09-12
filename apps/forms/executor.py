from __future__ import annotations

import os
from pathlib import Path

from playwright.sync_api import Locator, Page

from .models import FieldKind, FormField
from apps.applications.timing import TimingContext, create_timing_context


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
        page: Page,
        field: FormField,
    ) -> Locator | None:

        if not field.locator:
            return None

        try:
            if field.locator.strategy == "css":
                locator = page.locator(
                    field.locator.value
                )

            elif field.locator.strategy == "label":
                locator = page.get_by_label(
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
    ) -> tuple[bool, str]:

        ctx = timing_ctx or create_timing_context()
        
        with ctx.stage("executor.fill") as stage:
            stage.record_field(field.kind.value)
            stage.record_field(field.kind.value, required=field.required)
            
            # Use pre-resolved locator if available, otherwise resolve
            if pre_resolved_locator is not None:
                locator = pre_resolved_locator
                ctx.count("executor.locator_reused")
            else:
                locator = self._locator(page, field)
                ctx.count("executor.locator_resolved")

            # Safe logging - no PII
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
                            f"cannot inspect locator: {type(exc).__name__}: {exc}"
                        )

            if locator is None:
                return (
                    False,
                    "live locator unavailable",
                )

            try:
                with ctx.stage("executor.scroll") as scroll_stage:
                    locator.scroll_into_view_if_needed(timeout=3000)

                # ========================================================
                # SELECT
                # ========================================================

                if field.kind == FieldKind.SELECT:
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
                    return self._radio(
                        page,
                        field,
                        answer,
                        timing_ctx=ctx,
                    )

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
                    return self._combobox(
                        page,
                        locator,
                        answer,
                        timing_ctx=ctx,
                    )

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

                value = str(answer or "")
                
                with ctx.stage("executor.fill_input") as fill_stage:
                    try:
                        before_len = len(locator.input_value() or "")
                    except Exception:
                        before_len = -1
                    
                    locator.fill(value, timeout=5000)
                    
                    page.wait_for_timeout(100)
                    
                    actual = locator.input_value()
                    
                    if _should_log_performance():
                        print(
                            "[executor][fill] "
                            f"before_len={before_len} "
                            f"after_len={len(actual or '')} "
                            f"expected_len={len(value)} "
                            f"match={actual.strip() == value.strip()}"
                        )
                    
                    fill_stage.record_field("fill", match=actual.strip() == value.strip())
                    
                    if actual.strip() != value.strip():
                        return (
                            False,
                            (
                                "input verification failed: "
                                f"expected_len={len(value)} "
                                f"actual_len={len(actual)}"
                            ),
                        )

                return (True, "filled")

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

            # ------------------------------------------------------------
            # Match the actual DOM options.
            # ------------------------------------------------------------

            for index in range(options.count()):
                option = options.nth(index)

                try:
                    label = _norm(option.inner_text())
                    value = _norm(option.get_attribute("value") or "")

                except Exception:
                    continue

                if not label and not value:
                    continue

                # Exact value.
                if target == value:
                    chosen_value = option.get_attribute("value") or ""
                    chosen_label = option.inner_text().strip()
                    break

                # Exact label.
                if target == label:
                    chosen_value = option.get_attribute("value") or ""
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

                    if target and (target in label or target in value):
                        chosen_value = value_raw
                        chosen_label = label_raw
                        break

            if chosen_value is None:
                return (False, "select option not found")

            # ------------------------------------------------------------
            # Select by actual DOM value.
            # ------------------------------------------------------------

            try:
                locator.select_option(value=chosen_value, timeout=4000)

            except Exception as first_error:
                try:
                    locator.select_option(label=chosen_label, timeout=4000)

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
                            or (
                                target
                                and target in label_text
                            )
                        ):
                            radio.check(
                                timeout=4000
                            )

                            if radio.is_checked():
                                return (
                                    True,
                                    "radio selected",
                                )

                    except Exception:
                        continue

            fallback = self._locator(
                page,
                field,
            )

            if fallback:
                try:
                    fallback.check(
                        timeout=4000
                    )

                    if fallback.is_checked():
                        return (
                            True,
                            "radio checked",
                        )

                except Exception:
                    pass

            return (
                False,
                "radio option not found",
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
            path = Path(
                str(answer or "")
            ).expanduser()

            if not path.is_file():
                return (
                    False,
                    "file does not exist",
                )

            try:
                locator.set_input_files(
                    str(path)
                )

                files = locator.evaluate(
                    """
                    el => Array.from(el.files || [])
                        .map(file => file.name)
                    """
                )

                if not files:
                    return (
                        False,
                        "file upload verification failed",
                    )

                return (
                    True,
                    f"uploaded: {len(files)} file(s)",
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

            try:
                locator.click(
                    timeout=4000
                )

                page.wait_for_timeout(
                    150
                )

                options = page.locator(
                    "[role='option']"
                )

                for index in range(
                    options.count()
                ):
                    option = options.nth(index)

                    if not option.is_visible():
                        continue

                    text = _norm(
                        option.inner_text()
                    )

                    if (
                        text == target
                        or target in text
                        or text in target
                    ):
                        option.click(
                            timeout=4000
                        )

                        return (
                            True,
                            "combobox option selected",
                        )

                locator.fill(
                    answer,
                    timeout=3000,
                )

                page.wait_for_timeout(
                    200
                )

                for index in range(
                    options.count()
                ):
                    option = options.nth(index)

                    if not option.is_visible():
                        continue

                    text = _norm(
                        option.inner_text()
                    )

                    if (
                        target in text
                        or text in target
                    ):
                        option.click(
                            timeout=4000
                        )

                        return (
                            True,
                            "combobox searched and selected",
                        )

                actual = _norm(
                    locator.input_value()
                )

                if actual == target:
                    return (
                        True,
                        "combobox value filled",
                    )

            except Exception as exc:
                return (
                    False,
                    (
                        f"combobox error: "
                        f"{type(exc).__name__}: {exc}"
                    ),
                )

            return (
                False,
                "combobox option not found",
            )