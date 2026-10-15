"""Company sources for ATS discovery.

Two sources, same :class:`ATSCompany` shape:

1. :class:`apps.discovery.models.ATSCompany` rows (admin-editable,
   durable ``last_discovered_at``) — preferred.
2. The verified-boards dataset (``data/career_sources/cleaned/*.json``
   + ``config/ats_config.json``) — the same source the legacy
   ``apps.jobboards.boards.ats`` streamer reads, reused here so ATS
   companies do not need to be re-declared.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from apps.discovery.ats.types import ATSCompany

logger = logging.getLogger(__name__)

DEFAULT_DATASET = Path("data/career_sources/cleaned/top_companies.json")
DEFAULT_CONFIG = Path("config/ats_config.json")


def load_enabled_companies(
    *,
    limit: int | None = None,
    provider: str | None = None,
) -> list[ATSCompany]:
    """Load enabled companies from the DB model."""
    from apps.discovery.models import ATSCompany as ATSCompanyModel

    queryset = ATSCompanyModel.objects.filter(enabled=True).order_by("name")
    if provider:
        queryset = queryset.filter(ats_provider=provider.strip().lower())
    rows = list(queryset[:limit] if limit else queryset)
    return [
        ATSCompany(
            name=row.name,
            ats_provider=row.ats_provider,
            ats_identifier=row.ats_identifier,
            careers_url=row.careers_url or "",
            enabled=row.enabled,
        )
        for row in rows
    ]


def load_companies_from_dataset(
    dataset_path: Path | str = DEFAULT_DATASET,
    config_path: Path | str = DEFAULT_CONFIG,
) -> list[ATSCompany]:
    """Build company entries from the verified-boards dataset + ATS config.

    Mirrors ``apps.jobboards.boards.ats.load_verified_boards`` so both
    readers agree on which boards are enabled.
    """
    dataset_path = Path(dataset_path)
    config_path = Path(config_path)
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        logger.warning("[ats] could not read ATS config %s: %s", config_path, exc)
        return []
    try:
        data = json.loads(dataset_path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        logger.warning("[ats] could not read dataset %s: %s", dataset_path, exc)
        return []

    enabled = set(config.get("enabled_providers", ["greenhouse", "lever", "ashby"]))
    min_jobs = int(config.get("min_board_jobs", 5))
    companies: list[ATSCompany] = []
    for company in data if isinstance(data, list) else []:
        if not isinstance(company, dict):
            continue
        for board in company.get("verified_boards", []) or []:
            if not isinstance(board, dict):
                continue
            if board.get("provider") not in enabled:
                continue
            if int(board.get("job_count", 0) or 0) < min_jobs:
                continue
            token = str(board.get("token") or "").strip()
            if not token:
                continue
            companies.append(
                ATSCompany(
                    name=str(company.get("name") or token),
                    ats_provider=str(board["provider"]),
                    ats_identifier=token,
                    enabled=True,
                )
            )
    companies.sort(key=lambda c: (c.ats_provider, c.name))
    return companies


def describe_company(company: ATSCompany) -> dict[str, Any]:
    return {
        "company": company.name,
        "ats_provider": company.ats_provider,
        "ats_identifier": company.ats_identifier,
    }
