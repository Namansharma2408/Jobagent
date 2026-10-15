from apps.applications.harvest import (
    classify_category,
    classify_scope,
    normalize_options,
    normalize_question,
    priority_for,
    variant_key,
)


def test_normalize_question_basic():
    assert normalize_question("What is your current location?") == "current location"
    assert normalize_question("Where are you currently located?") == "current location"
    assert normalize_question("  Current   Location  ") == "current location"


def test_normalize_options_sorted():
    assert normalize_options(["Yes", " no ", "MAYBE"]) == ["maybe", "no", "yes"]


def test_variant_key_distinguishes_options():
    a = variant_key("what is your notice period", "select", ["30 days", "60 days"])
    b = variant_key("what is your notice period", "select", ["immediate", "15 days"])
    assert a != b
    assert variant_key("what is your notice period", "select", ["30 days", "60 days"]) == a


def test_category_mapping():
    assert classify_category("What is your notice period?") == "AVAILABILITY"
    assert classify_category("Are you legally authorized to work in the United States?") == "WORK_AUTHORIZATION"
    assert classify_category("Will you require sponsorship?") == "SPONSORSHIP"
    assert classify_category("How many years of React experience do you have?") == "EXPERIENCE"


def test_scope_mapping():
    assert classify_scope("What is your notice period?") == "profile"
    assert classify_scope("Why are you interested in this position?") == "job_specific"
    assert classify_scope("Describe your hands-on experience with Lovable") == "reusable"


def test_priority_thresholds():
    assert priority_for(50) == "P0"
    assert priority_for(9) == "P1"
    assert priority_for(3) == "P2"
    assert priority_for(1) == "P3"
