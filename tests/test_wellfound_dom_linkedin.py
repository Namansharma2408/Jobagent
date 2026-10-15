"""LinkedIn contact discovery tests: dedup, shared contacts, no messaging."""

from __future__ import annotations

from apps.wellfound_dom.linkedin_extract import extract_linkedin_contacts
from apps.wellfound_dom.pipeline import build_job_dicts
from apps.wellfound_dom.dom_parser import parse_listing_html, parse_detail_html


DETAIL_TEMPLATE = """
<html><body>
<h1>Backend Engineer at Acme</h1>
<div class="styles_description__36q7q">{description}</div>
{linkedin}
</body></html>
"""

DESCRIPTION = (
    "Build billing services in Django and PostgreSQL for merchants. "
    "Own reliability across the platform and mentor other engineers. "
    "Work with product on roadmap and customers on integration."
)


def _detail(urls: list[str], job_id: str) -> str:
    links = "\n".join(
        f'<a href="{u}">Recruiter</a>' for u in urls
    )
    return DETAIL_TEMPLATE.format(description=DESCRIPTION, linkedin=links)


def test_contact_added_exactly_once(tmp_path):
    from apps.outreach.people_store import PeopleCandidateStore

    store = PeopleCandidateStore(db_path=tmp_path / "people.db")
    url = "https://www.linkedin.com/in/jane-recruiter"
    records = [
        {
            "profile_url": url,
            "name": "",
            "company": "Acme",
            "source_job_id": "1-a",
            "source_page": url,
        }
    ]
    added_first = store.upsert_discovery(records, company="Acme", source_page="p1")
    added_second = store.upsert_discovery(records, company="Acme", source_page="p1")
    assert added_first == 1
    assert added_second == 0
    counts = store.counts_by_status()
    assert counts.get("discovered", 0) == 1


def test_shared_contact_across_jobs_not_duplicated(tmp_path):
    from apps.outreach.people_store import PeopleCandidateStore

    store = PeopleCandidateStore(db_path=tmp_path / "people2.db")
    url = "https://www.linkedin.com/in/shared-hm"
    for job in ("1-a", "2-b"):
        store.upsert_discovery(
            [
                {
                    "profile_url": url,
                    "name": "",
                    "company": "Acme",
                    "source_job_id": job,
                    "source_page": url,
                }
            ],
            company="Acme",
            source_page=f"page-{job}",
        )
    counts = store.counts_by_status()
    assert counts.get("discovered", 0) == 1


def test_non_profile_urls_rejected_before_queue(tmp_path):
    from apps.outreach.people_store import PeopleCandidateStore

    store = PeopleCandidateStore(db_path=tmp_path / "people3.db")
    assert store.counts_by_status() == {}  # nothing queued yet
    html = _detail(
        [
            "https://www.linkedin.com/company/acme",
            "https://www.linkedin.com/jobs/view/123",
            "linkedin.com/company/acme",
        ],
        "3-c",
    )
    detail = parse_detail_html(html, url="/jobs/3-c")
    contacts = extract_linkedin_contacts(
        listings=[{"company": "Acme", "job_id": "3-c", "linkedin_urls": detail.linkedin_urls}],
        company="Acme",
        source_job_id="3-c",
    )
    assert contacts == []


def test_contacts_flow_through_pipeline(tmp_path):
    """End-to-end: saved DOM -> people records attached to source_metadata."""
    listing_html = """
    <div data-test="StartupResult">
      <a href="/company/acme"><h2>Acme</h2></a>
      <div class="styles_component__dBicB">
        <a class="styles_jobLink__US40J" href="/jobs/1-a-backend">
          <span class="styles_title__xpQDw">Backend Engineer</span>
          <span class="styles_location__O9Z62">Remote only</span>
        </a>
      </div>
    </div>
    """
    listings = parse_listing_html(listing_html)
    detail = parse_detail_html(
        _detail(["https://www.linkedin.com/in/jane-recruiter"], "1-a-backend"),
        url="/jobs/1-a-backend",
    )
    jobs, stats = build_job_dicts(
        listings, details_by_job_id={detail.job_id: detail}
    )
    people = jobs[0]["source_metadata"]["people"]
    assert [p["profile_url"] for p in people] == [
        "https://www.linkedin.com/in/jane-recruiter"
    ]
    assert people[0]["company"] == "Acme"
    assert people[0]["source_job_id"] == "1-a-backend"


def test_no_messages_sent_by_discovery(tmp_path):
    """Discovery must only enqueue; sending is out of scope (no send funcs)."""
    import inspect

    from apps.wellfound_dom import linkedin_extract, pipeline

    for module in (linkedin_extract, pipeline):
        for name, fn in inspect.getmembers(module, inspect.isfunction):
            if name.startswith("_"):
                continue
            assert "send" not in name.lower(), (module.__name__, name)
