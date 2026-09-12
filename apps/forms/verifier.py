from __future__ import annotations

from .executor import NO, YES, FormExecutor
from .models import FieldKind, FormField


def _norm(value: object) -> str:
    return " ".join(
        str(value or "")
        .strip()
        .lower()
        .split()
    )


class FormVerifier:
    """
    Verify against the LIVE browser state.

    Never rely on FormField.value because that is a snapshot captured
    before execution. This verifier intentionally re-reads Playwright.
    """

    def __init__(self) -> None:
        self.executor = FormExecutor()

    def _locator(self, page, field: FormField):
        return self.executor._locator(
            page,
            field,
        )

    def verify(
        self,
        page,
        field: FormField,
        expected: str,
        timing_ctx=None,
    ) -> bool:

        ctx = timing_ctx
        stage = None
        if ctx is not None:
            try:
                stage = ctx.stage("verifier.verify")
                stage.__enter__()
            except Exception:
                stage = None
        try:
            return self._verify_inner(page, field, expected, ctx)
        finally:
            if stage is not None:
                try:
                    stage.__exit__(None, None, None)
                except Exception:
                    pass

    def _verify_inner(
        self,
        page,
        field: FormField,
        expected: str,
        timing_ctx=None,
    ) -> bool:

        locator = self._locator(
            page,
            field,
        )

        if locator is None:
            return False

        target = _norm(expected)

        try:

            # ============================================================
            # SELECT
            # ============================================================

            if field.kind == FieldKind.SELECT:

                selected = locator.locator(
                    "option:checked"
                )

                if selected.count() == 0:
                    return False

                selected = selected.first

                actual_value = _norm(
                    selected.get_attribute(
                        "value"
                    )
                    or ""
                )

                actual_label = _norm(
                    selected.inner_text()
                )

                # Exact value
                if target == actual_value:
                    return True

                # Exact label
                if target == actual_label:
                    return True

                # Normalized containment
                if target and (
                    target in actual_label
                    or actual_label in target
                ):
                    return True

                # Compare against the original field options.
                for option in field.options:

                    option_value = _norm(
                        option.value
                    )

                    option_label = _norm(
                        option.label
                    )

                    if (
                        target == option_value
                        or target == option_label
                    ):
                        return (
                            actual_value
                            == option_value
                            or actual_label
                            == option_label
                        )

                return False

            # ============================================================
            # RADIO
            # ============================================================

            if field.kind == FieldKind.RADIO:

                target = _norm(expected)

                # Prefer the group represented by field.name.
                if field.name:

                    radios = page.locator(
                        "input[type='radio']"
                    ).filter(
                        has=page.locator(
                            f"[name='{field.name}']"
                        )
                    )

                    # The above can be unreliable for some DOMs.
                    # Fall back to direct CSS when possible.
                    try:
                        escaped_name = (
                            field.name
                            .replace("\\", "\\\\")
                            .replace("'", "\\'")
                        )

                        radios = page.locator(
                            f"input[type='radio'][name='{escaped_name}']"
                        )
                    except Exception:
                        pass

                else:
                    radios = locator

                for index in range(
                    radios.count()
                ):

                    radio = radios.nth(index)

                    try:
                        if not radio.is_visible():
                            continue

                        if not radio.is_checked():
                            continue

                        value = _norm(
                            radio.get_attribute(
                                "value"
                            )
                            or ""
                        )

                        if value == target:
                            return True

                        radio_id = (
                            radio.get_attribute(
                                "id"
                            )
                            or ""
                        )

                        if radio_id:

                            label = page.locator(
                                f"label[for='{radio_id}']"
                            ).first

                            if label.count():

                                label_text = _norm(
                                    label.inner_text()
                                )

                                if (
                                    label_text == target
                                    or target in label_text
                                ):
                                    return True

                    except Exception:
                        continue

                return False

            # ============================================================
            # CHECKBOX
            # ============================================================

            if field.kind == FieldKind.CHECKBOX:

                checked = locator.is_checked()

                if target in YES:
                    return checked

                if target in NO:
                    return not checked

                return False

            # ============================================================
            # COMBOBOX
            # ============================================================

            if field.kind == FieldKind.COMBOBOX:

                actual = _norm(
                    locator.input_value()
                )

                if actual == target:
                    return True

                if (
                    target
                    and target in actual
                ):
                    return True

                try:

                    selected = page.locator(
                        "[role='option'][aria-selected='true']"
                    )

                    for index in range(
                        selected.count()
                    ):

                        option = selected.nth(index)

                        if not option.is_visible():
                            continue

                        text = _norm(
                            option.inner_text()
                        )

                        if (
                            text == target
                            or target in text
                        ):
                            return True

                except Exception:
                    pass

                return False

            # ============================================================
            # FILE
            # ============================================================

            if field.kind == FieldKind.FILE:

                files = locator.evaluate(
                    """
                    el => Array.from(el.files || [])
                        .map(file => file.name)
                    """
                )

                return bool(files)

            # ============================================================
            # NORMAL INPUTS
            # ============================================================

            actual = _norm(
                locator.input_value()
            )

            if field.kind == FieldKind.PHONE:

                actual_digits = "".join(
                    ch
                    for ch in actual
                    if ch.isdigit()
                )

                target_digits = "".join(
                    ch
                    for ch in target
                    if ch.isdigit()
                )

                return (
                    actual_digits
                    == target_digits
                )

            return actual == target

        except Exception:
            return False
    def verify_all_required(
        self,
        page,
        fields: list[FormField],
        timing_ctx=None,
    ) -> tuple[bool, list[str]]:
        missing: list[str] = []

        for field in fields:
            if not field.required:
                continue

            locator = self._locator(
                page,
                field,
            )

            if locator is None:
                missing.append(
                    field.question
                )
                continue

            try:
                if field.kind == FieldKind.RADIO:
                    if not self.verify(
                        page,
                        field,
                        field.value,
                        timing_ctx=timing_ctx,
                    ):
                        if not locator.is_checked():
                            missing.append(
                                field.question
                            )
                    continue

                if field.kind == FieldKind.CHECKBOX:
                    if not locator.is_checked():
                        missing.append(
                            field.question
                        )
                    continue

                if field.kind == FieldKind.FILE:
                    if not self.verify(
                        page,
                        field,
                        field.value,
                        timing_ctx=timing_ctx,
                    ):
                        missing.append(
                            field.question
                        )
                    continue

                if not locator.input_value().strip():
                    missing.append(
                        field.question
                    )

            except Exception:
                missing.append(
                    field.question
                )

        return (
            not missing,
            missing,
        )
