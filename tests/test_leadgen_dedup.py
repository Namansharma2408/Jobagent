"""Deduplication: hierarchy, fuzzy matching and the identical-name case."""

from __future__ import annotations

import pytest

from apps.leadgen.dedup import find_duplicates, name_similarity, summarize

from leadgen_factories import make_company, make_contact


@pytest.mark.django_db
def test_same_source_record_id_is_one_person():
    company = make_company()
    left = make_contact(
        full_name="Ada Lovelace", company=company, source_record_id="r1"
    )
    right = make_contact(
        full_name="Ada Lovelace", company=company, source_record_id="r1"
    )
    groups = find_duplicates([left, right])
    assert len(groups) == 1
    assert groups[0].method == "source_record_id"


@pytest.mark.django_db
def test_same_profile_url_from_two_sources_is_one_person():
    company = make_company()
    left = make_contact(
        full_name="Ada Lovelace",
        company=company,
        source_name="csv_import",
        source_record_id="r1",
        profile_url="https://www.linkedin.com/in/ada-lovelace",
    )
    right = make_contact(
        full_name="A. Lovelace",
        company=company,
        source_name="licensed_api",
        source_record_id="x9",
        profile_url="https://www.linkedin.com/in/ada-lovelace",
    )
    groups = find_duplicates([left, right])
    assert len(groups) == 1
    assert groups[0].method == "profile_url"


@pytest.mark.django_db
def test_name_company_and_title_match_is_one_person():
    company = make_company()
    left = make_contact(
        full_name="Ada Lovelace",
        title="Engineering Manager",
        company=company,
        source_record_id="r1",
    )
    right = make_contact(
        full_name="ada lovelace",
        title="Engineering Manager",
        company=company,
        source_name="licensed_api",
        source_record_id="y1",
    )
    groups = find_duplicates([left, right])
    assert len(groups) == 1
    assert groups[0].method == "name_company_title"


@pytest.mark.django_db
def test_identical_names_at_different_companies_are_not_merged():
    first = make_company(name="Acme", domain="acme.example")
    second = make_company(name="Globex", domain="globex.example")
    left = make_contact(
        full_name="Alex Smith", company=first, source_record_id="r1"
    )
    right = make_contact(
        full_name="Alex Smith", company=second, source_record_id="r2"
    )
    groups = find_duplicates([left, right])
    assert groups == []


@pytest.mark.django_db
def test_different_people_with_the_same_name_and_company_are_not_merged_by_name_alone():
    company = make_company()
    left = make_contact(
        full_name="Alex Smith",
        title="Engineering Manager",
        company=company,
        source_record_id="r1",
    )
    right = make_contact(
        full_name="Alex Smith",
        title="Technical Recruiter",
        company=company,
        source_record_id="r2",
    )
    groups = find_duplicates([left, right])
    assert groups == []


@pytest.mark.django_db
def test_fuzzy_spelling_variant_at_the_same_company_is_merged():
    company = make_company()
    left = make_contact(
        full_name="José Ángel-García",
        title="Engineering Manager",
        company=company,
        source_record_id="r1",
    )
    right = make_contact(
        full_name="Jose Angel Garcia",
        title="Engineering Manager",
        company=company,
        source_name="licensed_api",
        source_record_id="r2",
    )
    groups = find_duplicates([left, right])
    assert len(groups) == 1
    assert groups[0].method in ("fuzzy_name_company", "name_company_title")


@pytest.mark.django_db
def test_the_primary_record_prefers_the_more_reliable_source():
    company = make_company()
    left = make_contact(
        full_name="Ada Lovelace",
        company=company,
        source_name="csv_import",
        source_record_id="r1",
    )
    right = make_contact(
        full_name="Ada Lovelace",
        company=company,
        source_name="licensed_api",
        source_record_id="r2",
    )
    groups = find_duplicates([left, right])
    primary = groups[0].primary_id
    assert primary == str(right.contact_id)


@pytest.mark.django_db
def test_summary_counts():
    company = make_company()
    left = make_contact(full_name="Ada Lovelace", company=company, source_record_id="r1")
    right = make_contact(full_name="Ada Lovelace", company=company, source_record_id="r2")
    groups = find_duplicates([left, right])
    stats = summarize([left, right], groups)
    assert stats.total == 2
    assert stats.duplicates == 1
    assert stats.unique == 1


def test_name_similarity():
    assert name_similarity("Ada Lovelace", "Ada Lovelace") == 1.0
    assert name_similarity("Ada Lovelace", "Grace Hopper") < 0.5
    assert name_similarity("", "Ada") == 0.0
