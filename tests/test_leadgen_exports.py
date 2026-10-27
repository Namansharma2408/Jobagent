"""Exports: CSV, XLSX, filters, unicode and formula-injection safety."""

from __future__ import annotations

import csv
import json

import pytest

from apps.leadgen.exports import (
    build_discovery_report,
    export_companies_csv,
    export_contacts_csv,
    export_contacts_xlsx,
    export_review_queue_csv,
    filter_contacts,
    sanitize_cell,
    verify_export_files,
    write_discovery_report,
)
from apps.leadgen.models import Contact, ReviewItem

from leadgen_factories import make_company, make_contact


@pytest.mark.django_db
def test_contacts_csv_is_written_with_a_header(tmp_path):
    company = make_company()
    make_contact(company=company)
    path, count = export_contacts_csv(Contact.objects.all(), tmp_path / "contacts.csv")
    assert count == 1
    assert path.exists()
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle))
    assert rows[0][0] == "Full Name"
    assert rows[1][0] == "Ada Lovelace"


@pytest.mark.django_db
def test_export_of_zero_contacts_still_writes_a_header(tmp_path):
    path, count = export_contacts_csv(Contact.objects.all(), tmp_path / "contacts.csv")
    assert count == 0
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle))
    assert len(rows) == 1
    assert rows[0][0] == "Full Name"


@pytest.mark.django_db
def test_xlsx_export_has_frozen_header_and_filters(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    company = make_company()
    make_contact(company=company)
    path, count = export_contacts_xlsx(Contact.objects.all(), tmp_path / "contacts.xlsx")
    assert count == 1
    workbook = openpyxl.load_workbook(path)
    sheet = workbook["contacts"]
    assert sheet.freeze_panes == "A2"
    assert sheet.auto_filter.ref is not None
    assert sheet.cell(row=1, column=1).value == "Full Name"


@pytest.mark.django_db
def test_unicode_names_survive_both_exports(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    company = make_company()
    make_contact(company=company, full_name="José Ángel-García", city="São Paulo")
    csv_path, _ = export_contacts_csv(Contact.objects.all(), tmp_path / "contacts.csv")
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle))
    assert rows[1][0] == "José Ángel-García"

    xlsx_path, _ = export_contacts_xlsx(Contact.objects.all(), tmp_path / "contacts.xlsx")
    workbook = openpyxl.load_workbook(xlsx_path)
    sheet = workbook["contacts"]
    assert sheet.cell(row=2, column=1).value == "José Ángel-García"


def test_formula_injection_is_neutralised():
    assert sanitize_cell("=cmd|' /C calc'!A1").startswith("'=")
    assert sanitize_cell("+1").startswith("'+")
    assert sanitize_cell("-1").startswith("'-")
    assert sanitize_cell("@SUM(A1)").startswith("'@")
    assert sanitize_cell("\tcmd").startswith("'\t")
    assert sanitize_cell("normal value") == "normal value"


@pytest.mark.django_db
def test_formula_injection_is_neutralised_in_the_file(tmp_path):
    company = make_company()
    make_contact(company=company, notes="=HYPERLINK(\"http://evil.example\",\"x\")")
    path, _ = export_contacts_csv(Contact.objects.all(), tmp_path / "contacts.csv")
    text = path.read_text(encoding="utf-8-sig")
    assert "'=HYPERLINK" in text
    assert "\n=HYPERLINK" not in text


@pytest.mark.django_db
def test_opt_out_records_are_excluded_from_exports(tmp_path):
    company = make_company()
    make_contact(company=company, source_record_id="a")
    make_contact(company=company, source_record_id="b", opt_out=True)
    make_contact(company=company, source_record_id="c", do_not_contact=True)
    path, count = export_contacts_csv(
        filter_contacts(Contact.objects.all()), tmp_path / "contacts.csv"
    )
    assert count == 1
    path, count = export_contacts_csv(
        filter_contacts(Contact.objects.all(), include_suppressed=True),
        tmp_path / "contacts-all.csv",
    )
    assert count == 3


@pytest.mark.django_db
def test_export_filters(tmp_path):
    company = make_company()
    make_contact(
        company=company,
        source_record_id="a",
        country="Germany",
        region="Europe",
        persona="tier_a_direct_technical_hiring",
        lead_score=80.0,
    )
    make_contact(
        company=company,
        source_record_id="b",
        country="India",
        region="Asia-Pacific",
        persona="tier_b_technical_recruitment",
        lead_score=40.0,
    )
    assert filter_contacts(Contact.objects.all(), country="Germany").count() == 1
    assert filter_contacts(Contact.objects.all(), region="Asia-Pacific").count() == 1
    assert (
        filter_contacts(
            Contact.objects.all(), persona="tier_b_technical_recruitment"
        ).count()
        == 1
    )
    assert filter_contacts(Contact.objects.all(), min_lead_score=70).count() == 1
    assert (
        filter_contacts(
            Contact.objects.all(), verification_status="verified"
        ).count()
        == 2
    )
    assert (
        filter_contacts(Contact.objects.all(), outreach_status="not_reviewed").count()
        == 2
    )


@pytest.mark.django_db
def test_companies_csv_has_unique_companies(tmp_path):
    company = make_company()
    make_contact(company=company)
    path, count = export_companies_csv(
        company.__class__.objects.all(), tmp_path / "companies.csv"
    )
    assert count == 1
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle))
    assert rows[0][0] == "Company"
    assert rows[1][0] == "Analytical Engines"


@pytest.mark.django_db
def test_review_queue_csv(tmp_path):
    ReviewItem.objects.create(
        subject_type="contact", subject_id="abc", reason="company_size_unknown"
    )
    path, count = export_review_queue_csv(ReviewItem.objects.all(), tmp_path / "review.csv")
    assert count == 1
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.reader(handle))
    assert rows[1][1] == "abc"


@pytest.mark.django_db
def test_discovery_report_distinguishes_the_record_states(tmp_path):
    company = make_company()
    make_contact(company=company, source_record_id="a", verification_status="verified")
    make_contact(
        company=company,
        source_record_id="b",
        verification_status="needs_review",
        exact=None,
    )
    make_contact(
        company=company,
        source_record_id="c",
        verification_status="rejected",
        exact=9000,
    )
    report = build_discovery_report()
    quality = report["quality"]
    assert quality["contacts_total"] == 3
    assert quality["verified"] == 1
    assert quality["needs_review"] == 1
    assert quality["rejected"] == 1
    assert report["target"]["meets_minimum"] is False

    path = write_discovery_report(tmp_path / "discovery_report.json", report)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["quality"]["contacts_total"] == 3
    assert "coverage" in data


@pytest.mark.django_db
def test_ten_thousand_contacts_can_be_exported(tmp_path):
    from django.utils import timezone

    company = make_company()
    contacts = [
        Contact(
            full_name=f"Person {index}",
            normalized_name=f"person {index}",
            current_job_title="Engineering Manager",
            persona_category="tier_a_direct_technical_hiring",
            company=company,
            current_company_name=company.name,
            employee_count_exact=200,
            industry="Software & SaaS",
            contact_country="Germany",
            contact_region="Europe",
            linkedin_profile_url=f"https://www.linkedin.com/in/person-{index}",
            source_name="csv_import",
            source_record_id=f"r{index}",
            last_verified_at=timezone.now(),
        )
        for index in range(10000)
    ]
    Contact.objects.bulk_create(contacts, batch_size=500)
    assert Contact.objects.count() == 10000
    path, count = export_contacts_csv(Contact.objects.all(), tmp_path / "contacts.csv")
    assert count == 10000
    assert path.stat().st_size > 0


# -- output verification and the eligible-only default ---------------------


@pytest.mark.django_db
def test_the_written_files_are_verified_by_reading_them_back(tmp_path):
    company = make_company()
    make_contact(company=company, full_name="José Ángel-García")
    csv_path, count = export_contacts_csv(Contact.objects.all(), tmp_path / "contacts.csv")
    xlsx_path, xlsx_count = export_contacts_xlsx(
        Contact.objects.all(), tmp_path / "contacts.xlsx"
    )
    report = verify_export_files(csv_path=csv_path, xlsx_path=xlsx_path, expected_rows=count)
    assert report["ok"] is True
    assert report["errors"] == []
    assert report["files"][str(csv_path)]["rows"] == count
    assert report["files"][str(xlsx_path)]["rows"] == xlsx_count


@pytest.mark.django_db
def test_the_verification_detects_a_row_count_mismatch(tmp_path):
    company = make_company()
    make_contact(company=company)
    csv_path, count = export_contacts_csv(Contact.objects.all(), tmp_path / "contacts.csv")
    report = verify_export_files(csv_path=csv_path, expected_rows=count + 5)
    assert report["ok"] is False
    assert any("rows on disk" in error for error in report["errors"])


def test_the_verification_detects_a_missing_file(tmp_path):
    report = verify_export_files(csv_path=tmp_path / "absent.csv")
    assert report["ok"] is False
    assert any("missing" in error for error in report["errors"])


@pytest.mark.django_db
def test_the_eligible_queryset_excludes_ineligible_contacts():
    company = make_company(exact=200)
    eligible = make_contact(company=company, source_record_id="a")
    make_contact(company=company, source_record_id="b", exact=9000)
    make_contact(company=company, source_record_id="c", exact=None)
    make_contact(
        company=company,
        source_record_id="d",
        persona="unclassified",
    )
    found = list(Contact.objects.eligible())
    assert [contact.contact_id for contact in found] == [eligible.contact_id]


@pytest.mark.django_db
def test_the_report_separates_the_record_states():
    company = make_company()
    make_contact(company=company, source_record_id="a")
    make_contact(company=company, source_record_id="b", exact=None)
    report = build_discovery_report()
    assert report["quality"]["contacts_total"] == 2
    assert report["quality"]["eligible"] == 1
    assert report["uniqueness"]["unique_source_identities"] == 2
    assert report["uniqueness"]["provenance_rows"] == 0
    assert "by_company_size_band" in report["coverage"]
    assert "by_region" in report["coverage"]
    assert "ledger" in report
