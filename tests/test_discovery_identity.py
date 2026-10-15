from apps.discovery.identity import (
    canonicalize_url,
    content_hash,
    job_identity,
)


def test_canonicalize_url_strips_tracking_params():
    url = "https://Example.com/jobs/123/?utm_source=li&utm_medium=x&id=42"
    assert canonicalize_url(url) == "https://example.com/jobs/123?id=42"


def test_canonicalize_url_strips_fragment_and_trailing_slash():
    assert (
        canonicalize_url("https://example.com/jobs/123/#apply")
        == "https://example.com/jobs/123"
    )


def test_identity_prefers_external_id():
    a = job_identity("linkedin", "123", "https://x/jobs/123")
    b = job_identity("linkedin", "123", "https://x/jobs/456")
    assert a == b


def test_identity_differs_per_provider():
    a = job_identity("linkedin", "123", "https://x/jobs/123")
    b = job_identity("indeed", "123", "https://x/jobs/123")
    assert a != b


def test_content_hash_stable():
    assert content_hash(" hello ") == content_hash("hello")
    assert content_hash("a") != content_hash("b")
