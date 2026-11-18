from __future__ import annotations

import base64
import gzip
import json
import zlib
from dataclasses import dataclass
from typing import Any
from urllib.parse import parse_qs, urlencode

DEFAULT_DIRECTORY_URL = "https://www.workatastartup.com/companies"
ALGOLIA_HOST_MARKER = "algolia.net/1/indexes/"
EXPECTED_INDEX = "WaaSPublicCompanyJob_created_at_desc_production"
ALGOLIA_MAX_PAGES = 100

_REPLAY_EXCLUDED_HEADERS = {
    "accept-encoding",
    "connection",
    "content-length",
    "content-encoding",
    "host",
    "transfer-encoding",
}


class WaasAlgoliaError(RuntimeError):
    """Raised when Work at a Startup Algolia discovery fails."""


@dataclass(frozen=True)
class AlgoliaDirectoryResult:
    company_ids: tuple[int, ...]
    total_hits: int
    pages_fetched: int
    page_limit_reached: bool
    notes: tuple[str, ...] = ()


def _decode_request_body(request: Any) -> tuple[str, dict[str, str]]:
    """Read a Playwright request body without its lossy text accessor."""
    try:
        headers = {
            str(k).lower(): str(v)
            for k, v in request.headers.items()
        }
        raw = request.post_data_buffer
    except Exception as exc:
        raise WaasAlgoliaError(
            f"Could not read Algolia request bytes: "
            f"{type(exc).__name__}: {exc}"
        ) from exc

    if not raw:
        raise WaasAlgoliaError(
            "Captured Algolia POST request has an empty body."
        )

    body = bytes(raw)
    encoding = headers.get("content-encoding", "").strip().lower()

    try:
        if encoding in {"gzip", "x-gzip"} or body.startswith(b"\x1f\x8b"):
            body = gzip.decompress(body)

        elif encoding == "deflate":
            try:
                body = zlib.decompress(body)
            except zlib.error:
                body = zlib.decompress(body, -zlib.MAX_WBITS)

        elif encoding not in {"", "identity"}:
            raise WaasAlgoliaError(
                f"Unsupported Algolia content-encoding: {encoding!r}."
            )

        # Handle base64-encoded gzip payloads if encountered.
        if not body.lstrip().startswith((b"{", b"[")):
            try:
                candidate = base64.b64decode(body, validate=True)

                if candidate.startswith(b"\x1f\x8b"):
                    body = gzip.decompress(candidate)

            except (ValueError, gzip.BadGzipFile, zlib.error):
                pass

        decoded = body.decode("utf-8")
        payload = json.loads(decoded)

        if not isinstance(payload, dict):
            raise WaasAlgoliaError(
                "Algolia request JSON must be an object."
            )

        return decoded, headers

    except WaasAlgoliaError:
        raise

    except (
        UnicodeDecodeError,
        json.JSONDecodeError,
        OSError,
        zlib.error,
    ) as exc:
        raise WaasAlgoliaError(
            "Could not decode the captured Algolia request body as JSON "
            f"(content-encoding={encoding or 'identity'}): "
            f"{type(exc).__name__}."
        ) from exc


def _replay_headers(headers: dict[str, str]) -> dict[str, str]:
    """Keep application/auth headers while dropping stale transport headers."""
    return {
        key: value
        for key, value in headers.items()
        if key not in _REPLAY_EXCLUDED_HEADERS
    }


def _replace_page(body: str, page_number: int) -> str:
    payload = json.loads(body)
    requests = payload.get("requests")

    if not isinstance(requests, list) or not requests:
        raise WaasAlgoliaError(
            "Unexpected Algolia request structure."
        )

    params = requests[0].get("params")

    if not isinstance(params, str):
        raise WaasAlgoliaError(
            "Algolia request has no params string."
        )

    parsed = parse_qs(params, keep_blank_values=True)
    parsed["page"] = [str(page_number)]

    requests[0]["params"] = urlencode(
        parsed,
        doseq=True,
        safe="[](),",
    )

    return json.dumps(payload, separators=(",", ":"))


def _extract_ids(
    response_data: dict[str, Any],
) -> tuple[list[int], dict[str, Any]]:
    results = response_data.get("results")

    if not isinstance(results, list) or not results:
        raise WaasAlgoliaError(
            "Algolia returned no results."
        )

    result = results[0]
    hits = result.get("hits", [])

    ids = [
        hit["company_id"]
        for hit in hits
        if isinstance(hit, dict)
        and isinstance(hit.get("company_id"), int)
        and hit["company_id"] > 0
    ]

    return ids, result


def discover_company_ids(
    page,
    *,
    directory_url: str = DEFAULT_DIRECTORY_URL,
    limit: int | None = None,
    wait_ms: int = 8000,
) -> AlgoliaDirectoryResult:
    """Discover unique company IDs from the authenticated live directory."""

    if limit is not None and limit < 0:
        raise ValueError("limit must be >= 0")

    if limit == 0:
        return AlgoliaDirectoryResult(
            company_ids=(),
            total_hits=0,
            pages_fetched=0,
            page_limit_reached=False,
            notes=(
                "Requested limit is zero; no directory requests were made.",
            ),
        )

    captured_requests: list[dict[str, Any]] = []
    captured_responses: list[Any] = []

    def on_request(request):
        try:
            request_url = request.url
            request_method = request.method
        except Exception:
            return

        # Broaden capture temporarily: don't assume the old index name.
        if "algolia.net" not in request_url.lower() or request_method != "POST":
            return

        try:
            body, headers = _decode_request_body(request)
            payload = json.loads(body)
            requests = payload.get("requests", [])

            index_names = [
                item.get("indexName")
                for item in requests
                if isinstance(item, dict) and item.get("indexName")
            ]

            print(
                "[WAAS ALGOLIA DEBUG]",
                "captured_url=", request_url.split("?")[0],
                "indexes=", index_names,
            )

            captured_requests.append({
                "url": request_url,
                "body": body,
                "headers": _replay_headers(headers),
                "index_names": index_names,
            })

        except Exception as exc:
            print(
                "[WAAS ALGOLIA DEBUG]",
                "request_decode_error=",
                f"{type(exc).__name__}: {exc}",
                "url=",
                request_url.split("?")[0],
            )
            captured_requests.append({
                "url": request_url,
                "error": str(exc),
            })

    def on_response(response):
        if ALGOLIA_HOST_MARKER not in response.url.lower():
            return

        try:
            request = response.request

            if request.method != "POST":
                return

            captured_responses.append({
                "url": response.url,
                "request_url": request.url,
                "response": response,
            })

        except Exception:
            return

    page.on("request", on_request)
    page.on("response", on_response)

    try:
        current_url = page.url
        current_html = page.content()

        is_loaded_directory = (
            "www.workatastartup.com/companies" in current_url
            and "jobs/public/pages/CompaniesV3Page" in current_html
        )

        if is_loaded_directory:
            page.reload(wait_until="domcontentloaded")
        else:
            page.goto(
                directory_url,
                wait_until="domcontentloaded",
            )

        page.wait_for_timeout(wait_ms)

        if not captured_requests:
            raise WaasAlgoliaError(
                "No Algolia POST request was observed. "
                "Check whether the Companies directory loaded and whether "
                "the page is making Algolia requests."
            )

        decode_errors = [
            item["error"]
            for item in captured_requests
            if item.get("error")
        ]

        valid_requests = [
            item
            for item in captured_requests
            if not item.get("error")
        ]

        matching_requests = [
            item
            for item in valid_requests
            if EXPECTED_INDEX in item.get("index_names", [])
        ]

        if not matching_requests:
            observed_indexes = sorted({
                index
                for item in valid_requests
                for index in item.get("index_names", [])
            })

            raise WaasAlgoliaError(
                "Algolia requests were observed, but none matched the expected "
                f"index {EXPECTED_INDEX!r}. Observed indexes: {observed_indexes}. "
                f"Decode errors: {decode_errors[:3]}"
            )

        template = matching_requests[0]

        if template.get("error"):
            raise WaasAlgoliaError(template["error"])

        initial_data = None

        # Match the response to the captured request rather than accepting
        # an unrelated Algolia response.
        for item in reversed(captured_responses):
            if item["request_url"] != template["url"]:
                continue

            try:
                data = item["response"].json()

                if (
                    isinstance(data, dict)
                    and data.get("results")
                ):
                    initial_data = data
                    break

            except Exception:
                continue

        if initial_data is None:
            raise WaasAlgoliaError(
                "The matching Algolia request was captured, but its JSON "
                "response was not observed."
            )

        first_ids, metadata = _extract_ids(initial_data)

        total_hits = int(metadata.get("nbHits", 0))
        nb_pages = int(metadata.get("nbPages", 0))

        available_pages = min(
            nb_pages,
            ALGOLIA_MAX_PAGES,
        )

        company_ids: list[int] = []
        pages_fetched = 0

        def add_unique(values: list[int]) -> None:
            seen = set(company_ids)

            for value in values:
                if value not in seen:
                    company_ids.append(value)
                    seen.add(value)

        for page_number in range(available_pages):

            if page_number == 0:
                ids = first_ids

            else:
                body = _replace_page(
                    template["body"],
                    page_number,
                )

                response = page.request.post(
                    template["url"],
                    data=body.encode("utf-8"),
                    headers=template["headers"],
                    timeout=30_000,
                )

                if response.status != 200:
                    raise WaasAlgoliaError(
                        f"Algolia page {page_number} returned "
                        f"HTTP {response.status}."
                    )

                data = response.json()
                ids, result = _extract_ids(data)

                returned_page = result.get("page")

                if (
                    returned_page is not None
                    and int(returned_page) != page_number
                ):
                    raise WaasAlgoliaError(
                        f"Expected page {page_number}, "
                        f"received {returned_page!r}."
                    )

            pages_fetched += 1
            add_unique(ids)

            if limit is not None and len(company_ids) >= limit:
                company_ids = company_ids[:limit]
                break

            if not ids:
                break

        page_limit_reached = (
            nb_pages > ALGOLIA_MAX_PAGES
            and pages_fetched >= ALGOLIA_MAX_PAGES
            and (
                limit is None
                or len(company_ids) < limit
            )
        )

        notes: list[str] = []

        if page_limit_reached:
            notes.append(
                f"Algolia pagination reached its {ALGOLIA_MAX_PAGES}-page "
                "ceiling; additional indexed jobs may remain."
            )

        if limit is not None and len(company_ids) >= limit:
            notes.append(
                f"Requested limit of {limit} unique companies reached."
            )

        if not company_ids and total_hits > 0:
            raise WaasAlgoliaError(
                "Algolia returned indexed job hits but no usable "
                "company IDs; the response schema may have changed."
            )

        return AlgoliaDirectoryResult(
            company_ids=tuple(company_ids),
            total_hits=total_hits,
            pages_fetched=pages_fetched,
            page_limit_reached=page_limit_reached,
            notes=tuple(notes),
        )

    finally:
        try:
            page.remove_listener("request", on_request)
            page.remove_listener("response", on_response)
        except Exception:
            pass
