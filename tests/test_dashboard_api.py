"""Django Client tests for the ported dashboard REST surface.

The analytics/outreach cases are direct ports of the legacy
``tests/test_dashboard_outreach.py`` (which called FastAPI handlers
directly); everything else covers the newly ported runs / configs /
questions / HITL endpoints.

Isolation: the dashboard-layer view modules bind filesystem constants
(``APPLIED_LOG``, ``CONFIG_DIR``, ``KNOWLEDGE_PATH``, ...) at import
time from ``apps.core.layout``, so each fixture patches the constant
in the *consuming* module's namespace to a ``tmp_path`` location —
no test ever touches the real ``data/`` or ``config/`` files.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import pytest
from django.test import Client

pytestmark = pytest.mark.django_db


def api_delete(client: Client, path: str, params: dict):
    """DELETE with query-string params.

    ``Client.delete(data=...)`` puts ``data`` in the request body, but
    these endpoints read ``request.GET`` (legacy FastAPI parity).
    """
    return client.delete(f"{path}?{urlencode(params)}")


# ============================================================
# Helpers and fixtures
# ============================================================


def _ts(days_ago: int = 0) -> str:
    dt = datetime.now(timezone.utc) - timedelta(days=days_ago)
    return dt.isoformat()


def write_json(path, rows) -> None:
    path.write_text(json.dumps(rows), encoding="utf-8")


@pytest.fixture
def api_client():
    return Client()


@pytest.fixture
def outreach_log(tmp_path, monkeypatch):
    import apps.analytics.views as av

    log = tmp_path / "outreach_log.json"
    monkeypatch.setattr(av, "OUTREACH_LOG", log)
    return log


@pytest.fixture
def applied_log(tmp_path, monkeypatch):
    import apps.analytics.views as av

    log = tmp_path / "applied_jobs.json"
    monkeypatch.setattr(av, "APPLIED_LOG", log)
    return log


@pytest.fixture
def logs_dir(tmp_path, monkeypatch):
    import apps.analytics.views as av

    directory = tmp_path / "logs"
    directory.mkdir()
    monkeypatch.setattr(av, "LOGS_DIR", directory)
    return directory


@pytest.fixture
def config_dir(tmp_path, monkeypatch):
    """Patch both the configs views' CONFIG_DIR and core.api's BACKUP_DIR."""
    import apps.configs.views as cv
    import apps.core.api as capi

    directory = tmp_path / "config"
    directory.mkdir()
    monkeypatch.setattr(cv, "CONFIG_DIR", directory)
    monkeypatch.setattr(capi, "BACKUP_DIR", tmp_path / "backups")
    return directory


@pytest.fixture
def knowledge_paths(tmp_path, monkeypatch):
    import apps.questions.hitl as hitl

    knowledge = tmp_path / "knowledge.json"
    index = tmp_path / "semantic_index.json"
    monkeypatch.setattr(hitl, "KNOWLEDGE_PATH", knowledge)
    monkeypatch.setattr(hitl, "SEMANTIC_INDEX_PATH", index)
    return knowledge, index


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
# /api/outreach/summary (port of legacy TestOutreachSummary)
# ============================================================


class TestOutreachSummary:
    def test_missing_log_returns_zeros(self, api_client, outreach_log):
        resp = api_client.get("/api/outreach/summary")

        assert resp.status_code == 200
        s = resp.json()
        assert s["total_contacted"] == 0
        assert s["total_attempts"] == 0
        assert s["texted_today"] == 0
        assert s["by_status"] == {}
        assert s["top_companies"] == []
        assert len(s["trend"]) == 14
        assert all(day["texted"] == 0 for day in s["trend"])
        assert "generated_at" in s

    def test_counts_only_contacted_statuses(self, api_client, outreach_log):
        write_json(outreach_log, sample_rows())
        s = api_client.get("/api/outreach/summary").json()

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

    def test_trend_counts_contacted_per_day(self, api_client, outreach_log):
        write_json(outreach_log, sample_rows())
        s = api_client.get("/api/outreach/summary").json()

        today = s["trend"][-1]["date"]
        yesterday = s["trend"][-2]["date"]
        two_days_ago = s["trend"][-3]["date"]

        by_date = {day["date"]: day["texted"] for day in s["trend"]}
        assert by_date[today] == 1
        assert by_date[yesterday] == 1
        assert by_date[two_days_ago] == 1
        assert sum(by_date.values()) == 3

    def test_top_companies_ranked_by_contacted_count(self, api_client, outreach_log):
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
        write_json(outreach_log, rows)
        s = api_client.get("/api/outreach/summary").json()

        assert s["top_companies"][0] == {"company": "Acme", "count": 3}
        assert s["top_companies"][1] == {"company": "Beta", "count": 1}
        # failed attempts must not create a company entry
        assert all(c["company"] != "HugeFailedCo" for c in s["top_companies"])

    def test_corrupt_log_returns_zeros(self, api_client, outreach_log):
        outreach_log.write_text("not json", encoding="utf-8")
        s = api_client.get("/api/outreach/summary").json()
        assert s["total_contacted"] == 0
        assert s["total_attempts"] == 0


# ============================================================
# /api/outreach/contacts (port of legacy TestOutreachContacts)
# ============================================================


class TestOutreachContacts:
    def test_sorted_newest_first(self, api_client, outreach_log):
        write_json(outreach_log, sample_rows())
        d = api_client.get("/api/outreach/contacts", {"limit": 100}).json()

        timestamps = [c["timestamp"] for c in d["contacts"]]
        assert timestamps == sorted(timestamps, reverse=True)
        assert d["count"] == 5
        assert d["contacts"][0]["name"] in {"Alice HR", "Dave Failed", "Eve Skipped"}

    def test_status_filter(self, api_client, outreach_log):
        write_json(outreach_log, sample_rows())
        d = api_client.get(
            "/api/outreach/contacts", {"status": "failed", "limit": 100}
        ).json()

        assert d["count"] == 1
        assert d["contacts"][0]["name"] == "Dave Failed"

    def test_search_matches_name_company_and_url(self, api_client, outreach_log):
        write_json(outreach_log, sample_rows())

        by_name = api_client.get("/api/outreach/contacts", {"q": "alice"}).json()
        assert [c["name"] for c in by_name["contacts"]] == ["Alice HR"]

        by_company = api_client.get("/api/outreach/contacts", {"q": "gamma"}).json()
        assert [c["name"] for c in by_company["contacts"]] == ["Eve Skipped"]

        by_url = api_client.get("/api/outreach/contacts", {"q": "/in/b/"}).json()
        assert [c["name"] for c in by_url["contacts"]] == ["Bob Recruiter"]

    def test_limit_caps_results(self, api_client, outreach_log):
        write_json(outreach_log, sample_rows())
        d = api_client.get("/api/outreach/contacts", {"limit": 2}).json()
        assert d["count"] == 2


# ============================================================
# /api/summary extension (port of legacy TestSummaryExtension)
# ============================================================


class TestSummaryExtension:
    def applied_row(self, job_id, status="applied", source="linkedin_easy_apply", days=0, note=""):
        return {
            "job_id": job_id,
            "title": f"T{job_id}",
            "company": "C",
            "status": status,
            "note": note,
            "application_type": source,
            "application_url": "",
            "timestamp": _ts(days),
        }

    def test_summary_includes_by_source_and_outreach(
        self, api_client, applied_log, outreach_log
    ):
        write_json(
            applied_log,
            [
                self.applied_row("1"),
                self.applied_row("2", source="external", days=1),
                self.applied_row("3", status="skipped"),
            ],
        )
        write_json(outreach_log, sample_rows())

        s = api_client.get("/api/summary").json()

        assert s["by_source"] == {
            "linkedin_easy_apply": 2,
            "external": 1,
        }
        assert s["outreach"]["total_contacted"] == 3
        assert s["outreach"]["texted_today"] == 1
        assert s["outreach"]["by_status"]["sent_note"] == 1

    def test_summary_without_any_logs_still_works(
        self, api_client, applied_log, outreach_log
    ):
        s = api_client.get("/api/summary").json()

        assert s["by_source"] == {}
        assert s["outreach"] == {
            "total_contacted": 0,
            "texted_today": 0,
            "by_status": {},
        }


# ============================================================
# /api/errors
# ============================================================


class TestErrorsView:
    def test_classification_and_easy_apply_exclusion(self, api_client, applied_log):
        write_json(
            applied_log,
            [
                {
                    **{
                        "job_id": "1",
                        "title": "Timeout Job",
                        "company": "C1",
                        "application_type": "x",
                        "application_url": "",
                        "timestamp": _ts(0),
                    },
                    "status": "failed",
                    "note": "TimeoutError: page took too long",
                },
                {
                    **{
                        "job_id": "2",
                        "title": "Easy Apply Skip",
                        "company": "C2",
                        "application_type": "x",
                        "application_url": "",
                        "timestamp": _ts(0),
                    },
                    "status": "skipped",
                    "note": "Easy Apply not available",
                },
                {
                    **{
                        "job_id": "3",
                        "title": "Silent Fail",
                        "company": "C3",
                        "application_type": "x",
                        "application_url": "",
                        "timestamp": _ts(0),
                    },
                    "status": "failed",
                    "note": "",
                },
                {
                    **{
                        "job_id": "4",
                        "title": "Captcha Skip",
                        "company": "C4",
                        "application_type": "x",
                        "application_url": "",
                        "timestamp": _ts(0),
                    },
                    "status": "skipped",
                    "note": "security challenge appeared",
                },
            ],
        )

        d = api_client.get("/api/errors").json()

        # Easy Apply skips are noise; the other three are surfaced.
        assert d["count"] == 3
        assert d["severity_counts"] == {"error": 1, "info": 1, "warning": 1}
        by_title = {e["title"]: e for e in d["errors"]}
        assert by_title["Timeout Job"]["severity"] == "error"
        assert by_title["Timeout Job"]["suggestion"]
        assert by_title["Silent Fail"]["severity"] == "info"
        assert by_title["Captcha Skip"]["severity"] == "warning"


# ============================================================
# /api/logs and /api/logs/tail
# ============================================================


class TestLogsEndpoints:
    def make_log(self, logs_dir) -> None:
        (logs_dir / "run_20990101_000000.log").write_text(
            "\n".join(["line one", "ERROR: something blew up", "line three"]),
            encoding="utf-8",
        )
        (logs_dir / "run_20980101_000000.log").write_text(
            "old log\n", encoding="utf-8"
        )

    def test_list_newest_first(self, api_client, logs_dir):
        self.make_log(logs_dir)
        d = api_client.get("/api/logs").json()
        names = [entry["name"] for entry in d["logs"]]
        assert names == ["run_20990101_000000.log", "run_20980101_000000.log"]
        assert all("size_bytes" in entry and "modified" in entry for entry in d["logs"])

    def test_tail_default_latest_with_error_scan(self, api_client, logs_dir):
        self.make_log(logs_dir)
        d = api_client.get("/api/logs/tail", {"lines": 10}).json()
        assert d["file"] == "run_20990101_000000.log"
        assert d["total_lines"] == 3
        assert d["lines"][-1] == "line three"
        assert d["error_lines"] == ["ERROR: something blew up"]

    def test_tail_specific_file(self, api_client, logs_dir):
        self.make_log(logs_dir)
        d = api_client.get(
            "/api/logs/tail", {"name": "run_20980101_000000.log", "lines": 10}
        ).json()
        assert d["file"] == "run_20980101_000000.log"
        assert d["lines"] == ["old log"]

    def test_tail_blocks_path_traversal(self, api_client, logs_dir):
        resp = api_client.get("/api/logs/tail", {"name": "../secrets.log"})
        assert resp.status_code == 404
        assert "detail" in resp.json()


# ============================================================
# /api/run/*
# ============================================================


class FakeProcess:
    def __init__(self, returncode=None):
        self._returncode = returncode

    def poll(self):
        return self._returncode


class TestRunEndpoints:
    def test_build_command_full_payload(self):
        from apps.runs.views import _build_command

        cmd = _build_command(
            {
                "boards": ["linkedin", "indeed"],
                "career_pages": True,
                "outreach": True,
                "headless": True,
                "limit": 5,
            }
        )
        assert cmd[3:5] == ["--boards", "linkedin,indeed"]
        joined = " ".join(cmd)
        assert "--career-pages" in joined
        assert "--outreach" in joined
        assert "--headless" in joined
        assert "--auto-submit" in joined  # default True
        assert "--limit 5" in joined
        assert cmd[-1] == "5"

    def test_build_command_rejects_unknown_board(self):
        from apps.core.api import ApiError
        from apps.runs.views import _build_command

        with pytest.raises(ApiError) as excinfo:
            _build_command({"boards": ["bogus"]})
        assert excinfo.value.status == 400

    def test_build_command_validates_limit(self):
        from apps.core.api import ApiError
        from apps.runs.views import _build_command

        with pytest.raises(ApiError) as excinfo:
            _build_command({"boards": ["linkedin"], "limit": -1})
        assert excinfo.value.status == 400

        cmd = _build_command({"boards": [], "limit": 0})
        assert cmd[-2:] == ["--limit", "0"]

    def test_start_returns_409_when_already_running(self, api_client, monkeypatch):
        import apps.runs.views as rv

        monkeypatch.setattr(rv.RUN, "process", FakeProcess(returncode=None))
        resp = api_client.post(
            "/api/run/start",
            json.dumps({"boards": ["linkedin"]}),
            content_type="application/json",
        )
        assert resp.status_code == 409

    def test_stop_without_active_run(self, api_client, monkeypatch):
        import apps.runs.views as rv

        monkeypatch.setattr(rv.RUN, "process", None)
        resp = api_client.post("/api/run/stop")
        assert resp.status_code == 200
        assert resp.json() == {"stopped": False, "detail": "no active run"}

    def test_status_idle(self, api_client, monkeypatch):
        import apps.runs.views as rv

        monkeypatch.setattr(rv.RUN, "process", None)
        monkeypatch.setattr(rv.RUN, "log_file", None)
        d = api_client.get("/api/run/status").json()
        assert d["running"] is False
        assert d["lines"] == []


# ============================================================
# /api/config/*
# ============================================================


class TestSearchConfig:
    def test_get_missing_returns_404(self, api_client, config_dir):
        resp = api_client.get("/api/config/search")
        assert resp.status_code == 404

    def test_put_preserves_unknown_keys_drops_outreach_keys(
        self, api_client, config_dir
    ):
        (config_dir / "search_config.json").write_text(
            json.dumps(
                {
                    "keywords": ["x"],
                    "location": "Remote",
                    "remote_only": True,
                    "custom_flag": "keep-me",
                    "max_outreach_per_run": 7,
                }
            ),
            encoding="utf-8",
        )

        resp = api_client.put(
            "/api/config/search",
            json.dumps({"keywords": ["python"], "location": "Berlin"}),
            content_type="application/json",
        )
        assert resp.status_code == 200

        saved = json.loads((config_dir / "search_config.json").read_text())
        assert saved["keywords"] == ["python"]
        assert saved["location"] == "Berlin"
        assert saved["remote_only"] is True  # unknown key preserved
        assert saved["custom_flag"] == "keep-me"
        # outreach keys are dropped unless provided in the payload
        assert "max_outreach_per_run" not in saved

    def test_put_requires_keywords_and_location(self, api_client, config_dir):
        (config_dir / "search_config.json").write_text(
            json.dumps({"keywords": ["x"], "location": "y"}), encoding="utf-8"
        )
        resp = api_client.put(
            "/api/config/search",
            json.dumps({"keywords": []}),
            content_type="application/json",
        )
        assert resp.status_code == 400
        assert resp.json()["detail"] == "keywords cannot be empty"


class TestAtsAndProfile:
    def test_ats_provider_whitelist(self, api_client, config_dir):
        (config_dir / "ats_config.json").write_text(
            json.dumps({"enabled_providers": ["greenhouse"]}), encoding="utf-8"
        )

        bad = api_client.put(
            "/api/config/ats",
            json.dumps({"enabled_providers": ["bogus"]}),
            content_type="application/json",
        )
        assert bad.status_code == 400

        good = api_client.put(
            "/api/config/ats",
            json.dumps({"headless": True}),
            content_type="application/json",
        )
        assert good.status_code == 200
        saved = json.loads((config_dir / "ats_config.json").read_text())
        assert saved["enabled_providers"] == ["greenhouse"]  # merged, not replaced
        assert saved["headless"] is True

    def test_profile_email_required(self, api_client, config_dir):
        missing = api_client.put(
            "/api/config/profile",
            json.dumps({"name": "N"}),
            content_type="application/json",
        )
        assert missing.status_code == 400

        ok = api_client.put(
            "/api/config/profile",
            json.dumps({"email": "me@example.com", "name": "N"}),
            content_type="application/json",
        )
        assert ok.status_code == 200
        saved = json.loads((config_dir / "profile.json").read_text())
        assert saved["email"] == "me@example.com"


class TestCareerPages:
    SEED = (
        "# Acme careers\n"
        "https://acme.com/careers\n"
        "\n"
        "# Beta jobs\n"
        "# internal only\n"
        "https://beta.com/jobs\n"
    )

    def test_roundtrip_preserves_comments(self, api_client, config_dir):
        (config_dir / "career_pages.txt").write_text(self.SEED, encoding="utf-8")

        d = api_client.get("/api/config/career_pages").json()
        assert d["count"] == 2
        assert d["pages"][0]["url"] == "https://acme.com/careers"
        assert d["pages"][0]["comment"] == "Acme careers"
        assert d["pages"][1]["comment"] == "internal only"

        # duplicate detection ignores trailing slash
        dup = api_client.post(
            "/api/config/career_pages",
            json.dumps({"url": "https://acme.com/careers/"}),
            content_type="application/json",
        )
        assert dup.status_code == 409

        # add with a comment appends a proper block
        add = api_client.post(
            "/api/config/career_pages",
            json.dumps({"url": "https://gamma.com/careers", "comment": "Gamma"}),
            content_type="application/json",
        )
        assert add.status_code == 200

        # deleting a URL also drops the comments directly above it
        remove = api_delete(
            api_client, "/api/config/career_pages", {"url": "https://beta.com/jobs"}
        )
        assert remove.status_code == 200

        text = (config_dir / "career_pages.txt").read_text(encoding="utf-8")
        assert "https://acme.com/careers" in text
        assert "https://gamma.com/careers" in text
        assert "# Gamma" in text
        assert "https://beta.com/jobs" not in text
        assert "# Beta jobs" not in text
        assert "# internal only" not in text

    def test_add_requires_http_prefix(self, api_client, config_dir):
        resp = api_client.post(
            "/api/config/career_pages",
            json.dumps({"url": "ftp://example.com"}),
            content_type="application/json",
        )
        assert resp.status_code == 400

    def test_delete_unknown_url_404(self, api_client, config_dir):
        (config_dir / "career_pages.txt").write_text(self.SEED, encoding="utf-8")
        resp = api_delete(
            api_client, "/api/config/career_pages", {"url": "https://nope.example.com"}
        )
        assert resp.status_code == 404


class TestKnowledgeConfig:
    def seed(self, config_dir) -> None:
        (config_dir / "knowledge.json").write_text(
            json.dumps({"version": 2, "answers": {}}), encoding="utf-8"
        )

    def test_upsert_get_delete_cycle(self, api_client, config_dir):
        self.seed(config_dir)

        put = api_client.put(
            "/api/config/knowledge",
            json.dumps(
                {
                    "key": "gpa",
                    "question": "What is your GPA?",
                    "answer": "3.9",
                }
            ),
            content_type="application/json",
        )
        assert put.status_code == 200

        saved = json.loads((config_dir / "knowledge.json").read_text())["answers"][
            "gpa"
        ]
        assert saved["answer"] == "3.9"
        assert saved["source"] == "manual"
        assert saved["confidence"] == 1.0
        assert saved["answer_status"] == "answered"
        assert saved["semantic_terms"] == ["gpa", "what is your gpa?"]

        found = api_client.get("/api/config/knowledge", {"q": "gpa"}).json()
        assert found["count"] == 1
        assert found["entries"][0]["key"] == "gpa"
        miss = api_client.get("/api/config/knowledge", {"q": "zzz"}).json()
        assert miss["entries"] == []

        gone = api_delete(api_client, "/api/config/knowledge", {"key": "gpa"})
        assert gone.status_code == 200
        remaining = json.loads((config_dir / "knowledge.json").read_text())
        assert remaining["answers"] == {}

    def test_upsert_requires_key_and_question(self, api_client, config_dir):
        self.seed(config_dir)
        resp = api_client.put(
            "/api/config/knowledge",
            json.dumps({"key": "", "question": "", "answer": "x"}),
            content_type="application/json",
        )
        assert resp.status_code == 400

    def test_delete_missing_key_404(self, api_client, config_dir):
        self.seed(config_dir)
        resp = api_delete(api_client, "/api/config/knowledge", {"key": "nope"})
        assert resp.status_code == 404


# ============================================================
# /api/questions/* (ORM-backed)
# ============================================================


@pytest.mark.django_db
class TestQuestionsApi:
    def make_question(self, **overrides):
        from apps.questions.models import Question

        defaults = dict(
            semantic_key="tell_me_about_yourself",
            canonical="tell_me_about_yourself",
            question="Tell me about yourself.",
            answer="I am a backend engineer.",
            answer_status="answered",
            frequency=5,
            category="behavioral",
        )
        defaults.update(overrides)
        return Question.objects.create(**defaults)

    def test_meta_lists_categories_and_counts(self, api_client):
        self.make_question()
        self.make_question(
            semantic_key="why_this_company",
            question="Why this company?",
            answer="",
            answer_status="unanswered",
            category="motivation",
        )

        m = api_client.get("/api/questions/meta").json()
        assert m["total"] == 2
        assert m["status_counts"] == {"answered": 1, "unanswered": 1}
        assert m["categories"] == ["behavioral", "motivation"]

    def test_list_filters_sorts_and_searches_aliases(self, api_client):
        from apps.questions.models import QuestionAlias

        q = self.make_question()
        QuestionAlias.objects.create(question=q, alias="background")

        self.make_question(
            semantic_key="weakness",
            question="Biggest weakness?",
            answer="",
            answer_status="unanswered",
            category="behavioral",
            frequency=1,
        )

        # alias search
        by_alias = api_client.get("/api/questions", {"q": "background"}).json()
        assert [r["semantic_key"] for r in by_alias["questions"]] == [
            "tell_me_about_yourself"
        ]

        # status filter
        unanswered = api_client.get(
            "/api/questions", {"status": "unanswered"}
        ).json()
        assert [r["semantic_key"] for r in unanswered["questions"]] == ["weakness"]

        # alpha sort orders by question text (legacy behavior)
        alpha = api_client.get("/api/questions", {"sort": "alpha"}).json()
        assert [r["semantic_key"] for r in alpha["questions"]] == [
            "weakness",  # "Biggest weakness?"
            "tell_me_about_yourself",  # "Tell me about yourself."
        ]

    def test_create_update_delete_lifecycle(self, api_client):
        created = api_client.post(
            "/api/questions",
            json.dumps(
                {
                    "semantic_key": "relocate_willingness",
                    "question": "Are you willing to relocate?",
                    "answer": "Yes, within the EU.",
                    "aliases": ["relocation"],
                    "keywords": ["relocate"],
                    "category": "logistics",
                }
            ),
            content_type="application/json",
        )
        assert created.status_code == 201
        body = created.json()
        assert body["answer_status"] == "answered"
        assert body["aliases"] == ["relocation"]
        qid = body["id"]

        dup = api_client.post(
            "/api/questions",
            json.dumps(
                {"semantic_key": "relocate_willingness", "question": "dup?"}
            ),
            content_type="application/json",
        )
        assert dup.status_code == 409

        updated = api_client.put(
            f"/api/questions/{qid}",
            json.dumps(
                {
                    "semantic_key": "relocate_willingness",
                    "question": "Would you relocate?",
                    "aliases": ["moving"],
                    "keywords": [],
                }
            ),
            content_type="application/json",
        )
        assert updated.status_code == 200
        body = updated.json()
        assert body["question"] == "Would you relocate?"
        assert body["answer_status"] == "unanswered"  # answer cleared
        assert body["aliases"] == ["moving"]  # replaced wholesale
        assert body["has_embedding"] is False  # invalidated by text change

        deleted = api_client.delete(f"/api/questions/{qid}")
        assert deleted.status_code == 200
        assert deleted.json()["deleted"] == qid

        missing = api_client.put(
            f"/api/questions/{qid}",
            json.dumps({"semantic_key": "x", "question": "y"}),
            content_type="application/json",
        )
        assert missing.status_code == 404


# ============================================================
# HITL: /api/questions/pending, /answer, /pending/<key>, /index/status
# ============================================================


@pytest.mark.django_db
class TestHitlViews:
    KNOWLEDGE_DOC = {
        "version": 2,
        "answers": {
            "authorized_to_work": {
                "question": "Are you authorized to work?",
                "answer": "Yes",
                "answer_status": "answered",
            },
            "salary_expectations": {
                "question": "Salary expectations?",
                "answer": "",
                "answer_status": "unanswered",
            },
        },
        "unknown_questions": {
            "visa": {
                "question": "Do you need visa sponsorship?",
                "times_seen": 3,
                "last_seen": "2099-01-01T00:00:00Z",
                "suggested_answer": "No",
                "metadata": {"kind": "text", "reason": "unknown"},
                "status": "needs_resolution",
            },
            "relocate": {
                "question": "Willing to relocate?",
                "times_seen": 1,
                "status": "dismissed",
            },
        },
    }

    def test_pending_aggregates_and_excludes_resolved(
        self, api_client, knowledge_paths
    ):
        knowledge, _index = knowledge_paths
        knowledge.write_text(json.dumps(self.KNOWLEDGE_DOC), encoding="utf-8")

        d = api_client.get("/api/questions/pending").json()
        keys = [q["key"] for q in d["questions"]]
        # dismissed 'relocate' and resolved 'authorized_to_work' excluded;
        # unknown record sorts first (higher ask count than the placeholder)
        assert keys == ["visa", "salary_expectations"]
        visa = d["questions"][0]
        assert visa["asked_count"] == 3
        assert visa["kind"] == "text"
        assert visa["suggested_answer"] == "No"
        assert visa["sources"] == ["unknown_question"]
        assert d["questions"][1]["sources"] == ["knowledge_answer"]

    def test_answer_by_question_text_stamps_entry(
        self, api_client, knowledge_paths
    ):
        knowledge, _index = knowledge_paths
        knowledge.write_text(json.dumps(self.KNOWLEDGE_DOC), encoding="utf-8")

        resp = api_client.post(
            "/api/questions/answer",
            json.dumps({"question": "Salary expectations?", "answer": "$120k"}),
            content_type="application/json",
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["saved"] is True
        assert body["key"] == "salary_expectations"

        saved = json.loads(knowledge.read_text(encoding="utf-8"))
        entry = saved["answers"]["salary_expectations"]
        assert entry["answer"] == "$120k"
        assert entry["answer_status"] == "answered"

        # it disappears from the pending list afterwards
        d = api_client.get("/api/questions/pending").json()
        assert [q["key"] for q in d["questions"]] == ["visa"]

    def test_answer_validation(self, api_client, knowledge_paths):
        knowledge, _index = knowledge_paths
        knowledge.write_text(json.dumps(self.KNOWLEDGE_DOC), encoding="utf-8")

        empty = api_client.post(
            "/api/questions/answer",
            json.dumps({"key": "visa", "answer": "   "}),
            content_type="application/json",
        )
        assert empty.status_code == 400

        unknown = api_client.post(
            "/api/questions/answer",
            json.dumps({"key": "does_not_exist", "answer": "x"}),
            content_type="application/json",
        )
        assert unknown.status_code == 404

    def test_dismiss_marks_in_place_then_404(self, api_client, knowledge_paths):
        knowledge, _index = knowledge_paths
        knowledge.write_text(json.dumps(self.KNOWLEDGE_DOC), encoding="utf-8")

        first = api_client.delete("/api/questions/pending/visa")
        assert first.status_code == 200
        saved = json.loads(knowledge.read_text(encoding="utf-8"))
        assert saved["unknown_questions"]["visa"]["status"] == "dismissed"
        assert "dismissed_at" in saved["unknown_questions"]["visa"]

        again = api_client.delete("/api/questions/pending/visa")
        assert again.status_code == 404

    def test_index_status_stale_logic(self, api_client, knowledge_paths):
        knowledge, index = knowledge_paths

        # neither file exists
        d = api_client.get("/api/questions/index/status").json()
        assert d == {
            "index_exists": False,
            "index_stale": False,
            "last_built_at": None,
            "knowledge_updated_at": None,
        }

        # knowledge written after the (missing) index -> stale
        knowledge.write_text(json.dumps(self.KNOWLEDGE_DOC), encoding="utf-8")
        d = api_client.get("/api/questions/index/status").json()
        assert d["index_exists"] is False
        assert d["index_stale"] is True

        # index rebuilt afterwards -> fresh
        index.write_text("{}", encoding="utf-8")
        d = api_client.get("/api/questions/index/status").json()
        assert d["index_exists"] is True
        assert d["index_stale"] is False


# ============================================================
# Dashboard UI page
# ============================================================


class TestDashboardPage:
    def test_home_renders_jinja2_page(self, api_client):
        resp = api_client.get("/")
        assert resp.status_code == 200
        html = resp.content.decode("utf-8")
        assert "JobAgent" in html
        # tabs wired to the ported API surface
        for fragment in ("Overview", "Pending Questions", "Question Bank", "Config"):
            assert fragment in html
