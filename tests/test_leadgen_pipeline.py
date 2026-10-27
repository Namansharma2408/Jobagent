"""Import pipeline: records, companies, provenance, review queue, repeats."""

from __future__ import annotations

import pytest

from apps.leadgen.models import (
    PERSONA_TIER_A,
    VERIFICATION_REJECTED,
    VERIFICATION_REVIEW,
    Company,
    Contact,
    ContactSourceRecord,
    ReviewItem,
)
from apps.leadgen.service import (
    deduplicate_contacts,
    import_records,
    is_suppressed,
    load_suppressions,
    revalidate_contacts,
    score_contacts,
    suppression_keys,
)

from leadgen_factories import make_record, utcnow


@pytest.mark.django_db
def test_a_record_is_imported_with_provenance():
    record = make_record()
    result = import_records([record])
    assert result.summary.created == 1
    contact = Contact.objects.get()
    assert contact.full_name == "Ada Lovelace"
    assert contact.persona_category == PERSONA_TIER_A
    assert contact.current_company_name == "Analytical Engines"
    assert ContactSourceRecord.objects.count() == 1
    assert ContactSourceRecord.objects.get().permission_basis == "user_provided_export"


@pytest.mark.django_db
def test_empty_import_is_not_an_error():
    result = import_records([])
    assert result.summary.received == 0
    assert result.summary.created == 0
    assert Contact.objects.count() == 0


@pytest.mark.django_db
def test_records_without_a_name_are_skipped_with_an_error():
    record = make_record(full_name="")
    result = import_records([record])
    assert result.summary.created == 0
    assert result.summary.errors
    assert "missing name" in result.summary.errors[0]


@pytest.mark.django_db
def test_repeated_import_does_not_create_duplicates():
    record = make_record()
    import_records([record])
    second = import_records([record])
    assert second.summary.created == 0
    assert second.summary.updated == 1
    assert Contact.objects.count() == 1


@pytest.mark.django_db
def test_the_same_profile_from_two_sources_is_one_contact():
    first = make_record(source_name="csv_import", source_record_id="r1")
    second = make_record(
        source_name="licensed_api", source_record_id="x1", full_name="A. Lovelace"
    )
    import_records([first])
    import_records([second])
    assert Contact.objects.count() == 1
    assert ContactSourceRecord.objects.count() == 2


@pytest.mark.django_db
def test_different_companies_do_not_merge():
    first = make_record(company="Acme", website="https://acme.example")
    second = make_record(
        company="Globex",
        website="https://globex.example",
        source_record_id="r2",
        full_name="Ada Lovelace",
        profile_url="https://www.linkedin.com/in/ada-lovelace-2",
    )
    import_records([first, second])
    assert Contact.objects.count() == 2
    assert Company.objects.count() == 2


@pytest.mark.django_db
def test_a_subsidiary_is_not_a_second_employer():
    parent = make_record(
        company="Acme Holdings", website="https://acme.example", source_record_id="p1"
    )
    brand = make_record(
        company="Acme",
        website="https://acme.example",
        source_record_id="b1",
        full_name="Grace Hopper",
        title="Technical Recruiter",
    )
    import_records([parent, brand])
    assert Company.objects.count() == 1


@pytest.mark.django_db
def test_a_subsidiary_is_linked_to_its_parent():
    parent_record = make_record(
        company="Acme Holdings", website="https://acme.example", source_record_id="p1"
    )
    brand = make_record(
        company="Acme Cloud",
        website="https://acme-cloud.example",
        source_record_id="b1",
        full_name="Grace Hopper",
        title="Technical Recruiter",
    )
    brand.parent_company_name = "Acme Holdings"
    import_records([parent_record, brand])

    companies = list(Company.objects.all())
    assert len(companies) == 2
    child = next(c for c in companies if c.name == "Acme Cloud")
    parent = next(c for c in companies if c.name == "Acme Holdings")
    assert child.parent_id == parent.company_id
    assert "Acme Cloud" in (parent.aliases or [])


@pytest.mark.django_db
def test_a_brand_is_not_a_second_employer_across_imports():
    parent_record = make_record(
        company="Acme Holdings", website="https://acme.example", source_record_id="p1"
    )
    brand = make_record(
        company="Acme Cloud",
        website="https://acme-cloud.example",
        source_record_id="b1",
        full_name="Grace Hopper",
        title="Technical Recruiter",
    )
    brand.parent_company_name = "Acme Holdings"
    import_records([parent_record, brand])

    # The same brand, reported by a different source without a website.
    again = make_record(
        company="Acme Cloud",
        website="",
        source_name="licensed_api",
        source_record_id="b2",
        full_name="Alan Turing",
        title="Engineering Manager",
    )
    import_records([again])

    companies = list(Company.objects.all())
    assert len(companies) == 2
    assert Company.objects.filter(name="Acme Cloud").count() == 1


@pytest.mark.django_db
def test_a_company_without_a_parent_link_is_not_merged():
    first = make_record(
        company="Acme Holdings", website="https://acme.example", source_record_id="p1"
    )
    second = make_record(
        company="Acme Cloud",
        website="https://acme-cloud.example",
        source_record_id="b1",
        full_name="Grace Hopper",
    )
    import_records([first, second])
    assert Company.objects.count() == 2


@pytest.mark.django_db
def test_company_headquarters_is_stored_separately_from_the_contact_location():
    record = make_record(country="Germany", company="Globex")
    record.company_country = "United States"
    import_records([record])
    contact = Contact.objects.get()
    assert contact.contact_country == "Germany"
    assert contact.company.country == "United States"
    assert contact.company.region == "North America"


@pytest.mark.django_db
def test_ineligible_company_size_is_rejected():
    record = make_record(employee_count_exact=5001)
    result = import_records([record])
    contact = Contact.objects.get()
    assert contact.verification_status == VERIFICATION_REJECTED
    assert result.summary.rejected == 1
    assert contact.is_eligible is False


@pytest.mark.django_db
def test_unknown_company_size_is_reviewed_not_rejected():
    record = make_record(employee_count_exact=None)
    import_records([record])
    contact = Contact.objects.get()
    assert contact.verification_status == VERIFICATION_REVIEW
    assert contact.is_eligible is False


@pytest.mark.django_db
def test_revalidation_queues_a_review_item():
    record = make_record(employee_count_exact=None)
    import_records([record])
    contacts = list(Contact.objects.all())
    counts = revalidate_contacts(contacts)
    assert counts["review"] == 1
    assert ReviewItem.objects.filter(subject_type="contact").count() == 1


@pytest.mark.django_db
def test_deduplicate_marks_the_non_primary_record():
    company = Company.objects.create(
        key="domain:acme.example",
        name="Acme",
        normalized_name="acme",
        domain="acme.example",
        employee_count_exact=200,
    )
    left = Contact.objects.create(
        full_name="Ada Lovelace",
        normalized_name="ada lovelace",
        current_job_title="Engineering Manager",
        persona_category=PERSONA_TIER_A,
        company=company,
        linkedin_profile_url="https://www.linkedin.com/in/ada-lovelace",
        source_name="csv_import",
        source_record_id="r1",
    )
    right = Contact.objects.create(
        full_name="Ada Lovelace",
        normalized_name="ada lovelace",
        current_job_title="Engineering Manager",
        persona_category=PERSONA_TIER_A,
        company=company,
        linkedin_profile_url="https://www.linkedin.com/in/ada-lovelace",
        source_name="licensed_api",
        source_record_id="r2",
    )
    stats = deduplicate_contacts([left, right])
    assert stats["duplicates"] == 1
    left.refresh_from_db()
    right.refresh_from_db()
    assert left.duplicate_group_id == right.duplicate_group_id
    # The more reliable source (licensed_api) wins the group.
    assert right.is_duplicate_group_primary is True
    assert left.merged_into_id == right.contact_id
    assert left.is_duplicate_group_primary is False
    assert "duplicate of" in (left.notes or "")


@pytest.mark.django_db
def test_scoring_is_persisted():
    import_records([make_record()])
    stats = score_contacts(list(Contact.objects.all()))
    assert stats["scored"] == 1
    contact = Contact.objects.get()
    assert contact.lead_score > 0
    assert contact.lead_score_breakdown


@pytest.mark.django_db
def test_outdated_employment_is_flagged_on_revalidation():
    record = make_record()
    import_records([record])
    contact = Contact.objects.get()
    contact.last_verified_at = utcnow().replace(year=2000)
    contact.save()
    revalidate_contacts([contact])
    contact.refresh_from_db()
    assert contact.verification_status == VERIFICATION_REVIEW


def test_suppression_list_matching():
    suppressions = load_suppressions("does-not-exist.csv")
    assert suppressions == []
    keys = suppression_keys(
        [type("S", (), {"key": "https://www.linkedin.com/in/ada-lovelace"})()]
    )
    record = make_record()
    assert is_suppressed(record, keys) is True
    other = make_record(profile_url="https://www.linkedin.com/in/grace-hopper")
    assert is_suppressed(other, keys) is False


@pytest.mark.django_db
def test_suppressed_records_are_not_stored():
    from apps.leadgen.service import Suppression

    record = make_record()
    result = import_records(
        [record],
        suppressions=[
            Suppression(key="https://www.linkedin.com/in/ada-lovelace", reason="opt-out")
        ],
    )
    assert result.summary.created == 0
    assert Contact.objects.count() == 0
    assert "suppressed" in result.summary.errors[0]
