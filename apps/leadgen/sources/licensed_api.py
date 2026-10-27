"""Adapter for licensed professional-data providers with a public API.

This adapter talks to a provider that *documents* an API for people
search and that the operator is licensed to use (configured in
``config/leadgen.yaml``).  It is deliberately generic: the endpoint, the
field mapping and the pagination style are configuration, so no
provider-specific scraping logic lives in the code base.

Guarantees:

* the credential is read from an environment variable named in the
  config - never from the config file, never logged;
* only documented endpoints are called, one query at a time, with a
  bounded page count;
* ``429`` is turned into a rate-limit error with the provider's
  ``Retry-After`` hint, and ``401``/``403`` into an authorization
  error - the run stops instead of retrying an unauthorized request.
"""

from __future__ import annotations

import json
from typing import Any

from apps.leadgen.config import env_secret
from apps.leadgen.sources.base import (
    ContactSourceAdapter,
    FetchResult,
    RateLimitedError,
    RawContactRecord,
    SourceCapabilities,
    UnauthorizedAccessError,
    utcnow,
)


#: JSON field -> canonical record field.
DEFAULT_FIELD_MAP: dict[str, str] = {
    "id": "source_record_id",
    "first_name": "first_name",
    "last_name": "last_name",
    "full_name": "full_name",
    "name": "full_name",
    "title": "current_job_title",
    "current_title": "current_job_title",
    "job_title": "current_job_title",
    "profile_url": "profile_url",
    "linkedin_url": "profile_url",
    "company": "current_company_name",
    "current_company": "current_company_name",
    "company_name": "current_company_name",
    "company_website": "company_website",
    "website": "company_website",
    "location": "location",
    "city": "city",
    "state": "region",
    "country": "country",
    "industry": "industry",
    "employees": "employee_count_exact",
    "employee_count": "employee_count_exact",
    "company_size": "employee_count_exact",
    "jobs_url": "active_job_postings_url",
    "email": "public_professional_contact_channel",
}

_INT_FIELDS = {"employee_count_exact", "employee_count_min", "employee_count_max"}


def _dig(payload: Any, path: str) -> Any:
    """Read a dotted path out of a JSON payload."""
    node = payload
    for part in (path or "").split("."):
        if not part:
            continue
        if isinstance(node, dict):
            node = node.get(part)
        elif isinstance(node, list) and part.isdigit():
            index = int(part)
            node = node[index] if index < len(node) else None
        else:
            return None
        if node is None:
            return None
    return node


def _as_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    text = str(value).strip().replace(",", "")
    if text.isdigit():
        return int(text)
    return None


class LicensedApiAdapter(ContactSourceAdapter):
    """Query a licensed provider API for people records."""

    name = "licensed_api"
    type = "licensed_api"
    dialect = "licensed_api"
    capabilities = SourceCapabilities(
        bulk_extraction_allowed=True,
        manual_import_required=False,
        supports_pagination=True,
        requires_credentials=True,
        supports_native_filters=True,
        notes="Documented API of a licensed professional-data provider.",
    )

    # -- configuration ---------------------------------------------------
    @property
    def endpoint(self) -> str:
        return str(self.source_config.get("endpoint", ""))

    @property
    def token_env(self) -> str | None:
        return self.source_config.get("token_env")

    @property
    def field_map(self) -> dict[str, str]:
        mapping = dict(DEFAULT_FIELD_MAP)
        mapping.update(self.source_config.get("field_map", {}) or {})
        return mapping

    @property
    def results_path(self) -> str:
        return str(self.source_config.get("results_path", "results"))

    @property
    def pagination_style(self) -> str:
        return str(self.source_config.get("pagination", "page"))

    @property
    def page_size(self) -> int:
        return int(self.source_config.get("page_size", 50))

    @property
    def max_pages(self) -> int:
        return int(self.source_config.get("max_pages", 10))

    @property
    def token(self) -> str | None:
        return env_secret(self.token_env)

    # -- execution --------------------------------------------------------
    def supports_query(self, query: Any) -> bool:
        filters = getattr(query, "filters", None) or {}
        if not filters:
            return False
        # The provider must at least accept a title filter.
        return bool(filters.get("current_title"))

    def build_params(self, query: Any, *, page: int = 1, cursor: str | None = None) -> dict:
        filters = getattr(query, "filters", None) or {}
        params: dict[str, Any] = {}
        title = filters.get("current_title")
        if title:
            params["title"] = list(title) if isinstance(title, (list, tuple)) else title
        for key in ("location", "region", "industry", "company_size", "seniority"):
            value = filters.get(key)
            if value:
                params[key] = value
        query_text = getattr(query, "text", "") or ""
        if query_text:
            params["q"] = query_text
        if self.pagination_style == "page":
            params["page"] = page
            params["page_size"] = self.page_size
        elif self.pagination_style == "offset":
            params["offset"] = (page - 1) * self.page_size
            params["limit"] = self.page_size
        elif self.pagination_style == "cursor":
            if cursor:
                params["cursor"] = cursor
            params["limit"] = self.page_size
        return params

    def _request(self, params: dict) -> Any:
        try:
            import requests
        except ImportError as exc:  # pragma: no cover - requests is a dependency
            raise UnauthorizedAccessError(
                "the 'requests' package is required for the licensed_api adapter"
            ) from exc

        token = self.token
        if self.capabilities.requires_credentials and not token:
            raise UnauthorizedAccessError(
                f"credential environment variable '{self.token_env}' is not set"
            )
        headers = {"Accept": "application/json", "User-Agent": "JobAgent/leadgen"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        headers.update(self.source_config.get("headers", {}) or {})

        response = requests.get(
            self.endpoint,
            params=params,
            headers=headers,
            timeout=float(self.source_config.get("timeout", 30)),
        )
        if response.status_code in (401, 403):
            raise UnauthorizedAccessError(
                f"source '{self.name}' refused the request (HTTP {response.status_code})"
            )
        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After")
            raise RateLimitedError(
                f"source '{self.name}' rate limited",
                retry_after=float(retry_after) if retry_after else None,
            )
        if response.status_code >= 400:
            raise UnauthorizedAccessError(
                f"source '{self.name}' returned HTTP {response.status_code}"
            )
        try:
            return response.json()
        except (ValueError, json.JSONDecodeError) as exc:
            raise UnauthorizedAccessError(
                f"source '{self.name}' returned a non-JSON response"
            ) from exc

    def _records_from(self, payload: Any) -> list[dict]:
        rows = _dig(payload, self.results_path)
        if rows is None:
            rows = _dig(payload, "data.results") or _dig(payload, "data") or []
        if isinstance(rows, dict):
            rows = [rows]
        if not isinstance(rows, list):
            return []
        return [row for row in rows if isinstance(row, dict)]

    def _to_record(self, row: dict) -> RawContactRecord:
        values: dict[str, Any] = {}
        for json_key, canonical in self.field_map.items():
            if json_key in row:
                values[canonical] = row.get(json_key)
        full_name = values.get("full_name") or " ".join(
            part for part in (values.get("first_name"), values.get("last_name")) if part
        )
        exact = _as_int(values.get("employee_count_exact"))
        source_record_id = str(values.get("source_record_id") or values.get("profile_url") or full_name)
        return RawContactRecord(
            source_name=self.name,
            source_record_id=source_record_id,
            full_name=str(full_name or ""),
            current_job_title=str(values.get("current_job_title") or ""),
            profile_url=str(values.get("profile_url") or ""),
            current_company_name=str(values.get("current_company_name") or ""),
            company_website=str(values.get("company_website") or ""),
            location=str(values.get("location") or ""),
            city=str(values.get("city") or ""),
            region=str(values.get("region") or ""),
            country=str(values.get("country") or ""),
            industry=str(values.get("industry") or ""),
            employee_count_exact=exact,
            active_job_postings_url=str(values.get("active_job_postings_url") or ""),
            public_professional_contact_channel=str(
                values.get("public_professional_contact_channel") or ""
            ),
            permission_basis=self.permission_basis,
            source_url=str(values.get("profile_url") or ""),
            observed_at=utcnow(),
            raw=row,
        )

    def _fetch(self, query: Any) -> FetchResult:
        result = FetchResult()
        cursor: str | None = None
        for page in range(1, self.max_pages + 1):
            params = self.build_params(query, page=page, cursor=cursor)
            payload = self._request(params)
            rows = self._records_from(payload)
            result.pages_fetched += 1
            for row in rows:
                result.records.append(self._to_record(row))
            if len(rows) < self.page_size:
                break
            if self.pagination_style == "cursor":
                cursor = _dig(payload, "meta.next_cursor") or _dig(payload, "next_cursor")
                if not cursor:
                    break
        result.checkpoint = {"cursor": cursor, "pages_fetched": result.pages_fetched}
        return result

    def fetch(self, query: Any, *, dry_run: bool = False) -> FetchResult:
        """Fetch a page of records, with bounded retries and backoff."""
        self.assert_can_execute()
        if dry_run:
            params = self.build_params(query)
            return FetchResult(checkpoint={"dry_run": True, "params": params})
        return self.policy.run(lambda: self._fetch(query))
