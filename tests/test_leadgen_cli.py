"""CLI behaviour of the leadgen management commands."""

from __future__ import annotations

import json

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.leadgen.models import (
    Contact,
    DiscoveryLedgerEntry,
    ReviewItem,
    SearchQueryRecord,
)

from leadgen_factories import make_company, make_contact


CONFIG_YAML = """version: 1
company_size:
  min_employees: 50
  max_employees: 5000
geography:
  countries: [Germany, India, United Kingdom]
personas:
  - tier_a_direct_technical_hiring
  - tier_b_technical_recruitment
sources:
  - name: csv_import
    type: csv_import
    enabled: true
    bulk_extraction_allowed: false
    permission_basis: user_provided_export
"""


@pytest.fixture()
def config_file(tmp_path):
    path = tmp_path / "leadgen.yaml"
    path.write_text(CONFIG_YAML, encoding="utf-8")
    return path


@pytest.fixture()
def contacts_csv(tmp_path):
    path = tmp_path / "contacts.csv"
    path.write_text(
        "First Name,Last Name,Title,Current Company,Profile URL,Country,Company Size\n"
        "Ada,Lovelace,Engineering Manager,Analytical Engines,"
        "https://www.linkedin.com/in/ada-lovelace,United Kingdom,51-200\n"
        "Grace,Hopper,Technical Recruiter,Compilers Inc,"
        "https://www.linkedin.com/in/grace-hopper,United States,201-500\n",
        encoding="utf-8",
    )
    return path


def test_hyphenated_command_names_are_accepted():
    import manage

    assert manage.normalize_argv(["manage.py", "configure-sources"]) == [
        "manage.py",
        "configure_sources",
    ]
    assert manage.normalize_argv(["manage.py", "export-contacts", "--json"]) == [
        "manage.py",
        "export_contacts",
        "--json",
    ]
    # An unknown command is passed through untouched.
    assert manage.normalize_argv(["manage.py", "not-a-command"]) == [
        "manage.py",
        "not-a-command",
    ]


@pytest.mark.django_db
def test_configure_sources_lists_configured_sources(config_file, capsys):
    call_command("configure_sources", "list", config=str(config_file))
    output = capsys.readouterr().out
    assert "csv_import" in output
    assert "bulk_extraction=no" in output


def test_configure_sources_adds_a_source(config_file, capsys):
    call_command(
        "configure_sources",
        "add",
        config=str(config_file),
        name="licensed_api",
        type="licensed_api",
        permission_basis="licensed_provider",
        token_env="LEADGEN_LICENSED_API_TOKEN",
    )
    text = config_file.read_text(encoding="utf-8")
    assert "licensed_api" in text
    assert "LEADGEN_LICENSED_API_TOKEN" in text
    # A credential must never be written into the configuration file.
    assert "Bearer" not in text


def test_configure_sources_rejects_an_unknown_type(config_file):
    with pytest.raises(CommandError):
        call_command(
            "configure_sources", "add", config=str(config_file), name="x", type="nope"
        )


@pytest.mark.django_db
def test_generate_search_plan_persists_the_registry(config_file):
    call_command(
        "generate_search_plan",
        config=str(config_file),
        source="linkedin_export",
        dialect="linkedin",
    )
    assert SearchQueryRecord.objects.count() > 0
    record = SearchQueryRecord.objects.first()
    assert record.persona
    assert record.country
    assert record.filters


@pytest.mark.django_db
def test_generate_search_plan_dry_run_writes_nothing(config_file):
    call_command("generate_search_plan", config=str(config_file), dry_run=True)
    assert SearchQueryRecord.objects.count() == 0


@pytest.mark.django_db
def test_import_contacts_from_a_csv(config_file, contacts_csv):
    call_command(
        "import_contacts",
        config=str(config_file),
        source="csv_import",
        file=str(contacts_csv),
    )
    assert Contact.objects.count() == 2
    assert DiscoveryLedgerEntry.objects.count() == 1


@pytest.mark.django_db
def test_import_contacts_dry_run_writes_nothing(config_file, contacts_csv):
    call_command(
        "import_contacts",
        config=str(config_file),
        source="csv_import",
        file=str(contacts_csv),
        dry_run=True,
    )
    assert Contact.objects.count() == 0


def test_import_contacts_requires_a_file(config_file):
    with pytest.raises(CommandError):
        call_command("import_contacts", config=str(config_file), source="csv_import")


def test_import_contacts_rejects_an_unknown_source(config_file, contacts_csv):
    with pytest.raises(CommandError):
        call_command(
            "import_contacts",
            config=str(config_file),
            source="nope",
            file=str(contacts_csv),
        )


@pytest.mark.django_db
def test_validate_deduplicate_and_score_commands(config_file):
    company = make_company()
    make_contact(company=company, source_record_id="a")
    call_command("validate_contacts", config=str(config_file))
    call_command("deduplicate_contacts")
    call_command("score_contacts", config=str(config_file))
    contact = Contact.objects.get()
    assert contact.lead_score > 0


@pytest.mark.django_db
def test_show_discovery_report(config_file, capsys):
    company = make_company()
    make_contact(company=company)
    call_command("show_discovery_report", config=str(config_file))
    output = capsys.readouterr().out
    assert "discovery report" in output
    assert "eligible=" in output


@pytest.mark.django_db
def test_show_discovery_report_json(config_file, capsys):
    call_command("show_discovery_report", config=str(config_file), json=True)
    payload = json.loads(capsys.readouterr().out)
    assert "quality" in payload
    assert "coverage" in payload


@pytest.mark.django_db
def test_export_contacts_command(config_file, tmp_path):
    company = make_company()
    make_contact(company=company)
    call_command(
        "export_contacts",
        config=str(config_file),
        output_dir=str(tmp_path),
        companies=True,
        report=True,
    )
    assert (tmp_path / "contacts.csv").exists()
    assert (tmp_path / "contacts.xlsx").exists()
    assert (tmp_path / "companies.csv").exists()
    assert (tmp_path / "discovery_report.json").exists()


@pytest.mark.django_db
def test_export_contacts_dry_run_writes_nothing(config_file, tmp_path):
    company = make_company()
    make_contact(company=company)
    call_command(
        "export_contacts", config=str(config_file), output_dir=str(tmp_path), dry_run=True
    )
    assert not (tmp_path / "contacts.csv").exists()


@pytest.mark.django_db
def test_export_review_queue_command(config_file, tmp_path):
    ReviewItem.objects.create(
        subject_type="contact", subject_id="abc", reason="company_size_unknown"
    )
    call_command(
        "export_review_queue", config=str(config_file), output_dir=str(tmp_path)
    )
    assert (tmp_path / "review_queue.csv").exists()


@pytest.mark.django_db
def test_export_contacts_respects_filters(config_file, tmp_path):
    company = make_company()
    make_contact(company=company, source_record_id="a", country="Germany")
    make_contact(
        company=company,
        source_record_id="b",
        country="India",
        profile_url="https://www.linkedin.com/in/second",
    )
    call_command(
        "export_contacts",
        config=str(config_file),
        output_dir=str(tmp_path),
        country="Germany",
        no_xlsx=True,
    )
    text = (tmp_path / "contacts.csv").read_text(encoding="utf-8-sig")
    assert "Germany" in text
    assert "India" not in text


@pytest.mark.django_db
def test_prepare_outreach_command(config_file, tmp_path):
    company = make_company()
    make_contact(company=company)
    call_command("prepare_outreach", output_dir=str(tmp_path), limit=5)
    payload = json.loads((tmp_path / "outreach_drafts.json").read_text(encoding="utf-8"))
    assert len(payload) == 1
    assert "body" in payload[0]


# -- source capability check ------------------------------------------------


CONFIG_WITH_WEB_DISCOVERY = """version: 1
sources:
  - name: web_discovery
    type: web_discovery
    enabled: true
    bulk_extraction_allowed: true
    permission_basis: public_web
    index: duckduckgo_html
    index_url: https://html.duckduckgo.com/html/
"""


@pytest.fixture()
def web_config_file(tmp_path):
    path = tmp_path / "leadgen-web.yaml"
    path.write_text(CONFIG_WITH_WEB_DISCOVERY, encoding="utf-8")
    return path


def test_check_sources_reports_a_broken_source_type(tmp_path, capsys):
    from django.core.management.base import CommandError

    path = tmp_path / "leadgen-broken.yaml"
    path.write_text(
        "version: 1\nsources:\n"
        "  - name: broken\n    type: does_not_exist\n    enabled: true\n"
        "    bulk_extraction_allowed: true\n",
        encoding="utf-8",
    )
    with pytest.raises(CommandError):
        call_command("check_sources", config=str(path))
    output = capsys.readouterr().out
    assert "MISCONFIGURED" in output


def test_check_sources_reports_a_disabled_source(tmp_path, capsys):
    path = tmp_path / "leadgen-disabled.yaml"
    path.write_text(
        "version: 1\nsources:\n"
        "  - name: web_discovery\n    type: web_discovery\n    enabled: false\n"
        "    bulk_extraction_allowed: true\n",
        encoding="utf-8",
    )
    call_command("check_sources", config=str(path))
    output = capsys.readouterr().out
    assert "DISABLED" in output


def test_check_sources_succeeds_with_a_working_source(web_config_file, capsys):
    call_command("check_sources", config=str(web_config_file), offline=True)
    output = capsys.readouterr().out
    assert "web_discovery" in output
    assert "OK" in output


def test_check_sources_accepts_the_json_output(web_config_file):
    call_command("check_sources", config=str(web_config_file), offline=True, json=True)


def test_a_manual_source_is_not_a_failure(config_file):
    call_command("check_sources", config=str(config_file))


# -- the eligible-only export default ---------------------------------------


@pytest.mark.django_db
def test_the_primary_export_contains_only_eligible_contacts(config_file, tmp_path):
    company = make_company()
    make_contact(company=company, source_record_id="a")
    make_contact(company=company, source_record_id="b", exact=9000)
    call_command(
        "export_contacts",
        config=str(config_file),
        output_dir=str(tmp_path),
        no_xlsx=True,
    )
    text = (tmp_path / "contacts.csv").read_text(encoding="utf-8-sig")
    assert "Ada Lovelace" in text
    assert text.count("\n") == 2  # header + one eligible row


@pytest.mark.django_db
def test_the_candidate_export_holds_the_ineligible_rows(config_file, tmp_path):
    company = make_company()
    make_contact(company=company, source_record_id="a")
    make_contact(company=company, source_record_id="b", exact=9000)
    call_command(
        "export_contacts",
        config=str(config_file),
        output_dir=str(tmp_path),
        no_xlsx=True,
        candidates=True,
    )
    text = (tmp_path / "candidates.csv").read_text(encoding="utf-8-sig")
    assert text.count("\n") == 2  # header + one candidate


@pytest.mark.django_db
def test_the_review_queue_export_is_written(config_file, tmp_path):
    ReviewItem.objects.create(
        subject_type="contact", subject_id="abc", reason="company_size_unknown"
    )
    call_command(
        "export_contacts",
        config=str(config_file),
        output_dir=str(tmp_path),
        no_xlsx=True,
        review_queue=True,
    )
    assert (tmp_path / "review_queue.csv").exists()
