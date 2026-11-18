
from apps.applications.scoring.indeed_eligibility import evaluate, MATCH, REJECT, REVIEW, UNKNOWN


def test_match_with_unknowns_retained():
    job = {"title": "Software Engineer", "location": "Remote", "experience_years": None, "sponsorship": None, "posted_days_ago": None}
    r = evaluate(job)
    assert r.decision in (MATCH, REVIEW, UNKNOWN)
    assert "experience_unknown_retained" in r.reasons
    assert "sponsorship_unknown_retained" in r.reasons


def test_reject_high_experience():
    job = {"title": "Software Engineer", "location": "Remote", "experience_years": 10, "sponsorship": True, "posted_days_ago": 1}
    r = evaluate(job)
    assert r.decision == REJECT


def test_reject_sponsorship_false():
    job = {"title": "Backend Engineer", "location": "Remote", "experience_years": 1, "sponsorship": False, "posted_days_ago": 2}
    r = evaluate(job)
    assert r.decision == REJECT


def test_unknown_sponsorship_not_negative():
    job = {"title": "Python Developer", "location": "Remote", "experience_years": 1, "sponsorship": None, "posted_days_ago": 2}
    r = evaluate(job)
    assert r.decision != REJECT
    assert "sponsorship_unknown_retained" in r.reasons
