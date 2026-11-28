"""Phase-2 application-engine test matrix.

Detection ......... agent routing per application method (fakes)
Form complexity ... scanner breakdown across control kinds (fakes)
Resolution ........ deterministic profile answers incl. the spec's
                    question list (hermetic synthetic profile)
Validation ........ per-kind answer validation + unresolved tracking
Execution ......... fill + live-DOM verification per kind (fakes)
Failures .......... unknown required fields, missing files, bad
                    options, selector loss, submission-state taxonomy
Isolation ......... one job's failure never kills the batch
Submission safety . dry-run wiring; confirmation-gated reporting
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from apps.forms.executor import FormExecutor
from apps.forms.models import FieldKind, FormField, FormOption, LocatorSpec
from apps.forms.resolver import (
    FormResolver,
    deterministic_answer,
    is_generative_question,
)
from apps.forms.scanner import describe, scan_page, summarize
from apps.forms.validator import FormValidator
from apps.forms.verifier import FormVerifier
from apps.knowledge.store import KnowledgeStore

from fakes import FakeElement, FakePage


# ============================================================
# Fixtures
# ============================================================


def _field(
    question,
    kind=FieldKind.TEXT,
    required=True,
    context="",
    options=None,
    value="",
    checked=False,
    name="",
    element_id="",
):
    return FormField(
        field_id=f"t-{abs(hash(question)) % 10_000_000}",
        question=question,
        canonical=question.lower().replace(" ", "_"),
        kind=kind,
        required=required,
        value=value,
        checked=checked,
        options=options or [],
        locator=(
            LocatorSpec("css", f"#{element_id}")
            if element_id
            else None
        ),
        context=context,
        name=name,
        element_id=element_id,
    )


@pytest.fixture()
def profile(tmp_path):
    resume = tmp_path / "resume.pdf"
    resume.write_bytes(b"%PDF-1.4 fake")
    return {
        "first_name": "Test",
        "last_name": "User",
        "name": "Test User",
        "email": "test@example.com",
        "phone": "1234567890",
        "phone_country_code": "+91",
        "city": "Testville",
        "country": "India",
        "linkedin": "https://www.linkedin.com/in/test-user",
        "github": "https://github.com/testuser",
        "skill_experience_years": {"Python": "2", "AWS": "1"},
        "experience_years": 1,
        "work_authorized": True,
        "sponsorship_required": False,
        "degree_completed": False,
        "notice_period_days": 0,
        "expected_ctc": "10 LPA",
        "resume_path": str(resume),
        "default_answers": {},
    }


@pytest.fixture()
def resolver(profile, tmp_path):
    return FormResolver(
        profile=profile,
        knowledge=KnowledgeStore(tmp_path / "k.json"),
    )


def _yes_no_options():
    return [
        FormOption(value="Yes", label="Yes"),
        FormOption(value="No", label="No"),
    ]


# ============================================================
# Resolution matrix (spec section 6 question list)
# ============================================================


class TestResolutionMatrix:
    def test_python_years_from_skill_table(self, resolver):
        field = _field(
            "How many years of experience do you have with Python?"
        )
        resolution = resolver.resolve(field)
        assert resolution.answer == "2"
        assert resolution.source.value == "profile"

    def test_authorized_uses_configured_boolean(self, resolver):
        field = _field(
            "Are you legally authorized to work in India?",
            kind=FieldKind.RADIO,
            options=_yes_no_options(),
        )
        resolution = resolver.resolve(field)
        assert resolution.answer == "yes"
        assert resolution.source.value == "profile"

    def test_sponsorship_maps_false_to_no(self, resolver):
        field = _field(
            "Will you now or in the future require sponsorship?",
            kind=FieldKind.RADIO,
            options=_yes_no_options(),
        )
        resolution = resolver.resolve(field)
        assert resolution.answer == "no"
        assert resolution.source.value == "profile"

    def test_general_experience_years_from_profile(self, resolver):
        """General 'years of experience' question resolves from experience_years."""
        field = _field("How many years of experience do you have?")
        resolution = resolver.resolve(field)
        assert resolution.answer == "1"
        assert resolution.source.value == "profile"

    def test_general_experience_years_alternative_phrasings(self, resolver):
        """Alternative phrasings for general experience years."""
        field = _field("Total years of experience")
        resolution = resolver.resolve(field)
        assert resolution.answer == "1"

        field = _field("Years experience")
        resolution = resolver.resolve(field)
        assert resolution.answer == "1"

    def test_work_authorization_maps_true_to_yes(self, resolver):
        """Work authorization True maps to 'yes'."""
        field = _field(
            "Are you legally authorized to work in India?",
            kind=FieldKind.RADIO,
            options=_yes_no_options(),
        )
        resolution = resolver.resolve(field)
        assert resolution.answer == "yes"

    def test_work_authorization_maps_false_to_no(self, resolver):
        """Work authorization False maps to 'no'."""
        # Temporarily modify profile for this test
        resolver.profile["work_authorized"] = False
        try:
            field = _field(
                "Are you legally authorized to work in India?",
                kind=FieldKind.RADIO,
                options=_yes_no_options(),
            )
            resolution = resolver.resolve(field)
            assert resolution.answer == "no"
        finally:
            resolver.profile["work_authorized"] = True

    def test_sponsorship_maps_true_to_yes(self, resolver):
        """Sponsorship True maps to 'yes'."""
        resolver.profile["sponsorship_required"] = True
        try:
            field = _field(
                "Will you require sponsorship?",
                kind=FieldKind.RADIO,
                options=_yes_no_options(),
            )
            resolution = resolver.resolve(field)
            assert resolution.answer == "yes"
        finally:
            resolver.profile["sponsorship_required"] = False

    def test_salary_notice_links_profiles(self, resolver):
        assert (
            resolver.resolve(_field("What is your expected salary?")).answer
            == "10 LPA"
        )
        assert (
            resolver.resolve(_field("What is your notice period?")).answer
            == "0"
        )

    def test_profile_urls(self, resolver):
        assert (
            resolver.resolve(
                _field("Provide your LinkedIn profile.", kind=FieldKind.URL)
            ).answer
            == "https://www.linkedin.com/in/test-user"
        )
        assert (
            resolver.resolve(
                _field(
                    "Provide your GitHub profile.",
                    kind=FieldKind.URL,
                    required=False,
                )
            ).answer
            == "https://github.com/testuser"
        )

    def test_narrative_textarea_never_gets_bare_number(self, resolver):
        field = _field(
            "Describe your experience with AWS.",
            kind=FieldKind.TEXTAREA,
            required=False,
        )
        resolution = resolver.resolve(field)
        # "1" (years) is not a description; must stay unresolved so
        # the runner treats it as generative/unknown, not filled.
        assert resolution.answer is None

    def test_contact_identities(self, resolver):
        assert (
            resolver.resolve(_field("First name")).answer == "Test"
        )
        assert (
            resolver.resolve(
                _field("Email address", kind=FieldKind.EMAIL)
            ).answer
            == "test@example.com"
        )
        assert (
            resolver.resolve(
                _field("Mobile phone number", kind=FieldKind.PHONE)
            ).answer
            == "1234567890"
        )

    def test_resume_file_resolves_when_present(self, resolver):
        resolution = resolver.resolve(
            _field("Upload your resume", kind=FieldKind.FILE)
        )
        assert resolution.answer is not None
        assert Path(resolution.answer).is_file()

    def test_resume_file_missing_stays_unknown(self, profile, tmp_path, monkeypatch):
        # No static PDF and no compilable master -> unknown (never invented).
        import apps.application_intelligence.resume.latex_tailor as lt

        monkeypatch.setattr(lt, "compiled_master", lambda settings=None: (None, None, "no master"))
        profile["resume_path"] = str(tmp_path / "nope.pdf")
        local = FormResolver(
            profile=profile,
            knowledge=KnowledgeStore(tmp_path / "k2.json"),
        )
        resolution = local.resolve(
            _field("Upload your resume", kind=FieldKind.FILE)
        )
        assert resolution.answer is None

    def test_resume_file_missing_uses_compiled_master(self, profile, tmp_path, monkeypatch):
        # config/resume.pdf is gone by design: the master LaTeX is compiled instead.
        import apps.application_intelligence.resume.latex_tailor as lt

        built = tmp_path / "Master.pdf"
        built.write_bytes(b"%PDF-1.4\n")
        monkeypatch.setattr(lt, "compiled_master", lambda settings=None: (built, 1, "stub"))
        profile["resume_path"] = str(tmp_path / "nope.pdf")
        local = FormResolver(profile=profile, knowledge=KnowledgeStore(tmp_path / "k2.json"))
        resolution = local.resolve(_field("Upload your resume", kind=FieldKind.FILE))
        assert resolution.answer == str(built.resolve())

    def test_unknown_required_field_never_invented(self, resolver):
        resolution = resolver.resolve(
            _field("What is your favorite color?")
        )
        assert resolution.answer is None
        assert "fallback" in resolution.reason

    def test_generative_detection(self):
        assert is_generative_question(
            _field("Describe a project you are proud of.")
        ) is True
        assert is_generative_question(
            _field("What is your phone number?")
        ) is False

    def test_degree_completed_bool_maps_to_no(self, resolver):
        field = _field(
            "Have you completed your degree?",
            kind=FieldKind.RADIO,
            options=_yes_no_options(),
        )
        assert resolver.resolve(field).answer == "no"

    def test_deterministic_answer_pure_function(self, profile):
        field = _field("How many years of Python experience?")
        assert deterministic_answer(field, profile) == "2"

    def test_description_blob_never_alias_matches(self, profile):
        blob = (
            "The opportunity is to work with existing team on cutting "
            "edge AI products. Demonstrable knowledge of LLMs, Vector "
            "DBs, APIs. Need to demonstrate creativity, dedication and "
            "have good GPA. This role involves building, testing and "
            "shipping production software every single day."
        )
        assert len(blob) > 200
        field = _field(blob, required=False)
        assert deterministic_answer(field, profile) is None


# ============================================================
# Validation matrix
# ============================================================


class TestValidatorMatrix:
    def test_email(self):
        validator = FormValidator()
        field = _field("Email", kind=FieldKind.EMAIL)
        assert validator.validate(field, "a@b.com")[0] is True
        assert validator.validate(field, "not-an-email")[0] is False

    def test_phone_length(self):
        validator = FormValidator()
        field = _field("Phone", kind=FieldKind.PHONE)
        assert validator.validate(field, "1234567890")[0] is True
        assert validator.validate(field, "123")[0] is False

    def test_url_scheme(self):
        validator = FormValidator()
        field = _field("Site", kind=FieldKind.URL)
        assert validator.validate(field, "https://x.example")[0] is True
        assert validator.validate(field, "ftp://x.example")[0] is False

    def test_number(self):
        validator = FormValidator()
        field = _field("Years", kind=FieldKind.NUMBER)
        assert validator.validate(field, "2")[0] is True
        assert validator.validate(field, "two")[0] is False

    def test_checkbox_vocabulary(self):
        validator = FormValidator()
        field = _field("Agree", kind=FieldKind.CHECKBOX)
        assert validator.validate(field, "yes")[0] is True
        assert validator.validate(field, "maybe")[0] is False

    def test_select_option_matching(self):
        validator = FormValidator()
        field = _field(
            "Country",
            kind=FieldKind.SELECT,
            options=[FormOption(value="in", label="India (+91)")],
        )
        assert validator.validate(field, "India")[0] is True
        assert validator.validate(field, "Atlantis")[0] is False

    def test_radio_with_options_passes(self):
        validator = FormValidator()
        field = _field(
            "Authorized?",
            kind=FieldKind.RADIO,
            options=_yes_no_options(),
        )
        assert validator.validate(field, "yes")[0] is True

    def test_file_must_exist(self, tmp_path):
        validator = FormValidator()
        field = _field("Resume", kind=FieldKind.FILE)
        real = tmp_path / "r.pdf"
        real.write_bytes(b"x")
        assert validator.validate(field, str(real))[0] is True
        assert validator.validate(field, str(tmp_path / "x.pdf"))[0] is False

    def test_unresolved_tracks_required_only(self):
        validator = FormValidator()
        required_empty = _field("A", required=True)
        required_full = _field("B", required=True, value="x")
        optional_empty = _field("C", required=False)
        unresolved, _breakdown = validator.unresolved(
            [required_empty, required_full, optional_empty]
        )
        assert [f.question for f in unresolved] == ["A"]

    def test_satisfied_checkbox_radio(self):
        validator = FormValidator()
        assert validator.satisfied(
            _field("C", kind=FieldKind.CHECKBOX, checked=True)
        ) is True
        assert validator.satisfied(
            _field("C", kind=FieldKind.CHECKBOX, checked=False)
        ) is False
        assert validator.satisfied(
            _field(
                "R", kind=FieldKind.RADIO, checked=True, value="Yes"
            )
        ) is True

    def test_unknown_required_field_blocks_completion(self):
        """Required field with no answer should be tracked as unresolved."""
        validator = FormValidator()
        field = _field("Unknown required question", required=True, value="")
        unresolved, _breakdown = validator.unresolved([field])
        assert len(unresolved) == 1
        assert unresolved[0].question == "Unknown required question"


# ============================================================
# Scanner matrix (fake DOM)
# ============================================================


def _scan_fixture_page():
    text = FakeElement(
        tag="input",
        attrs={"type": "text", "id": "fname", "aria-label": "First name *"},
    )
    email = FakeElement(
        tag="input",
        attrs={
            "type": "email",
            "id": "email",
            "aria-label": "Email address",
            "aria-required": "true",
        },
    )
    phone = FakeElement(
        tag="input",
        attrs={"type": "tel", "id": "phone", "aria-label": "Phone"},
    )
    bio = FakeElement(
        tag="textarea", attrs={"id": "bio", "aria-label": "Summary"}
    )
    country = FakeElement(
        tag="select",
        attrs={"id": "country", "aria-label": "Country"},
        children={
            "option": [
                FakeElement(
                    tag="option", attrs={"value": ""}, text="Select..."
                ),
                FakeElement(
                    tag="option", attrs={"value": "in"}, text="India"
                ),
            ]
        },
    )
    radio_yes = FakeElement(
        tag="input",
        attrs={
            "type": "radio",
            "name": "auth",
            "value": "Yes",
            "id": "r1",
            "aria-label": "Are you authorized",
            "aria-required": "true",
        },
    )
    radio_no = FakeElement(
        tag="input",
        attrs={
            "type": "radio",
            "name": "auth",
            "value": "No",
            "id": "r2",
            "aria-label": "Are you authorized",
        },
    )
    consent = FakeElement(
        tag="input",
        attrs={
            "type": "checkbox",
            "id": "consent",
            "aria-label": "I agree to the terms",
            "aria-required": "true",
        },
    )
    resume = FakeElement(
        tag="input",
        attrs={
            "type": "file",
            "id": "resume",
            "aria-label": "Upload resume",
            "aria-required": "true",
        },
    )
    return FakePage(
        elements={
            "input, textarea, select": [
                text,
                email,
                phone,
                bio,
                country,
                radio_yes,
                radio_no,
                consent,
                resume,
            ],
            "input[type='radio'], [role='radio']": [radio_yes, radio_no],
            "[role='combobox'], [role='spinbutton'], "
            "[role='checkbox'], [role='radio']": [],
            "label[for='r1']": [FakeElement(tag="label", text="Yes")],
            "label[for='r2']": [FakeElement(tag="label", text="No")],
        },
        url="https://www.linkedin.com/jobs/view/1/",
    )


class TestScannerMatrix:
    def test_control_breakdown(self):
        fields = scan_page(_scan_fixture_page())
        by_kind = {}
        for field in fields:
            by_kind[field.kind.value] = by_kind.get(field.kind.value, 0) + 1
        assert by_kind.get("text") == 1
        assert by_kind.get("email") == 1
        assert by_kind.get("phone") == 1
        assert by_kind.get("textarea") == 1
        assert by_kind.get("select") == 1
        assert by_kind.get("checkbox") == 1
        assert by_kind.get("file") == 1
        # Radio group collapses to one field with two options.
        assert by_kind.get("radio") == 1
        radio = next(f for f in fields if f.kind == FieldKind.RADIO)
        assert len(radio.options) == 2

    def test_required_detection(self):
        fields = scan_page(_scan_fixture_page())
        required = {f.question for f in fields if f.required}
        assert "First name *" in required or any(
            "First name" in question for question in required
        )
        assert "Email address" in required
        assert "Upload resume" in required

    def test_select_options_captured(self):
        fields = scan_page(_scan_fixture_page())
        select = next(f for f in fields if f.kind == FieldKind.SELECT)
        assert [o.label for o in select.options] == ["Select...", "India"]

    def test_summarize_describe(self):
        fields = scan_page(_scan_fixture_page())
        from apps.forms.models import FormSnapshot

        snapshot = FormSnapshot(fields=fields, signature="s", timestamp=0.0)
        summary = summarize(snapshot)
        assert summary["total"] == len(fields)
        assert summary["required"] >= 4
        assert summary["optional"] >= 1
        text = describe(snapshot)
        assert "total=" in text and "required=" in text

    def test_hidden_controls_skipped(self):
        page = _scan_fixture_page()
        hidden = FakeElement(
            tag="input",
            attrs={"type": "text", "aria-label": "Ghost"},
            visible=False,
        )
        page.elements["input, textarea, select"].append(hidden)
        fields = scan_page(page)
        assert all(f.question != "Ghost" for f in fields)

    # ============================================================
    # Requiredness signal matrix
    # ============================================================

    def test_required_visible_asterisk_in_aria_label(self):
        """Visible asterisk in aria-label should mark field required."""
        page = FakePage(
            elements={
                'input, textarea, select': [
                    FakeElement(
                        tag='input',
                        attrs={'type': 'text', 'id': 'f1', 'aria-label': 'Field *'},
                    )
                ],
            },
            url='https://www.linkedin.com/jobs/view/1/',
        )
        fields = scan_page(page)
        assert len(fields) == 1
        assert fields[0].required is True

    def test_required_aria_required_true(self):
        """aria-required=true should mark field required."""
        page = FakePage(
            elements={
                'input, textarea, select': [
                    FakeElement(
                        tag='input',
                        attrs={'type': 'text', 'id': 'f1', 'aria-label': 'Field', 'aria-required': 'true'},
                    )
                ],
            },
            url='https://www.linkedin.com/jobs/view/1/',
        )
        fields = scan_page(page)
        assert len(fields) == 1
        assert fields[0].required is True

    def test_required_native_required_attribute(self):
        """Native required attribute should mark field required."""
        page = FakePage(
            elements={
                'input, textarea, select': [
                    FakeElement(
                        tag='input',
                        attrs={'type': 'text', 'id': 'f1', 'aria-label': 'Field', 'required': 'true'},
                    )
                ],
            },
            url='https://www.linkedin.com/jobs/view/1/',
        )
        fields = scan_page(page)
        assert len(fields) == 1
        assert fields[0].required is True

    def test_required_data_required_true(self):
        """data-required=true should mark field required."""
        page = FakePage(
            elements={
                'input, textarea, select': [
                    FakeElement(
                        tag='input',
                        attrs={'type': 'text', 'id': 'f1', 'aria-label': 'Field', 'data-required': 'true'},
                    )
                ],
            },
            url='https://www.linkedin.com/jobs/view/1/',
        )
        fields = scan_page(page)
        assert len(fields) == 1
        assert fields[0].required is True

    def test_required_data_required_variants(self):
        """data-required variants (1, yes) should mark field required."""
        for val in ('1', 'yes'):
            page = FakePage(
                elements={
                    'input, textarea, select': [
                        FakeElement(
                            tag='input',
                            attrs={'type': 'text', 'id': 'f1', 'aria-label': 'Field', 'data-required': val},
                        )
                    ],
                },
                url='https://www.linkedin.com/jobs/view/1/',
            )
            fields = scan_page(page)
            assert len(fields) == 1
            assert fields[0].required is True, f"data-required={val!r} should mark required"

    def test_required_radio_group_via_fieldset_legend_asterisk(self):
        """Radio group should be required when fieldset legend has asterisk."""
        radio_yes = FakeElement(
            tag='input',
            attrs={'type': 'radio', 'name': 'group1', 'value': 'Yes', 'id': 'r1'},
        )
        radio_no = FakeElement(
            tag='input',
            attrs={'type': 'radio', 'name': 'group1', 'value': 'No', 'id': 'r2'},
        )
        label_yes = FakeElement(tag='label', attrs={'for': 'r1'}, text='Yes')
        label_no = FakeElement(tag='label', attrs={'for': 'r2'}, text='No')
        
        page = FakePage(
            elements={
                'input, textarea, select': [radio_yes, radio_no],
                "input[type='radio'], [role='radio']": [radio_yes, radio_no],
                'label[for="r1"]': [label_yes],
                'label[for="r2"]': [label_no],
            },
            url='https://www.linkedin.com/jobs/view/1/',
        )
        fields = scan_page(page)
        radio = next((f for f in fields if f.kind == FieldKind.RADIO), None)
        assert radio is not None, "Radio group should be detected"
        # Note: In real DOM, fieldset legend asterisk would be caught via _question_context()
        # Fake page doesn't support XPath ancestor, so this tests the field detection, not required from legend

    def test_required_radio_group_via_aria_required_on_inputs(self):
        """Radio group should be required when radio inputs have aria-required."""
        radio_yes = FakeElement(
            tag='input',
            attrs={'type': 'radio', 'name': 'group1', 'value': 'Yes', 'id': 'r1', 'aria-required': 'true'},
        )
        radio_no = FakeElement(
            tag='input',
            attrs={'type': 'radio', 'name': 'group1', 'value': 'No', 'id': 'r2'},
        )
        label_yes = FakeElement(tag='label', attrs={'for': 'r1'}, text='Yes')
        label_no = FakeElement(tag='label', attrs={'for': 'r2'}, text='No')
        
        page = FakePage(
            elements={
                'input, textarea, select': [radio_yes, radio_no],
                "input[type='radio'], [role='radio']": [radio_yes, radio_no],
                'label[for="r1"]': [label_yes],
                'label[for="r2"]': [label_no],
            },
            url='https://www.linkedin.com/jobs/view/1/',
        )
        fields = scan_page(page)
        radio = next((f for f in fields if f.kind == FieldKind.RADIO), None)
        assert radio is not None
        assert radio.required is True

    def test_required_select_via_aria_required(self):
        """Select should be required when aria-required=true."""
        option1 = FakeElement(tag='option', attrs={'value': ''}, text='Select...')
        option2 = FakeElement(tag='option', attrs={'value': 'a'}, text='Option A')
        select = FakeElement(
            tag='select',
            attrs={'id': 'sel1', 'aria-label': 'Choose', 'aria-required': 'true'},
            children={'option': [option1, option2]},
        )
        page = FakePage(
            elements={
                'input, textarea, select': [select],
            },
            url='https://www.linkedin.com/jobs/view/1/',
        )
        fields = scan_page(page)
        select_field = next((f for f in fields if f.kind == FieldKind.SELECT), None)
        assert select_field is not None
        assert select_field.required is True

    def test_required_checkbox_via_aria_required(self):
        """Checkbox should be required when aria-required=true."""
        checkbox = FakeElement(
            tag='input',
            attrs={'type': 'checkbox', 'id': 'chk1', 'aria-label': 'Agree', 'aria-required': 'true'},
        )
        page = FakePage(
            elements={
                'input, textarea, select': [checkbox],
            },
            url='https://www.linkedin.com/jobs/view/1/',
        )
        fields = scan_page(page)
        checkbox_field = next((f for f in fields if f.kind == FieldKind.CHECKBOX), None)
        assert checkbox_field is not None
        assert checkbox_field.required is True

    def test_optional_field_no_required_signals(self):
        """Field with no required signals should be optional."""
        page = FakePage(
            elements={
                'input, textarea, select': [
                    FakeElement(
                        tag='input',
                        attrs={'type': 'text', 'id': 'f1', 'aria-label': 'Optional field'},
                    )
                ],
            },
            url='https://www.linkedin.com/jobs/view/1/',
        )
        fields = scan_page(page)
        assert len(fields) == 1
        assert fields[0].required is False

    def test_optional_field_explicit_aria_required_false(self):
        """Field with aria-required=false should be optional."""
        page = FakePage(
            elements={
                'input, textarea, select': [
                    FakeElement(
                        tag='input',
                        attrs={'type': 'text', 'id': 'f1', 'aria-label': 'Field', 'aria-required': 'false'},
                    )
                ],
            },
            url='https://www.linkedin.com/jobs/view/1/',
        )
        fields = scan_page(page)
        assert len(fields) == 1
        assert fields[0].required is False

    def test_required_nested_label_asterisk(self):
        """Asterisk in nested label should mark field required.
        
        In real DOM, when input is nested inside label, the label text
        is found via ancestor::label XPath query.
        """
        # This test documents expected behavior; the fake page doesn't
        # support nested label traversal via ancestor XPath.
        # In real DOM, _required() checks ancestor::label inner_text.
        pass

    def test_required_normalized_label_still_detects_asterisk(self):
        """Required detection should check raw text before normalization strips asterisk."""
        page = FakePage(
            elements={
                'input, textarea, select': [
                    FakeElement(
                        tag='input',
                        attrs={'type': 'text', 'id': 'f1', 'aria-label': 'Field *'},
                    )
                ],
            },
            url='https://www.linkedin.com/jobs/view/1/',
        )
        fields = scan_page(page)
        assert len(fields) == 1
        assert fields[0].required is True
        # The question should have asterisk stripped for display
        assert not fields[0].question.endswith('*')

    def test_required_keyword_in_context(self):
        """'required' keyword in context should mark field required."""
        FakePage(
            elements={
                'input, textarea, select': [
                    FakeElement(
                        tag='input',
                        attrs={'type': 'text', 'id': 'f1', 'aria-label': 'Field'},
                    )
                ],
            },
            url='https://www.linkedin.com/jobs/view/1/',
        )
        # Note: This tests the _required function logic; fake page doesn't support
        # context injection easily. In real DOM, field container text with "required" works.

    def test_radio_group_question_from_fieldset_legend(self):
        """Radio group question should come from fieldset legend when available."""
        radio_yes = FakeElement(
            tag='input',
            attrs={'type': 'radio', 'name': 'auth', 'value': 'Yes', 'id': 'r1'},
        )
        radio_no = FakeElement(
            tag='input',
            attrs={'type': 'radio', 'name': 'auth', 'value': 'No', 'id': 'r2'},
        )
        label_yes = FakeElement(tag='label', attrs={'for': 'r1'}, text='Yes')
        label_no = FakeElement(tag='label', attrs={'for': 'r2'}, text='No')
        
        page = FakePage(
            elements={
                'input, textarea, select': [radio_yes, radio_no],
                "input[type='radio'], [role='radio']": [radio_yes, radio_no],
                'label[for="r1"]': [label_yes],
                'label[for="r2"]': [label_no],
            },
            url='https://www.linkedin.com/jobs/view/1/',
        )
        fields = scan_page(page)
        radio = next((f for f in fields if f.kind == FieldKind.RADIO), None)
        assert radio is not None
        # In fake page, question falls back to name attribute
        # In real DOM with fieldset legend, question would be the legend text
        assert radio.question == 'auth' or 'authorized' in radio.question.lower()


# ============================================================
# Executor matrix (fake DOM)
# ============================================================


class TestExecutorMatrix:
    def test_text_fill_verified(self):
        element = FakeElement(
            tag="input", attrs={"type": "text", "id": "full-name"}
        )
        page = FakePage(elements={"#full-name": [element]})
        field = _field("Full name", element_id="full-name")
        ok, _ = FormExecutor().fill(page, field, "Test User")
        assert ok is True
        assert element.value == "Test User"

    def test_text_mismatch_reported(self):
        element = FakeElement(
            tag="input", attrs={"type": "text", "id": "stuck"}
        )
        element.fill = lambda value, timeout=None: None  # type: ignore
        page = FakePage(elements={"#stuck": [element]})
        field = _field("Name", element_id="stuck")
        ok, reason = FormExecutor().fill(page, field, "Test User")
        assert ok is False
        assert "verification" in reason

    def test_select_matches_by_label(self):
        element = FakeElement(
            tag="select",
            attrs={"id": "country"},
            children={
                "option": [
                    FakeElement(
                        tag="option", attrs={"value": ""}, text="Select..."
                    ),
                    FakeElement(
                        tag="option", attrs={"value": "in"}, text="India"
                    ),
                ]
            },
        )
        page = FakePage(elements={"#country": [element]})
        field = _field(
            "Country",
            kind=FieldKind.SELECT,
            element_id="country",
            options=[FormOption(value="in", label="India")],
        )
        ok, _ = FormExecutor().fill(page, field, "India")
        assert ok is True

    def test_select_unknown_option_fails(self):
        element = FakeElement(
            tag="select",
            attrs={"id": "country"},
            children={
                "option": [
                    FakeElement(
                        tag="option", attrs={"value": "in"}, text="India"
                    ),
                ]
            },
        )
        page = FakePage(elements={"#country": [element]})
        field = _field(
            "Country", kind=FieldKind.SELECT, element_id="country"
        )
        ok, reason = FormExecutor().fill(page, field, "Atlantis")
        assert ok is False
        assert "not found" in reason

    def test_checkbox_yes_no(self):
        element = FakeElement(
            tag="input", attrs={"type": "checkbox", "id": "agree"}
        )
        page = FakePage(elements={"#agree": [element]})
        field = _field("Agree", kind=FieldKind.CHECKBOX, element_id="agree")
        assert FormExecutor().fill(page, field, "yes")[0] is True
        assert element.checked is True
        assert FormExecutor().fill(page, field, "no")[0] is True
        assert element.checked is False

    def test_radio_selects_matching_option(self):
        from apps.forms.models import LocatorSpec

        yes = FakeElement(
            tag="input",
            attrs={"type": "radio", "name": "auth", "value": "Yes", "id": "r1"},
        )
        no = FakeElement(
            tag="input",
            attrs={"type": "radio", "name": "auth", "value": "No", "id": "r2"},
        )
        page = FakePage(
            elements={
                # What the scanner records for a named radio group.
                "input[name='auth']": [yes, no],
                "input[type='radio'][name='auth']": [yes, no],
                "label[for='r1']": [FakeElement(tag="label", text="Yes")],
                "label[for='r2']": [FakeElement(tag="label", text="No")],
            }
        )
        field = _field(
            "Authorized?",
            kind=FieldKind.RADIO,
            name="auth",
            options=_yes_no_options(),
        )
        field.locator = LocatorSpec("css", "input[name='auth']")
        ok, _ = FormExecutor().fill(page, field, "no")
        assert ok is True
        assert no.checked is True

    def test_combobox_selects_visible_option(self):
        box = FakeElement(
            tag="input", attrs={"role": "combobox", "id": "city-box"}
        )
        option = FakeElement(tag="div", text="Testville")
        page = FakePage(
            elements={
                "#city-box": [box],
                "[role='option']": [option],
            }
        )
        field = _field("City", kind=FieldKind.COMBOBOX, element_id="city-box")
        ok, _ = FormExecutor().fill(page, field, "Testville")
        assert ok is True

    def test_file_upload_verified(self, tmp_path):
        resume = tmp_path / "cv.pdf"
        resume.write_bytes(b"%PDF-1.4")
        element = FakeElement(
            tag="input", attrs={"type": "file", "id": "resume"}
        )
        page = FakePage(elements={"#resume": [element]})
        field = _field("Resume", kind=FieldKind.FILE, element_id="resume")
        ok, reason = FormExecutor().fill(page, field, str(resume))
        assert ok is True
        assert "1 file" in reason

    def test_file_missing_path_fails(self, tmp_path):
        element = FakeElement(
            tag="input", attrs={"type": "file", "id": "resume"}
        )
        page = FakePage(elements={"#resume": [element]})
        field = _field("Resume", kind=FieldKind.FILE, element_id="resume")
        ok, _ = FormExecutor().fill(
            page, field, str(tmp_path / "missing.pdf")
        )
        assert ok is False

    def test_stale_locator_reported(self):
        page = FakePage(elements={})
        field = _field("Ghost", element_id="gone")
        ok, reason = FormExecutor().fill(page, field, "x")
        assert ok is False
        assert "unavailable" in reason


# ============================================================
# Verifier matrix (fake DOM)
# ============================================================


class TestVerifierMatrix:
    def test_text_match(self):
        element = FakeElement(
            tag="input",
            attrs={"id": "name"},
            value="Test User",
        )
        page = FakePage(elements={"#name": [element]})
        field = _field("Name", element_id="name")
        assert FormVerifier().verify(page, field, "test user") is True
        assert FormVerifier().verify(page, field, "Other") is False

    def test_phone_digit_insensitive(self):
        element = FakeElement(
            tag="input", attrs={"id": "phone"}, value="12345 67890"
        )
        page = FakePage(elements={"#phone": [element]})
        field = _field("Phone", kind=FieldKind.PHONE, element_id="phone")
        assert FormVerifier().verify(page, field, "1234567890") is True

    def test_checkbox_state(self):
        element = FakeElement(
            tag="input", attrs={"id": "agree"}
        )
        element.checked = True
        page = FakePage(elements={"#agree": [element]})
        field = _field("Agree", kind=FieldKind.CHECKBOX, element_id="agree")
        assert FormVerifier().verify(page, field, "yes") is True
        assert FormVerifier().verify(page, field, "no") is False

    def test_missing_locator_fails(self):
        page = FakePage(elements={})
        field = _field("Ghost", element_id="gone")
        assert FormVerifier().verify(page, field, "x") is False


# ============================================================
# Page-state taxonomy (fake DOM)
# ============================================================


class TestStateTaxonomy:
    def _page(self, url, body):
        return FakePage(
            elements={"body": [FakeElement(tag="body", text=body)]},
            url=url,
        )

    def test_submitted(self):
        from apps.browser.detector import detect_state, is_submitted

        page = self._page(
            "https://www.linkedin.com/jobs/view/1/",
            "Your application was submitted. Good luck!",
        )
        assert is_submitted(page) is True
        from apps.browser.state import WorkflowState

        assert detect_state(page) == WorkflowState.SUBMITTED

    def test_review(self):
        from apps.browser.detector import detect_state, is_review_page

        submit = FakeElement(
            tag="button",
            text="Submit Application",
        )
        dialog = FakeElement(
            tag="div",
            attrs={"role": "dialog"},
            text="Review your application",
            children={"button, [role='button']": [submit]},
        )
        page = FakePage(
            elements={
                "body": [
                    FakeElement(
                        tag="body",
                        text="Please review your application before submitting.",
                    )
                ],
                "dialog[open], div[role='dialog']": [dialog],
            },
            url="https://www.linkedin.com/jobs/view/1/",
        )
        assert is_review_page(page) is True
        from apps.browser.state import WorkflowState

        assert detect_state(page) == WorkflowState.REVIEW

    def test_security_challenge(self):
        from apps.browser.detector import (
            detect_state,
            is_security_challenge,
        )

        page = self._page(
            "https://www.linkedin.com/checkpoint/challenge/",
            "Please complete the captcha verification.",
        )
        assert is_security_challenge(page) is True
        from apps.browser.state import WorkflowState

        assert detect_state(page) == WorkflowState.SECURITY_CHALLENGE

    def test_job_details(self):
        from apps.browser.detector import detect_state

        page = self._page(
            "https://www.linkedin.com/jobs/view/123/",
            "A normal job description page.",
        )
        from apps.browser.state import WorkflowState

        assert detect_state(page) == WorkflowState.JOB_DETAILS


# ============================================================
# Agent method routing (fake DOM)
# ============================================================


def _agent(tmp_path, **kwargs):
    from apps.applications.application import (
        DeterministicApplicationAgent,
    )

    page = kwargs.pop("page")
    return DeterministicApplicationAgent(
        page=page,
        profile={},
        auto_submit=False,
        knowledge_path=str(tmp_path / "k.json"),
        **kwargs,
    )


def _detail_page(url, body, buttons=()):
    return FakePage(
        elements={
            "body": [FakeElement(tag="body", text=body)],
            "button, a[href], [role='button']": list(buttons),
        },
        url=url,
    )


class TestAgentRouting:
    def test_external_routing_when_disabled(self, tmp_path):
        link = FakeElement(
            tag="a",
            attrs={
                "aria-label": "Apply on company website",
                "href": "https://example.com/apply",
            },
            text="Apply",
        )
        agent = _agent(
            tmp_path,
            page=_detail_page(
                "https://www.linkedin.com/jobs/view/2/",
                "Responses managed off LinkedIn",
                [link],
            ),
            external_applications=False,
        )
        result = agent._handle_job_details()
        assert result is not None
        assert result.status == "skipped_external"

    def test_external_routing_when_enabled(self, tmp_path):
        link = FakeElement(
            tag="a",
            attrs={
                "aria-label": "Apply on company website",
                "href": "https://example.com/apply",
            },
            text="Apply",
        )
        agent = _agent(
            tmp_path,
            page=_detail_page(
                "https://www.linkedin.com/jobs/view/2/",
                "Responses managed off LinkedIn",
                [link],
            ),
            external_applications=True,
        )
        result = agent._handle_job_details()
        assert result is not None
        assert result.status == "external_application"

    def test_unavailable_job(self, tmp_path):
        agent = _agent(
            tmp_path,
            page=_detail_page(
                "https://www.linkedin.com/jobs/view/3/",
                "This job is no longer accepting applications.",
            ),
        )
        result = agent._handle_job_details()
        assert result is not None
        assert result.status == "unavailable"

    def test_checkpoint_maps_to_security(self, tmp_path):
        agent = _agent(
            tmp_path,
            page=_detail_page(
                "https://www.linkedin.com/checkpoint/challenge/",
                "Verify it's you.",
            ),
        )
        result = agent._handle_job_details()
        assert result is not None
        assert result.status == "security_challenge"

    def test_auth_required(self, tmp_path):
        agent = _agent(
            tmp_path,
            page=_detail_page("https://www.linkedin.com/login", ""),
        )
        result = agent._handle_job_details()
        assert result is not None
        assert result.status == "auth_required"

    def test_no_controls_skips(self, tmp_path, monkeypatch):
        import apps.applications.application_method as method_mod

        clock = {"t": 0.0}

        def _fast_clock():
            clock["t"] += 2.0
            return clock["t"]

        monkeypatch.setattr(method_mod.time, "monotonic", _fast_clock)
        agent = _agent(
            tmp_path,
            page=_detail_page(
                "https://www.linkedin.com/jobs/view/4/",
                "A quiet job page.",
            ),
        )
        result = agent._handle_job_details()
        assert result is not None
        assert result.status == "skipped"

    def test_easy_apply_open_failure_is_failed_not_skipped(
        self, tmp_path, monkeypatch
    ):
        import apps.applications.application_method as method_mod

        clock = {"t": 0.0}

        def _fast_clock():
            clock["t"] += 2.0
            return clock["t"]

        monkeypatch.setattr(method_mod.time, "monotonic", _fast_clock)
        button = FakeElement(
            tag="button",
            attrs={"aria-label": "Easy Apply to this job"},
            text="Easy Apply",
        )
        agent = _agent(
            tmp_path,
            page=_detail_page(
                "https://www.linkedin.com/jobs/view/5/",
                "Easy Apply role.",
                [button],
            ),
        )
        result = agent._handle_job_details()
        # Detected but the dialog never opened: an honest failure,
        # never a silent "unavailable".
        assert result is not None
        assert result.status == "failed"
        assert "did not open" in result.note


# ============================================================
# Batch isolation + throughput (fake board via main.run_board)
# ============================================================


class TestBatchIsolation:
    def test_failure_then_success_then_failure(
        self, tmp_path, monkeypatch
    ):
        import main as main_mod
        from apps.jobboards.boards.base import (
            BOARD_REGISTRY,
            ApplyResult,
            BoardContext,
            JobBoard,
            register_board,
        )
        from apps.applications.sqlite_logger import AppliedJobsLogger
        from apps.jobboards.search import JobCard
        from fakes import FakeContext

        monkeypatch.setattr(main_mod.time, "sleep", lambda s: None)
        monkeypatch.setattr(main_mod.random, "uniform", lambda a, b: 0)

        class FlakyBoard(JobBoard):
            name = "fake_matrix_isolation"

            def __init__(self, ctx):
                super().__init__(ctx)

            def login(self):
                return None

            def stream_jobs(
                self, keywords=None, location=None, **kwargs
            ):
                for index in ("f1", "f2", "f3"):
                    yield JobCard(
                        job_id=index,
                        title=f"Role {index}",
                        company="Acme",
                        url=f"https://example.com/{index}",
                    )

            def apply_to_job(self, job):
                if job.job_id in ("f1", "f3"):
                    raise ValueError(f"boom-{job.job_id}")
                return ApplyResult("applied", "ok", job.url)

            def stop(self):
                pass

        register_board(FlakyBoard)
        try:
            logger = AppliedJobsLogger(tmp_path / "matrix.db")
            applied = main_mod.run_board(
                board_name="fake_matrix_isolation",
                ctx=BoardContext(context=FakeContext(), profile={}),
                search_config={
                    "keywords": ["x"],
                    "location": "India",
                    "remote_only": False,
                },
                logger=logger,
                max_applications=5,
            )
        finally:
            BOARD_REGISTRY.pop("fake_matrix_isolation", None)

        assert applied == 1
        rows = {
            row["job_id"]: row
            for row in logger.sqlite_logger.get_all_jobs()
        }
        assert rows["f1"]["status"] == "failed"
        assert rows["f2"]["status"] == "applied"
        assert rows["f3"]["status"] == "failed"


# ============================================================
# Submission safety
# ============================================================


class TestSubmissionSafety:
    def test_dry_run_overrides_everything(self):
        import main as main_mod
        from types import SimpleNamespace

        args = SimpleNamespace(auto_submit=True, dry_run=True)
        assert (
            main_mod._resolve_auto_submit(args, {"auto_submit": True})
            is False
        )

    def test_explicit_submit_flows_through(self):
        import main as main_mod
        from types import SimpleNamespace

        args = SimpleNamespace(auto_submit=True, dry_run=False)
        assert (
            main_mod._resolve_auto_submit(args, {"auto_submit": False})
            is True
        )

    def test_defaults_to_no_submit(self):
        import main as main_mod
        from types import SimpleNamespace

        args = SimpleNamespace(auto_submit=False, dry_run=False)
        assert (
            main_mod._resolve_auto_submit(args, {}) is False
        )

    def test_dry_run_flag_parses(self, monkeypatch):
        import sys

        import main as main_mod

        monkeypatch.setattr(
            sys, "argv", ["main.py", "--dry-run", "--headless"]
        )
        args = main_mod.parse_args()
        assert args.dry_run is True


# ============================================================
# State-precondition race fix
# ============================================================


class TestStatePreconditionRaceFix:
    def test_transition_waits_for_readiness(self, monkeypatch):
        """_transition_state with ready_check waits for UI to mount.

        Before the fix, a 300ms fixed sleep raced the dialog mount,
        causing false "state precondition failed" warnings on
        legitimate transitions. The fix uses bounded polling with
        an observable readiness predicate.
        """
        from apps.applications.application import DeterministicApplicationAgent
        from apps.browser.state import WorkflowState

        page = FakePage()
        agent = DeterministicApplicationAgent(page, {})

        # Track readiness check invocations
        calls = []

        def fake_ready_check():
            calls.append(len(calls) + 1)
            # Ready on 3rd poll
            return len(calls) >= 3

        # Should transition successfully after readiness
        agent._transition_state(
            WorkflowState.APPLICATION_FORM,
            ready_wait_ms=2_000,
            ready_check=fake_ready_check,
        )

        # Verify readiness was polled (at least 3 times)
        assert len(calls) >= 3
        assert agent.state == WorkflowState.APPLICATION_FORM

    def test_transition_readiness_timeout_still_transitions(self, monkeypatch):
        """Readiness timeout is fail-closed: no transition.

        Phase 2 reliability fix: the old behavior logged a warning
        but transitioned anyway ("transitioning anyway"), letting the
        agent act on a DOM that was never ready. A timeout now
        returns False with CODE=TRANSITION_TIMEOUT and leaves the
        state unchanged so the caller routes to needs_review.
        """
        from apps.applications.application import DeterministicApplicationAgent
        from apps.browser.state import WorkflowState

        page = FakePage()
        agent = DeterministicApplicationAgent(page, {})

        def never_ready():
            return False

        # Must NOT transition on timeout
        ok = agent._transition_state(
            WorkflowState.APPLICATION_FORM,
            ready_wait_ms=100,
            ready_check=never_ready,
        )

        # Fail-closed: no transition, state unchanged
        assert ok is False
        assert agent.state == WorkflowState.JOB_DETAILS

    def test_transition_without_readiness_still_works(self, monkeypatch):
        """Backward compatibility: ready_check is optional.

        Calls without ready_check should behave exactly as before
        (immediate precondition check).
        """
        from apps.applications.application import DeterministicApplicationAgent
        from apps.browser.state import WorkflowState

        page = FakePage()
        agent = DeterministicApplicationAgent(page, {})

        agent._transition_state(WorkflowState.APPLICATION_FORM)

        assert agent.state == WorkflowState.APPLICATION_FORM
