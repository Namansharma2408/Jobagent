"""Tests for the outreach endpoints in dashboard/app.py (no HTTP server)."""

from datetime import datetime, timedelta, timezone

import json

import pytest

import dashboard.app as dash


def _ts(days_ago: int = 0) -> str:
    dt = datetime.now(timezone.utc) - timedelta(days=days_ago)
    return dt.isoformat()


def write_log(path, rows) -> None:
    path.write_text(json.dumps(rows), encoding="utf-8")


@pytest.fixture
def outreach_log(tmp_path, monkeypatch):
    log = tmp_path / "outreach_log.json"
    monkeypatch.setattr(dash, "OUTREACH_LOG", log)
    return log


@pytest.fixture
def applied_log(tmp_path, monkeypatch):
    log = tmp_path / "applied_jobs.json"
    monkeypatch.setattr(dash, "APPLIED_LOG", log)
    return log


def sample_rows() -> list[dict]:
    return [
        {
            "profile_url": "https://www.linkedin.com/in/a/",
            "name": "Alice HR",
            "company": "Acme",
            "status": "sent_note",
            "timestamp": _ts(0),
        },
        {
            "profile_url": "https://www.linkedin.com/in/b/",
            "name": "Bob Recruiter",
            "company": "Acme",
            "status": "sent_message",
            "timestamp": _ts(1),
        },
        {
            "profile_url": "https://www.linkedin.com/in/c/",
            "name": "Cara Talent",
            "company": "Beta",
            "status": "pending",
            "timestamp": _ts(2),
        },
        {
            "profile_url": "https://www.linkedin.com/in/d/",
            "name": "Dave Failed",
            "company": "Beta",
            "status": "failed",
            "timestamp": _ts(0),
        },
        {
            "profile_url": "https://www.linkedin.com/in/e/",
            "name": "Eve Skipped",
            "company": "Gamma",
            "status": "skipped",
            "timestamp": _ts(0),
        },
    ]


# ============================================================
# /api/outreach/summary
# ============================================================


class TestOutreachSummary:
    def test_missing_log_returns_zeros(self, outreach_log):
        s = dash.outreach_summary()

        assert s["total_contacted"] == 0
        assert s["total_attempts"] == 0
        assert s["texted_today"] == 0
        assert s["by_status"] == {}
        assert s["top_companies"] == []
        assert len(s["trend"]) == 14
        assert all(day["texted"] == 0 for day in s["trend"])
        assert "generated_at" in s

    def test_counts_only_contacted_statuses(self, outreach_log):
        write_log(outreach_log, sample_rows())
        s = dash.outreach_summary()

        assert s["total_attempts"] == 5
        assert s["total_contacted"] == 3  # sent_note + sent_message + pending
        assert s["texted_today"] == 1  # only Alice is contacted AND today
        assert s["by_status"] == {
            "sent_note": 1,
            "sent_message": 1,
            "pending": 1,
            "failed": 1,
            "skipped": 1,
        }

    def test_trend_counts_contacted_per_day(self, outreach_log):
        write_log(outreach_log, sample_rows())
        s = dash.outreach_summary()

        today = s["trend"][-1]["date"]
        yesterday = s["trend"][-2]["date"]
        two_days_ago = s["trend"][-3]["date"]

        by_date = {day["date"]: day["texted"] for day in s["trend"]}
        assert by_date[today] == 1
        assert by_date[yesterday] == 1
        assert by_date[two_days_ago] == 1
        assert sum(by_date.values()) == 3

    def test_top_companies_ranked_by_contacted_count(self, outreach_log):
        rows = [
            {
                "profile_url": f"https://www.linkedin.com/in/x{i}/",
                "name": f"P{i}",
                "company": "Acme" if i < 3 else "Beta",
                "status": "sent_note",
                "timestamp": _ts(0),
            }
            for i in range(4)
        ]
        rows.append(
            {
                "profile_url": "https://www.linkedin.com/in/fail/",
                "name": "F",
                "company": "HugeFailedCo",
                "status": "failed",
                "timestamp": _ts(0),
            }
        )
        write_log(outreach_log, rows)
        s = dash.outreach_summary()

        assert s["top_companies"][0] == {"company": "Acme", "count": 3}
        assert s["top_companies"][1] == {"company": "Beta", "count": 1}
        # failed attempts must not create a company entry
        assert all(c["company"] != "HugeFailedCo" for c in s["top_companies"])

    def test_corrupt_log_returns_zeros(self, outreach_log):
        outreach_log.write_text("not json", encoding="utf-8")
        s = dash.outreach_summary()
        assert s["total_contacted"] == 0
        assert s["total_attempts"] == 0


# ============================================================
# /api/outreach/contacts
# ============================================================


class TestOutreachContacts:
    def test_sorted_newest_first(self, outreach_log):
        write_log(outreach_log, sample_rows())
        d = dash.outreach_contacts(limit=100)

        timestamps = [c["timestamp"] for c in d["contacts"]]
        assert timestamps == sorted(timestamps, reverse=True)
        assert d["count"] == 5
        assert d["contacts"][0]["name"] in {"Alice HR", "Dave Failed", "Eve Skipped"}

    def test_status_filter(self, outreach_log):
        write_log(outreach_log, sample_rows())
        d = dash.outreach_contacts(status="failed", limit=100)

        assert d["count"] == 1
        assert d["contacts"][0]["name"] == "Dave Failed"

    def test_search_matches_name_company_and_url(self, outreach_log):
        write_log(outreach_log, sample_rows())

        by_name = dash.outreach_contacts(q="alice", limit=100)
        assert [c["name"] for c in by_name["contacts"]] == ["Alice HR"]

        by_company = dash.outreach_contacts(q="gamma", limit=100)
        assert [c["name"] for c in by_company["contacts"]] == ["Eve Skipped"]

        by_url = dash.outreach_contacts(q="/in/b/", limit=100)
        assert [c["name"] for c in by_url["contacts"]] == ["Bob Recruiter"]

    def test_limit_caps_results(self, outreach_log):
        write_log(outreach_log, sample_rows())
        d = dash.outreach_contacts(limit=2)
        assert d["count"] == 2


# ============================================================
# /api/summary extension
# ============================================================


class TestSummaryExtension:
    def test_summary_includes_by_source_and_outreach(
        self, applied_log, outreach_log
    ):
        write_log(
            applied_log,
            [
                {
                    "job_id": "1",
                    "title": "T1",
                    "company": "C",
                    "status": "applied",
                    "note": "",
                    "application_type": "linkedin_easy_apply",
                    "application_url": "",
                    "timestamp": _ts(0),
                },
                {
                    "job_id": "2",
                    "title": "T2",
                    "company": "C",
                    "status": "applied",
                    "note": "",
                    "application_type": "external",
                    "application_url": "",
                    "timestamp": _ts(1),
                },
                {
                    "job_id": "3",
                    "title": "T3",
                    "company": "C",
                    "status": "skipped",
                    "note": "",
                    "application_type": "linkedin_easy_apply",
                    "application_url": "",
                    "timestamp": _ts(0),
                },
            ],
        )
        write_log(outreach_log, sample_rows())

        s = dash.summary()

        assert s["by_source"] == {
            "linkedin_easy_apply": 2,
            "external": 1,
        }
        assert s["outreach"]["total_contacted"] == 3
        assert s["outreach"]["texted_today"] == 1
        assert s["outreach"]["by_status"]["sent_note"] == 1

    def test_summary_without_any_logs_still_works(
        self, applied_log, outreach_log
    ):
        s = dash.summary()

        assert s["by_source"] == {}
        assert s["outreach"] == {
            "total_contacted": 0,
            "texted_today": 0,
            "by_status": {},
        }
