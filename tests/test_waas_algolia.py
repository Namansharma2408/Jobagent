"""Regression tests for Work at a Startup Algolia request capture."""

from __future__ import annotations

import gzip
import json
from types import SimpleNamespace

import pytest

from apps.company_intel.sources.waas_algolia import (
    EXPECTED_INDEX,
    WaasAlgoliaError,
    _decode_request_body,
    _replace_page,
    _replay_headers,
)


def _algolia_payload() -> dict:
    return {
        "requests": [
            {
                "indexName": EXPECTED_INDEX,
                "params": "query=&page=0&hitsPerPage=20",
            }
        ]
    }


def _request(body: bytes, headers: dict[str, str]):
    return SimpleNamespace(
        post_data_buffer=body,
        headers=headers,
    )


def test_decode_plain_json_request_body():
    raw = json.dumps(_algolia_payload()).encode("utf-8")

    decoded, headers = _decode_request_body(
        _request(
            raw,
            {"content-type": "application/json"},
        )
    )

    assert json.loads(decoded) == _algolia_payload()
    assert headers["content-type"] == "application/json"


def test_decode_gzip_request_body_without_text_accessor():
    raw = json.dumps(_algolia_payload()).encode("utf-8")
    compressed = gzip.compress(raw)

    decoded, headers = _decode_request_body(
        _request(
            compressed,
            {
                "content-type": "application/json",
                "content-encoding": "gzip",
            },
        )
    )

    assert json.loads(decoded) == _algolia_payload()
    assert headers["content-encoding"] == "gzip"


def test_decode_gzip_body_even_when_encoding_header_is_missing():
    raw = json.dumps(_algolia_payload()).encode("utf-8")

    decoded, _ = _decode_request_body(
        _request(gzip.compress(raw), {})
    )

    assert json.loads(decoded) == _algolia_payload()


def test_empty_body_is_reported_explicitly():
    with pytest.raises(
        WaasAlgoliaError,
        match="empty body",
    ):
        _decode_request_body(
            _request(b"", {})
        )


def test_invalid_binary_body_is_reported_explicitly():
    with pytest.raises(
        WaasAlgoliaError,
        match="decode",
    ):
        _decode_request_body(
            _request(b"\xff\xfe\x00", {})
        )


def test_replay_headers_drop_compression_and_transport_headers():
    headers = _replay_headers({
        "content-type": "application/json",
        "content-encoding": "gzip",
        "content-length": "123",
        "accept-encoding": "gzip, br",
        "x-algolia-api-key": "temporary-key",
        "x-algolia-application-id": "temporary-app",
    })

    assert headers == {
        "content-type": "application/json",
        "x-algolia-api-key": "temporary-key",
        "x-algolia-application-id": "temporary-app",
    }


def test_replace_page_changes_only_page_parameter():
    updated = json.loads(
        _replace_page(
            json.dumps(_algolia_payload()),
            3,
        )
    )

    params = updated["requests"][0]["params"]

    assert "page=3" in params
    assert "hitsPerPage=20" in params

    assert (
        updated["requests"][0]["indexName"]
        == EXPECTED_INDEX
    )