"""Tests for core/outreach/linkedin_hr.py (no network)."""

import json

import pytest

from apps.outreach.linkedin_hr import (
    DEFAULT_TEMPLATE,
    MAX_NOTE_LENGTH,
    LinkedInHROutreacher,
    OutreachLogger,
)

from fakes import FakeElement, FakePage


PROFILE = {
    "full_name": "Naman Patel",
    "headline": "backend",
    "skills": ["python", "sql", "aws", "docker"],
    "outreach_template": (
        "Hi {hr_name}, I'm {my_name}, a {role} developer. "
        "I like {skills} and saw {company} roles."
    ),
}


def make_outreacher(page, profile=None, tmp_path=None, max_messages=10):
    kwargs = {
        "page": page,
        "profile": profile or dict(PROFILE),
        "max_messages_per_run": max_messages,
        "delay_range": (0.0, 0.0),
    }
    if tmp_path is not None:
        kwargs["log_path"] = tmp_path / "outreach_log.json"
    return LinkedInHROutreacher(**kwargs)


def hr_card(name, profile_path, headline="Talent @ Acme"):
    return FakeElement(
        tag="div",
        children={
            "span.entity-result__title-text a span[aria-hidden='true'], "
            ".entity-result__title-text a span:first-child": [
                FakeElement(tag="span", text=name)
            ],
            ".entity-result__primary-subtitle": [
                FakeElement(tag="div", text=headline)
            ],
            ".entity-result__secondary-subtitle": [
                FakeElement(tag="div", text="New York, NY")
            ],
            "a[href*='/in/']": [
                FakeElement(
                    tag="a", attrs={"href": profile_path}
                )
            ],
        },
    )


CARDS_SELECTOR = (
    "div.entity-result, li.reusable-search__result-container"
)


# ============================================================
# Template rendering
# ============================================================


class TestRenderNote:
    def test_placeholders_substituted(self, tmp_path):
        page = FakePage()
        out = make_outreacher(page, tmp_path=tmp_path)

        note = out._render_note(
            person={"name": "Jane Doe"},
            company="Acme",
            role="python",
        )

        assert "Hi Jane," in note
        assert "Naman Patel" in note
        assert "python developer" in note
        assert "Acme" in note
        assert "python, sql, aws" in note
        assert "{" not in note and "}" not in note

    def test_hr_name_falls_back_to_there(self, tmp_path):
        page = FakePage()
        out = make_outreacher(
            page,
            profile={"full_name": "X Y", "outreach_template": "Hi {hr_name}!"},
            tmp_path=tmp_path,
        )
        note = out._render_note(person={"name": ""}, company="c", role="r")
        assert note == "Hi there!"

    def test_long_note_truncated_with_ellipsis(self, tmp_path):
        profile = dict(PROFILE)
        profile["outreach_template"] = (
            "Hello {hr_name}, about {role} at {company} with {skills}. "
            + "filler text " * 60
        )
        page = FakePage()
        out = make_outreacher(page, profile=profile, tmp_path=tmp_path)

        note = out._render_note(
            person={"name": "Jane"}, company="Acme", role="dev"
        )

        assert len(note) == MAX_NOTE_LENGTH
        assert note.endswith("…")

    def test_missing_template_uses_default(self, tmp_path):
        page = FakePage()
        out = make_outreacher(
            page,
            profile={"full_name": "N P"},
            tmp_path=tmp_path,
        )

        note = out._render_note(
            person={"name": "Jane Smith"},
            company="Acme",
            role="backend",
        )

        expected = DEFAULT_TEMPLATE.format(
            hr_name="Jane",
            my_name="N P",
            role="backend",
            company="Acme",
            skills="",
        )
        assert note == expected
        assert "Hi Jane," in note

    def test_bad_placeholder_falls_back_to_default(self, tmp_path):
        profile = dict(PROFILE)
        profile["outreach_template"] = "Hi {hr_name} from {no_such_key}"
        page = FakePage()
        out = make_outreacher(page, profile=profile, tmp_path=tmp_path)

        note = out._render_note(
            person={"name": "Jane"}, company="Acme", role="r"
        )

        assert "{no_such_key}" not in note
        assert "Hi Jane" in note
        assert "I'm Naman Patel" in note  # DEFAULT_TEMPLATE content

    def test_name_from_first_last_when_full_name_missing(self, tmp_path):
        page = FakePage()
        out = make_outreacher(
            page,
            profile={"first_name": "Ada", "last_name": "Lovelace"},
            tmp_path=tmp_path,
        )
        assert out.my_name == "Ada Lovelace"


# ============================================================
# search_hr
# ============================================================


class TestSearchHr:
    def test_builds_correct_people_search_url(self, tmp_path):
        page = FakePage()
        out = make_outreacher(page, tmp_path=tmp_path)

        results = out.search_hr("Acme Corp", role_hint="recruiter")

        assert results == []
        assert len(page.history) == 1
        url = page.history[0][0]
        assert url.startswith(
            "https://www.linkedin.com/search/results/people/"
        )
        assert "keywords=recruiter%20Acme%20Corp" in url
        assert "origin=GLOBAL_SEARCH_HEADER" in url

    def test_parses_candidates_and_skips_already_contacted(self, tmp_path):
        log_file = tmp_path / "outreach_log.json"
        contacted_url = "https://www.linkedin.com/in/janedoe/"
        log_file.write_text(
            json.dumps(
                [
                    {
                        "profile_url": contacted_url,
                        "name": "Jane Doe",
                        "company": "Acme",
                        "status": "sent_note",
                        "timestamp": "2026-01-01T00:00:00+00:00",
                    }
                ]
            ),
            encoding="utf-8",
        )

        page = FakePage(
            elements={
                CARDS_SELECTOR: [
                    hr_card("Jane Doe", "/in/janedoe"),
                    hr_card("Bob Ray", "/in/bobray"),
                ]
            }
        )
        out = make_outreacher(page, tmp_path=tmp_path)

        results = out.search_hr("Acme")

        urls = [r["profile_url"] for r in results]
        assert contacted_url not in urls
        assert urls == ["https://www.linkedin.com/in/bobray/"]
        bob = results[0]
        assert bob["name"] == "Bob Ray"
        assert bob["headline"] == "Talent @ Acme"
        assert bob["location"] == "New York, NY"
        assert bob["connected"] is False

    def test_normalizes_profile_urls(self, tmp_path):
        page = FakePage(
            elements={
                CARDS_SELECTOR: [
                    hr_card(
                        "Cara Vane", "/in/caravane?trk=x&ref=y"
                    )
                ]
            }
        )
        out = make_outreacher(page, tmp_path=tmp_path)

        results = out.search_hr("Acme")

        assert results[0]["profile_url"] == (
            "https://www.linkedin.com/in/caravane/"
        )

    def test_non_hr_headlines_are_filtered_out(self, tmp_path):
        page = FakePage(
            elements={
                CARDS_SELECTOR: [
                    hr_card("Rita Recruiter", "/in/rita"),
                    hr_card(
                        "Eng Eng",
                        "/in/eng",
                        headline="Software Engineer at OtherCo",
                    ),
                    hr_card(
                        "Mgmt Match",
                        "/in/mgmt",
                        headline="Engineering Manager @ Acme",
                    ),
                ]
            }
        )
        out = make_outreacher(page, tmp_path=tmp_path)

        results = out.search_hr("Acme")

        urls = [r["profile_url"] for r in results]
        assert urls == [
            "https://www.linkedin.com/in/rita/",
            "https://www.linkedin.com/in/mgmt/",
        ]

    def test_empty_headline_is_filtered_out(self, tmp_path):
        page = FakePage(
            elements={
                CARDS_SELECTOR: [
                    hr_card("No Headline", "/in/nope", headline=""),
                ]
            }
        )
        out = make_outreacher(page, tmp_path=tmp_path)

        assert out.search_hr("Acme") == []

    def test_no_results_container_returns_empty(self, tmp_path):
        page = FakePage()
        out = make_outreacher(page, tmp_path=tmp_path)

        assert out.search_hr("Ghost Co") == []


# ============================================================
# run()
# ============================================================


class TestRun:
    def _make_runnable(self, tmp_path, people, max_messages):
        page = FakePage()
        out = make_outreacher(
            page, tmp_path=tmp_path, max_messages=max_messages
        )
        out._sleep = lambda: None  # strip delays

        sent_to: list[str] = []

        def fake_send(person, company, role):
            url = person["profile_url"]
            sent_to.append(url)
            # mirror the real method: record through the logger
            out.logger.record(url, person.get("name", ""), company, "sent_note")
            return "sent_note"

        out.search_hr = lambda company, role_hint="recruiter", max_results=5: (
            list(people)
        )
        out.send_connection_with_note = fake_send
        return out, sent_to

    def test_run_stops_at_max_messages_per_run(self, tmp_path):
        people = [
            {"name": f"P{i}", "profile_url": f"https://x/in/p{i}/"}
            for i in range(5)
        ]
        out, sent_to = self._make_runnable(
            tmp_path, people, max_messages=2
        )

        summary = out.run(
            companies=["Acme", "Beta"],
            role="dev",
        )

        assert summary["contacted"] == 2
        assert len(sent_to) == 2
        assert sent_to == [
            "https://x/in/p0/",
            "https://x/in/p1/",
        ]

    def test_run_skips_already_contacted(self, tmp_path):
        log_file = tmp_path / "outreach_log.json"
        log_file.write_text(
            json.dumps(
                [
                    {
                        "profile_url": "https://x/in/p0/",
                        "name": "P0",
                        "company": "Acme",
                        "status": "sent_note",
                        "timestamp": "2026-01-01T00:00:00+00:00",
                    }
                ]
            ),
            encoding="utf-8",
        )
        people = [
            {"name": "P0", "profile_url": "https://x/in/p0/"},
            {"name": "P1", "profile_url": "https://x/in/p1/"},
        ]
        out, sent_to = self._make_runnable(
            tmp_path, people, max_messages=10
        )

        summary = out.run(companies=["Acme"], role="dev")

        assert sent_to == ["https://x/in/p1/"]
        assert summary["contacted"] == 1

    def test_run_raises_runtime_error_on_captcha(self, tmp_path):
        page = FakePage(
            redirects={
                "": (
                    "https://www.linkedin.com/checkpoint/challenge?captcha=1",
                    False,
                )
            }
        )
        out = make_outreacher(page, tmp_path=tmp_path)
        out._sleep = lambda: None

        with pytest.raises(RuntimeError, match="challenge detected"):
            out.run(companies=["Acme"], role="dev")

    def test_send_connection_with_note_records_result(self, tmp_path):
        page = FakePage()
        out = make_outreacher(page, tmp_path=tmp_path)
        out._sleep = lambda: None

        # No Connect button and no message entry point -> "skipped"
        status = out.send_connection_with_note(
            person={
                "name": "Jane Doe",
                "profile_url": "https://www.linkedin.com/in/janedoe/",
            },
            company="Acme",
            role="dev",
        )

        assert status == "skipped"
        entry = out.logger._entries["https://www.linkedin.com/in/janedoe/"]
        assert entry["status"] == "skipped"
        assert entry["name"] == "Jane Doe"
        assert entry["company"] == "Acme"

    def test_send_respects_per_run_limit(self, tmp_path):
        page = FakePage()
        out = make_outreacher(page, tmp_path=tmp_path, max_messages=0)
        out._sleep = lambda: None

        status = out.send_connection_with_note(
            person={"name": "J", "profile_url": "https://x/in/j/"},
            company="c",
            role="r",
        )

        assert status == "skipped"
        assert out.logger._entries == {}


# ============================================================
# OutreachLogger
# ============================================================


class TestOutreachLogger:
    def test_atomic_write_no_tmp_leftover_and_valid_json(self, tmp_path):
        log_path = tmp_path / "logs" / "outreach_log.json"
        logger = OutreachLogger(log_path)

        logger.record("https://x/in/a/", "A", "Acme", "sent_note")

        assert log_path.exists()
        assert not log_path.with_suffix(".json.tmp").exists()
        rows = json.loads(log_path.read_text(encoding="utf-8"))
        assert len(rows) == 1
        assert rows[0]["profile_url"] == "https://x/in/a/"
        assert rows[0]["status"] == "sent_note"
        assert "timestamp" in rows[0]

    def test_dedupe_by_profile_url_keeps_latest(self, tmp_path):
        log_path = tmp_path / "outreach_log.json"
        logger = OutreachLogger(log_path)

        logger.record("https://x/in/a/", "A", "Acme", "failed")
        logger.record("https://x/in/a/", "A", "Acme", "sent_note")
        logger.record("https://x/in/b/", "B", "Beta", "pending")

        rows = json.loads(log_path.read_text(encoding="utf-8"))
        by_url = {r["profile_url"]: r for r in rows}
        assert len(rows) == 2
        assert by_url["https://x/in/a/"]["status"] == "sent_note"
        assert logger.stats() == {"sent_note": 1, "pending": 1}

    def test_already_contacted_status_semantics(self, tmp_path):
        log_path = tmp_path / "outreach_log.json"
        logger = OutreachLogger(log_path)

        logger.record("https://x/in/sent/", "S", "c", "sent_note")
        logger.record("https://x/in/pending/", "P", "c", "pending")
        logger.record("https://x/in/failed/", "F", "c", "failed")

        assert logger.already_contacted("https://x/in/sent/") is True
        assert logger.already_contacted("https://x/in/pending/") is True
        assert logger.already_contacted("https://x/in/failed/") is False
        assert logger.already_contacted("https://x/in/unknown/") is False

    def test_reload_persists_across_instances(self, tmp_path):
        log_path = tmp_path / "outreach_log.json"
        first = OutreachLogger(log_path)
        first.record("https://x/in/a/", "A", "Acme", "sent_note")

        second = OutreachLogger(log_path)
        assert second.already_contacted("https://x/in/a/") is True
        assert second.stats() == {"sent_note": 1}

    def test_corrupt_log_starts_fresh(self, tmp_path):
        log_path = tmp_path / "outreach_log.json"
        log_path.write_text("not json at all", encoding="utf-8")

        logger = OutreachLogger(log_path)

        assert logger._entries == {}
        logger.record("https://x/in/a/", "A", "c", "sent_note")
        assert logger.already_contacted("https://x/in/a/") is True

    def test_non_list_root_starts_fresh(self, tmp_path):
        log_path = tmp_path / "outreach_log.json"
        log_path.write_text('{"oops": true}', encoding="utf-8")

        logger = OutreachLogger(log_path)
        assert logger._entries == {}
