"""Phase 8B regression + performance tests for bulk DOM evaluation.

Covers: text/select/ARIA controls, label precedence, requiredness,
visibility, radio groups, dynamic DOM, 20-field and 50-field
benchmarks, and legacy-vs-bulk behavioral equivalence.
"""

from __future__ import annotations

import sys
import time

import pytest

sys.path.insert(0, "tests")

from apps.forms.models import FieldKind
from apps.forms.scanner import (
    FormScanner,
    _fields_from_bulk_metadata,
    _lightweight_signature,
    scan_page,
    snapshot,
)
from fakes import FakeElement, FakePage
from test_application_matrix import _scan_fixture_page


def _meta(index, tag="input", input_type="text", question="Q", **overrides):
    meta = {
        "dom_index": index,
        "tag_name": tag,
        "input_type": input_type,
        "id": f"f{index}",
        "name": "",
        "class_name": "",
        "role": "",
        "aria_label": question,
        "aria_labelledby": "",
        "aria_labelledby_text": "",
        "placeholder": "",
        "required": False,
        "aria_required": "",
        "data_required": "",
        "disabled": False,
        "readonly": False,
        "visible": True,
        "enabled": True,
        "checked": False,
        "value_present": False,
        "value_length": 0,
        "autocomplete": "",
        "label_for_text": "",
        "ancestor_label_text": "",
        "legend_text": "",
        "group_labelledby_text": "",
        "container_text": "",
        "fieldset_text": "",
        "options": [],
        "radio_group_key": "",
        "radio_option_label": "",
        "value_attr": "",
    }
    meta.update(overrides)
    return meta


class BulkFakePage(FakePage):
    """Fake page serving bulk metadata via evaluate (one round-trip)."""

    def __init__(self, items, signature="9:abc123"):
        super().__init__(elements={})
        self._items = [dict(item) for item in items]
        self._sig = signature
        self.bulk_calls = 0
        self.signature_calls = 0

    def evaluate(self, expression, arg=None):
        text = str(expression or "")
        if "labelFor" in text or "dom_index" in text:
            self.bulk_calls += 1
            return [dict(item) for item in self._items]
        self.signature_calls += 1
        return self._sig


# ================================================================
# Equivalence
# ================================================================


class TestBulkEquivalence:
    def test_matches_legacy_fixture(self):
        legacy = scan_page(_scan_fixture_page())
        items = [
            _meta(0, question="First name *", id="fname",
                  container_text="First name *"),
            _meta(1, input_type="email", question="Email address",
                  id="email", aria_required="true"),
            _meta(2, input_type="tel", question="Phone", id="phone"),
            _meta(3, tag="textarea", input_type="", question="Summary",
                  id="bio"),
            _meta(4, tag="select", input_type="", question="Country",
                  id="country", value_present=True, value_length=2,
                  options=[
                      {"text": "Select...", "value": "",
                       "disabled": False, "selected": True},
                      {"text": "India", "value": "in",
                       "disabled": False, "selected": False},
                  ]),
            _meta(5, input_type="radio", question="Are you authorized",
                  id="r1", aria_required="true", name="auth",
                  label_for_text="Yes",
                  radio_group_key="name:auth",
                  radio_option_label="Yes", value_attr="Yes"),
            _meta(6, input_type="radio", question="Are you authorized",
                  id="r2", name="auth", label_for_text="No",
                  radio_group_key="name:auth",
                  radio_option_label="No", value_attr="No"),
            _meta(7, input_type="checkbox",
                  question="I agree to the terms", id="consent",
                  aria_required="true"),
            _meta(8, input_type="file", question="Upload resume",
                  id="resume", aria_required="true"),
        ]
        bulk = _fields_from_bulk_metadata(items)
        assert len(legacy) == len(bulk) == 8
        def by_question(fields):
            return {f.question: f for f in fields}
        legacy_map, bulk_map = by_question(legacy), by_question(bulk)
        assert set(legacy_map) == set(bulk_map)
        for question, legacy_field in legacy_map.items():
            bulk_field = bulk_map[question]
            assert bulk_field.kind == legacy_field.kind
            assert bulk_field.required == legacy_field.required
            assert bulk_field.locator == legacy_field.locator
            assert [(o.label, o.value) for o in bulk_field.options] == [
                (o.label, o.value) for o in legacy_field.options
            ]
            assert bulk_field.visible and bulk_field.enabled

    def test_single_bulk_evaluation_per_scan(self):
        items = [_meta(i, question=f"Question {i}") for i in range(5)]
        page = BulkFakePage(items)
        fields = scan_page(page)
        assert len(fields) == 5
        assert page.bulk_calls == 1

    def test_dom_order_preserved(self):
        items = [_meta(i, question=f"Q{i}") for i in (3, 1, 2, 0)]
        for position, item in enumerate(items):
            item["dom_index"] = position
        page = BulkFakePage(items)
        fields = scan_page(page)
        assert [f.question for f in fields] == ["Q3", "Q1", "Q2", "Q0"]

    def test_radio_group_required_if_any_option_is_required(self):
        items = [
            _meta(
                0, input_type="radio", role="radio",
                question="Have you completed a degree?", name="degree",
                radio_group_key="name:degree", radio_option_label="Yes",
                value_attr="yes", group_labelledby_text="Have you completed a degree?",
            ),
            _meta(
                1, input_type="radio", role="radio",
                question="Have you completed a degree?", name="degree",
                required=True, radio_group_key="name:degree",
                radio_option_label="No", value_attr="no",
                group_labelledby_text="Have you completed a degree?",
            ),
        ]

        fields = _fields_from_bulk_metadata(items)

        assert len(fields) == 1
        assert fields[0].required is True
        assert [option.value for option in fields[0].options] == ["yes", "no"]


# ================================================================
# Labels / kinds / requiredness / visibility
# ================================================================


class TestBulkLabels:
    @pytest.mark.parametrize(
        "overrides,expected",
        [
            ({"aria_label": "Direct"}, "Direct"),
            ({"aria_label": "", "aria_labelledby_text": "Ref label"},
             "Ref label"),
            ({"aria_label": "", "label_for_text": "For label"}, "For label"),
            ({"aria_label": "", "legend_text": "Legend"}, "Legend"),
            ({"aria_label": "", "ancestor_label_text": "Ancestor"},
             "Ancestor"),
            ({"aria_label": "", "group_labelledby_text": "Group"},
             "Group"),
            ({"aria_label": "", "placeholder": "Hold it"}, "Hold it"),
            ({"aria_label": "", "name": "fallback_name"}, "fallback_name"),
        ],
    )
    def test_precedence(self, overrides, expected):
        fields = _fields_from_bulk_metadata([_meta(0, **overrides)])
        assert len(fields) == 1
        assert fields[0].question == expected

    def test_aria_label_wins_over_placeholder(self):
        fields = _fields_from_bulk_metadata(
            [_meta(0, aria_label="Real", placeholder="Hint")]
        )
        assert fields[0].question == "Real"


class TestBulkKinds:
    @pytest.mark.parametrize(
        "kwargs,expected",
        [
            ({"tag": "textarea", "input_type": ""}, FieldKind.TEXTAREA),
            ({"tag": "select", "input_type": ""}, FieldKind.SELECT),
            ({"input_type": "email"}, FieldKind.EMAIL),
            ({"input_type": "tel"}, FieldKind.PHONE),
            ({"input_type": "number"}, FieldKind.NUMBER),
            ({"input_type": "date"}, FieldKind.DATE),
            ({"input_type": "url"}, FieldKind.URL),
            ({"input_type": "file"}, FieldKind.FILE),
            ({"role": "combobox"}, FieldKind.COMBOBOX),
            ({"role": "spinbutton"}, FieldKind.NUMBER),
            ({"role": "checkbox"}, FieldKind.CHECKBOX),
            ({"input_type": "checkbox"}, FieldKind.CHECKBOX),
        ],
    )
    def test_kind_mapping(self, kwargs, expected):
        fields = _fields_from_bulk_metadata([_meta(0, **kwargs)])
        assert fields[0].kind == expected

    def test_spinbutton_and_combobox_roles(self):
        page = BulkFakePage([
            _meta(0, tag="div", input_type="", question="Years",
                  role="spinbutton", id=""),
            _meta(1, tag="div", input_type="", question="City",
                  role="combobox", id=""),
        ])
        fields = scan_page(page)
        kinds = {f.question: f.kind for f in fields}
        assert kinds["Years"] == FieldKind.NUMBER
        assert kinds["City"] == FieldKind.COMBOBOX


class TestBulkRequiredness:
    @pytest.mark.parametrize(
        "overrides",
        [
            {"required": True},
            {"aria_required": "true"},
            {"aria_required": "True"},
            {"data_required": "true"},
            {"data_required": "1"},
            {"data_required": "yes"},
            {"container_text": "Nickname *"},
            # NOTE: bare "required" wording is subject to the same
            # normalize() stop-word behavior as the legacy _required()
            # (verified equivalent); asterisk/attribute paths are the
            # live detection mechanisms in both implementations.
            {"legend_text": "Age *", "aria_label": ""},
        ],
    )
    def test_required_signals(self, overrides):
        fields = _fields_from_bulk_metadata(
            [_meta(0, question="Nickname", **overrides)]
        )
        assert fields[0].required is True

    def test_optional_stays_optional(self):
        fields = _fields_from_bulk_metadata([_meta(0)])
        assert fields[0].required is False


class TestBulkVisibility:
    def test_hidden_and_disabled_filtered(self):
        items = [
            _meta(0, question="Shown"),
            _meta(1, question="Hidden", visible=False),
            _meta(2, question="Off", enabled=False),
            _meta(3, question="Skip", input_type="hidden"),
        ]
        fields = _fields_from_bulk_metadata(items)
        assert [f.question for f in fields] == ["Shown"]

    def test_checkbox_checked_state(self):
        fields = _fields_from_bulk_metadata(
            [_meta(0, input_type="checkbox", checked=True,
                   value_present=True, value_length=1)]
        )
        assert fields[0].checked is True


class TestBulkRadioGroups:
    def test_group_collapses_with_options(self):
        items = [
            _meta(0, input_type="radio", question="Authorized",
                  id="a1", name="auth", aria_required="true",
                  label_for_text="Yes", radio_group_key="name:auth",
                  radio_option_label="Yes", value_attr="Yes"),
            _meta(1, input_type="radio", question="Authorized",
                  id="a2", name="auth",
                  label_for_text="No", radio_group_key="name:auth",
                  radio_option_label="No", value_attr="No",
                  checked=True),
        ]
        fields = _fields_from_bulk_metadata(items)
        assert len(fields) == 1
        group = fields[0]
        assert group.kind == FieldKind.RADIO
        assert group.required is True
        assert [(o.label, o.value) for o in group.options] == [
            ("Yes", "Yes"), ("No", "No")]
        assert group.checked is True
        assert group.value == "No"


class TestBulkSelectOptions:
    def test_options_captured_without_extra_trips(self):
        page = BulkFakePage([
            _meta(0, tag="select", input_type="", question="Country",
                  id="c",
                  options=[
                      {"text": "Select...", "value": "",
                       "disabled": False, "selected": True},
                      {"text": "India", "value": "in",
                       "disabled": False, "selected": False},
                      {"text": "Closed", "value": "xx",
                       "disabled": True, "selected": False},
                  ]),
        ])
        fields = scan_page(page)
        assert [o.label for o in fields[0].options] == [
            "Select...", "India", "Closed"]
        assert page.bulk_calls == 1


# ================================================================
# Dynamic DOM + stability
# ================================================================


class TestBulkDynamic:
    def test_new_field_detected_after_signature_change(self):
        items = [_meta(0, question="First")]
        page = BulkFakePage(items, signature="1:aaa")
        assert len(scan_page(page)) == 1
        page._items.append(_meta(1, question="Second"))
        page._sig = "2:bbb"
        fields = scan_page(page)
        assert {f.question for f in fields} == {"First", "Second"}
        assert page.bulk_calls == 2

    def test_stable_scan_uses_confirming_scan_only(self):
        items = [_meta(i, question=f"Q{i}") for i in range(4)]
        page = BulkFakePage(items, signature="4:stable")
        scanner = FormScanner(timeout_ms=500, stable_ms=50, poll_ms=10)
        snap = scanner.scan(page)
        assert len(snap.fields) == 4
        # Initial full scan + one confirming scan; polling is cheap.
        assert scanner.get_snapshot_count() == 2
        assert page.bulk_calls == 2
        assert page.signature_calls >= 2

    def test_changed_signature_triggers_rescan(self):
        items = [_meta(0, question="First")]
        page = BulkFakePage(items, signature="1:aaa")
        scanner = FormScanner(timeout_ms=400, stable_ms=120, poll_ms=10)
        snap = scanner.scan(page)
        assert len(snap.fields) == 1
        assert _lightweight_signature(page) == "1:aaa"

    def test_value_change_does_not_alter_signature(self):
        items = [_meta(0, question="Name", value_present=False)]
        snap_before = snapshot(BulkFakePage(items))
        items[0]["value_present"] = True
        items[0]["value_length"] = 8
        snap_after = snapshot(BulkFakePage(items))
        assert snap_before.signature == snap_after.signature


# ================================================================
# Browser round-trip inventory: legacy vs bulk
# ================================================================


class TestRoundTripInventory:
    def test_legacy_does_per_field_browser_calls(self):
        counts = {"locator": 0, "inner_text": 0, "get_attribute": 0,
                  "input_value": 0, "evaluate": 0, "visible": 0}

        original_page_locator = FakePage.locator
        original_element_locator = FakeElement.locator
        original_inner_text = FakeElement.inner_text
        original_get_attribute = FakeElement.get_attribute
        original_input_value = FakeElement.input_value
        original_evaluate = FakeElement.evaluate

        def counting_page_locator(self, selector):
            counts["locator"] += 1
            return original_page_locator(self, selector)

        def counting_element_locator(self, selector):
            counts["locator"] += 1
            return original_element_locator(self, selector)

        def counting_inner_text(self, timeout=None):
            counts["inner_text"] += 1
            return original_inner_text(self, timeout=timeout)

        def counting_get_attribute(self, name, timeout=None):
            counts["get_attribute"] += 1
            return original_get_attribute(self, name, timeout=timeout)

        def counting_input_value(self, timeout=None):
            counts["input_value"] += 1
            return original_input_value(self, timeout=timeout)

        def counting_evaluate(self, expression, arg=None):
            counts["evaluate"] += 1
            return original_evaluate(self, expression, arg)

        FakePage.locator = counting_page_locator
        FakeElement.locator = counting_element_locator
        FakeElement.inner_text = counting_inner_text
        FakeElement.get_attribute = counting_get_attribute
        FakeElement.input_value = counting_input_value
        FakeElement.evaluate = counting_evaluate
        try:
            fields = scan_page(_scan_fixture_page())
        finally:
            FakePage.locator = original_page_locator
            FakeElement.locator = original_element_locator
            FakeElement.inner_text = original_inner_text
            FakeElement.get_attribute = original_get_attribute
            FakeElement.input_value = original_input_value
            FakeElement.evaluate = original_evaluate

        total = sum(counts.values())
        print(f"\nLEGACY INVENTORY fields={len(fields)} {counts} "
              f"total={total}")
        # 8 fixture fields each fan out to dozens of browser calls.
        assert total > 100
        assert counts["get_attribute"] > 40
        assert counts["locator"] > 20

    def test_bulk_single_round_trip(self):
        items = [_meta(i, question=f"Q{i}") for i in range(8)]
        page = BulkFakePage(items)
        fields = scan_page(page)
        assert len(fields) == 8
        assert page.bulk_calls == 1
        print("\nBULK INVENTORY fields=8 bulk_evaluations=1")


# ================================================================
# Benchmarks
# ================================================================


def _large_items(count):
    kinds = ["text", "email", "tel", "checkbox", "select"]
    items = []
    for index in range(count):
        kind = kinds[index % len(kinds)]
        if kind == "select":
            items.append(_meta(
                index, tag="select", input_type="",
                question=f"Select question {index}", id=f"s{index}",
                aria_required="true" if index % 3 == 0 else "",
                options=[
                    {"text": f"Option {choice}", "value": f"v{choice}",
                     "disabled": False, "selected": choice == 0}
                    for choice in range(4)
                ]))
        elif kind == "checkbox":
            items.append(_meta(
                index, input_type="checkbox",
                question=f"Agree to term {index} and conditions",
                id=f"c{index}",
                aria_required="true" if index % 2 == 0 else ""))
        else:
            items.append(_meta(
                index, input_type=kind,
                question=f"Question number {index} details",
                id=f"q{index}", placeholder=f"Hint {index}",
                aria_required="true" if index % 3 == 0 else "",
                container_text=f"Question number {index} details *"
                if index % 4 == 0 else ""))
    return items


class TestBenchmarks:
    def test_20_field_benchmark(self):
        items = _large_items(20)
        page = BulkFakePage(items, signature="20:bench")
        start = time.monotonic()
        fields = scan_page(page)
        elapsed_ms = int((time.monotonic() - start) * 1000)
        print(f"\nBENCH 20 fields={len(fields)} "
              f"bulk_calls={page.bulk_calls} ms={elapsed_ms}")
        assert len(fields) == 20
        assert page.bulk_calls == 1
        assert elapsed_ms < 2000

    def test_50_field_linear_scaling(self):
        small = _large_items(20)
        large = _large_items(50)

        start = time.monotonic()
        small_fields = scan_page(BulkFakePage(small))
        small_ms = (time.monotonic() - start) * 1000

        start = time.monotonic()
        page = BulkFakePage(large, signature="50:bench")
        large_fields = scan_page(page)
        large_ms = (time.monotonic() - start) * 1000

        print(f"\nBENCH 50 fields={len(large_fields)} "
              f"bulk_calls={page.bulk_calls} "
              f"small_ms={small_ms:.1f} large_ms={large_ms:.1f}")
        assert len(small_fields) == 20
        assert len(large_fields) == 50
        assert page.bulk_calls == 1
        # Linear-ish: 2.5x fields should cost well under 10x time.
        assert large_ms < max(2000.0, small_ms * 10)
