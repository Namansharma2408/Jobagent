from __future__ import annotations

from pathlib import Path

from playwright.sync_api import Locator, Page

from .models import FieldKind, FormField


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
    ) -> tuple[bool, str]:

        locator = self._locator(
            page,
            field,
        )
        print(
            "[executor][debug] "
            f"question={field.question!r} "
            f"kind={field.kind.value!r} "
            f"answer={answer!r}"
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
                    f"value={locator.input_value()!r}"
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
            locator.scroll_into_view_if_needed(
                timeout=3000
            )

            # ========================================================
            # SELECT
            # ========================================================

            if field.kind == FieldKind.SELECT:
                return self._select(
                    locator,
                    field,
                    answer,
                )

            # ========================================================
            # RADIO
            # ========================================================

            if field.kind == FieldKind.RADIO:
                return self._radio(
                    page,
                    field,
                    answer,
                )

            # ========================================================
            # CHECKBOX
            # ========================================================

            if field.kind == FieldKind.CHECKBOX:
                return self._checkbox(
                    locator,
                    answer,
                )

            # ========================================================
            # COMBOBOX
            # ========================================================

            if field.kind == FieldKind.COMBOBOX:
                return self._combobox(
                    page,
                    locator,
                    answer,
                )

            # ========================================================
            # FILE
            # ========================================================

            if field.kind == FieldKind.FILE:
                return self._file(
                    locator,
                    answer,
                )

            # ========================================================
            # NORMAL INPUT / TEXTAREA / NUMBER / DATE / URL / EMAIL
            # ========================================================

            value = str(
                answer or ""
            )
            print(
                "[executor][fill] "
                f"BEFORE value={locator.input_value()!r} "
                f"expected={value!r}"
            )
            locator.fill(
                value,
                timeout=5000,
            )

            page.wait_for_timeout(100)

            actual = locator.input_value()
            print(
                "[executor][fill] "
                f"AFTER value={actual!r} "
                f"expected={value!r}"
            )
            if actual.strip() != value.strip():
                return (
                    False,
                    (
                        "input verification failed: "
                        f"expected={value!r} "
                        f"actual={actual!r}"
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
    ) -> tuple[bool, str]:

        target = _norm(answer)

        if not target:
            return (
                False,
                "empty select answer",
            )

        options = locator.locator(
            "option"
        )

        chosen_value: str | None = None
        chosen_label: str | None = None

        # ------------------------------------------------------------
        # Match the actual DOM options.
        # ------------------------------------------------------------

        for index in range(
            options.count()
        ):
            option = options.nth(index)

            try:
                label = _norm(
                    option.inner_text()
                )

                value = _norm(
                    option.get_attribute(
                        "value"
                    )
                    or ""
                )

            except Exception:
                continue

            if not label and not value:
                continue

            # Exact value.
            if target == value:
                chosen_value = (
                    option.get_attribute("value")
                    or ""
                )
                chosen_label = (
                    option.inner_text().strip()
                )
                break

            # Exact label.
            if target == label:
                chosen_value = (
                    option.get_attribute("value")
                    or ""
                )
                chosen_label = (
                    option.inner_text().strip()
                )
                break

        # ------------------------------------------------------------
        # Fuzzy but deterministic matching.
        #
        # Examples:
        #
        #   +91
        #       -> India (+91)
        #
        #   India
        #       -> India (+91)
        #
        #   english
        #       -> English
        # ------------------------------------------------------------

        if chosen_value is None:

            for index in range(
                options.count()
            ):
                option = options.nth(index)

                try:
                    label_raw = (
                        option.inner_text().strip()
                    )

                    value_raw = (
                        option.get_attribute(
                            "value"
                        )
                        or ""
                    )

                    label = _norm(
                        label_raw
                    )

                    value = _norm(
                        value_raw
                    )

                except Exception:
                    continue

                if not label and not value:
                    continue

                if (
                    target
                    and (
                        target in label
                        or target in value
                    )
                ):
                    chosen_value = value_raw
                    chosen_label = label_raw
                    break

        if chosen_value is None:
            return (
                False,
                "select option not found",
            )

        # ------------------------------------------------------------
        # Select by actual DOM value.
        # ------------------------------------------------------------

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
                        "select failed: "
                        f"value={type(first_error).__name__}; "
                        f"label={type(second_error).__name__}"
                    ),
                )

        # ------------------------------------------------------------
        # Verify LIVE DOM immediately.
        # ------------------------------------------------------------

        try:
            actual_value = _norm(
                locator.input_value()
            )
        except Exception as exc:
            return (
                False,
                (
                    "select state unreadable: "
                    f"{type(exc).__name__}: {exc}"
                ),
            )

        expected_value = _norm(
            chosen_value
        )

        if actual_value == expected_value:
            return (
                True,
                (
                    "selected: "
                    f"{chosen_label or chosen_value}"
                ),
            )

        # Some HTML controls have an empty value while the label is
        # the meaningful state. Check the selected option directly.

        try:
            selected = locator.locator(
                "option:checked"
            )

            if selected.count() > 0:
                selected = selected.first

                selected_label = _norm(
                    selected.inner_text()
                )

                selected_value = _norm(
                    selected.get_attribute(
                        "value"
                    )
                    or ""
                )

                if (
                    selected_value == expected_value
                    or selected_label == _norm(
                        chosen_label
                    )
                ):
                    return (
                        True,
                        (
                            "selected: "
                            f"{chosen_label or chosen_value}"
                        ),
                    )

        except Exception:
            pass

        return (
            False,
            (
                "select verification failed: "
                f"expected={chosen_value!r} "
                f"actual={actual_value!r}"
            ),
        )

    # ================================================================
    # RADIO
    # ================================================================

    def _radio(
        self,
        page: Page,
        field: FormField,
        answer: str,
    ) -> tuple[bool, str]:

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
    ) -> tuple[bool, str]:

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
    ) -> tuple[bool, str]:

        path = Path(
            str(answer or "")
        ).expanduser()

        if not path.is_file():
            return (
                False,
                f"file does not exist: {path}",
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
                f"uploaded: {files[0]}",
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
    ) -> tuple[bool, str]:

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