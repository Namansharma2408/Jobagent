"""Self-adjusting daily submission cap."""

from __future__ import annotations

from datetime import date, timedelta

from apps.pacing.daily_cap import DailyCap, _DEFAULTS

D0 = date(2026, 12, 1)


def _cap(tmp_path, day):
    return DailyCap.load("linkedin", path=tmp_path / "caps.json", today=day, settings={**_DEFAULTS, "enabled": True})


def _submit(cap, n):
    for _ in range(n):
        cap.record_submission()


def test_starts_at_start_cap_and_counts(tmp_path):
    cap = _cap(tmp_path, D0)
    assert cap.cap == 20 and cap.remaining() == 20
    _submit(cap, 3)
    assert _cap(tmp_path, D0).remaining() == 17  # persisted


def test_full_clean_day_grows_the_cap(tmp_path):
    _submit(_cap(tmp_path, D0), 20)
    assert _cap(tmp_path, D0 + timedelta(days=1)).cap == 24


def test_partial_day_keeps_the_cap(tmp_path):
    _submit(_cap(tmp_path, D0), 7)
    assert _cap(tmp_path, D0 + timedelta(days=1)).cap == 20


def test_limit_hit_stops_today_and_sets_80_percent(tmp_path):
    cap = _cap(tmp_path, D0)
    _submit(cap, 15)
    cap.record_limit_hit()
    assert cap.remaining() == 0
    nxt = _cap(tmp_path, D0 + timedelta(days=1))
    assert nxt.cap == 12 and nxt.state["limit_seen"] == 15


def test_growth_never_passes_80_percent_of_a_known_limit(tmp_path):
    cap = _cap(tmp_path, D0)
    _submit(cap, 15)
    cap.record_limit_hit()
    day = D0
    for _ in range(5):
        day += timedelta(days=1)
        cap = _cap(tmp_path, day)
        _submit(cap, cap.cap)
    assert _cap(tmp_path, day + timedelta(days=1)).cap == 12


def test_hit_before_any_submission_does_not_record_a_limit(tmp_path):
    cap = _cap(tmp_path, D0)
    cap.record_limit_hit()
    nxt = _cap(tmp_path, D0 + timedelta(days=1))
    assert nxt.state["limit_seen"] is None and nxt.cap == 5  # min_cap


def test_disabled_cap_is_unlimited(tmp_path):
    cap = DailyCap.load("linkedin", path=tmp_path / "c.json", today=D0, settings={**_DEFAULTS, "enabled": False})
    assert cap.remaining() > 1000


def test_daily_limit_text_is_a_pause_signal():
    from apps.pacing.linkedin import LinkedInEvent, classify_linkedin_text

    text = "You've reached the Easy Apply application limit for today. Save this job and apply tomorrow."
    assert classify_linkedin_text(text).event is LinkedInEvent.EASY_APPLY_PAUSE
