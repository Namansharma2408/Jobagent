import pytest

from apps.jobboards.boards.indeed_filters import IndeedSearchFilters


def test_valid_filters():
    f = IndeedSearchFilters(keywords="python", location="Remote", remote_only=True, max_pages=2)
    assert f.to_search_url_params() == {"q": "python", "l": "Remote"}


def test_missing_both_raises():
    with pytest.raises(ValueError):
        IndeedSearchFilters(keywords="", location="")


def test_invalid_max_pages_raises():
    with pytest.raises(ValueError):
        IndeedSearchFilters(keywords="x", max_pages=0)
    with pytest.raises(ValueError):
        IndeedSearchFilters(keywords="x", max_pages=11)


def test_from_iterable():
    f = IndeedSearchFilters.from_iterable(["a", "b"], "US")
    assert f.keywords == "a, b"
    assert f.location == "US"
