"""Centralized People-page campaign configuration.

Configuration precedence:

1. Explicit function argument for config file path
2. PEOPLE_CAMPAIGN_CONFIG environment variable
3. config/people_campaign.yaml

For individual settings:

1. PEOPLE_* environment override
2. YAML value
3. dataclass default

All values are validated strictly. In particular, invalid boolean
environment variables never silently become False.

Classifier settings (People Outreach only):

- PEOPLE_CLASSIFIER_MODE: ``rules_only`` (default, offline, no model) or
  ``rules_then_local_model`` (rules first, local Ollama fallback for
  otherwise-unresolvable profiles).
- PEOPLE_LOCAL_MODEL: Ollama model name (default ``qwen3:1.7b``).
- PEOPLE_LOCAL_MODEL_HOST: Ollama base URL (default loopback).
- PEOPLE_LOCAL_MODEL_TIMEOUT_S: per-request timeout in seconds.
- PEOPLE_LOCAL_MODEL_MIN_CONFIDENCE: minimum model confidence.
- PEOPLE_AMBIGUOUS_REQUIRES_REVIEW: flag UNKNOWN results for review.
- Legacy: PEOPLE_ZERO_SHOT_ENABLED=1 opts into the model fallback.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from apps.outreach.people_parser import normalize_company_url

_DEFAULT_PATH = Path("config") / "people_campaign.yaml"

_TRUE_VALUES = {"1", "true", "yes", "on"}
_FALSE_VALUES = {"0", "false", "no", "off"}


@dataclass(frozen=True)
class DelayRangeMs:
    min_ms: int
    max_ms: int


@dataclass(frozen=True)
class PeopleCampaignConfig:
    company_input_file: str = "data/data/people_campaign_companies.txt"
    max_targets_per_company: int = 8
    max_companies_per_run: int = 5
    max_profiles_to_visit_per_run: int = 10
    max_load_attempts: int = 6
    scrolls_per_load: int = 2
    scroll_pixels: int = 1500
    page_settle_ms: int = 800
    provider: str = "linkedin"
    enabled: bool = True
    dry_run: bool = True
    review_mode: bool = True
    connection_send_without_note: bool = True
    log_path: str = "data/people_outreach_log.json"
    pacing: dict[str, DelayRangeMs] = field(default_factory=dict)

    # Role classification (People Outreach only). The deterministic
    # keyword rules are authoritative; an optional local Ollama model only
    # resolves otherwise-ambiguous roles and can never override hard
    # safety vetoes. Default mode is rules_only: no model client is
    # created, no connection is opened, and nothing is downloaded.
    classifier_mode: str = "rules_only"
    local_model_name: str = "qwen3:1.7b"
    local_model_host: str = "http://127.0.0.1:11434"
    local_model_timeout_s: float = 10.0
    local_model_min_confidence: float = 0.70
    ambiguous_requires_review: bool = True

    # Diagnostics / provenance.
    config_path: str = str(_DEFAULT_PATH)
    company_input_source: str = "default"
    max_companies_source: str = "default"
    dry_run_source: str = "default"
    review_mode_source: str = "default"

    def delay_for(self, key: str) -> DelayRangeMs:
        return self.pacing.get(key, DelayRangeMs(0, 0))


def _parse_delay(raw: Any) -> DelayRangeMs | None:
    if isinstance(raw, dict) and "min_ms" in raw and "max_ms" in raw:
        min_ms = int(raw["min_ms"])
        max_ms = int(raw["max_ms"])

        if min_ms < 0 or max_ms < 0:
            raise ValueError("pacing delay values must be >= 0")

        if max_ms < min_ms:
            raise ValueError(
                f"pacing max_ms ({max_ms}) cannot be less than min_ms ({min_ms})"
            )

        return DelayRangeMs(min_ms, max_ms)

    if isinstance(raw, (list, tuple)) and len(raw) == 2:
        min_ms = int(raw[0])
        max_ms = int(raw[1])

        if min_ms < 0 or max_ms < 0:
            raise ValueError("pacing delay values must be >= 0")

        if max_ms < min_ms:
            raise ValueError(
                f"pacing max ({max_ms}) cannot be less than min ({min_ms})"
            )

        return DelayRangeMs(min_ms, max_ms)

    return None


def _env_bool(
    name: str,
    default: bool,
) -> tuple[bool, str]:
    value = os.getenv(name)

    if value is None:
        return default, "yaml/default"

    normalized = value.strip().lower()

    if normalized in _TRUE_VALUES:
        return True, "environment"

    if normalized in _FALSE_VALUES:
        return False, "environment"

    raise ValueError(
        f"{name} has invalid boolean value {value!r}. "
        f"Expected one of: "
        f"{sorted(_TRUE_VALUES | _FALSE_VALUES)}"
    )


def _env_int(
    name: str,
    default: int,
) -> tuple[int, str]:
    value = os.getenv(name)

    if value is None:
        return default, "yaml/default"

    try:
        return int(value), "environment"
    except ValueError as exc:
        raise ValueError(
            f"{name} has invalid integer value {value!r}"
        ) from exc


def _env_float(
    name: str,
    default: float,
) -> tuple[float, str]:
    value = os.getenv(name)

    if value is None:
        return default, "yaml/default"

    try:
        return float(value), "environment"
    except ValueError as exc:
        raise ValueError(
            f"{name} has invalid float value {value!r}"
        ) from exc


def _validate_positive_or_zero(name: str, value: int) -> None:
    if value < 0:
        raise ValueError(f"{name} must be >= 0, got {value}")


def load_people_campaign_config(
    path: str | os.PathLike[str] | None = None,
) -> PeopleCampaignConfig:
    env_path = os.getenv("PEOPLE_CAMPAIGN_CONFIG")

    resolved = Path(
        path
        or env_path
        or _DEFAULT_PATH
    ).expanduser()

    if not resolved.is_file():
        raise FileNotFoundError(
            f"People campaign config file not found: {resolved}"
        )

    raw = yaml.safe_load(
        resolved.read_text(encoding="utf-8")
    ) or {}

    if not isinstance(raw, dict):
        raise ValueError(
            f"People campaign config must contain a YAML mapping: {resolved}"
        )

    pacing: dict[str, DelayRangeMs] = {}

    for key, value in (raw.get("pacing") or {}).items():
        parsed = _parse_delay(value)
        if parsed is None:
            raise ValueError(
                f"Invalid pacing configuration for {key!r}"
            )
        pacing[str(key)] = parsed

    yaml_company_input_file = str(
        raw.get(
            "company_input_file",
            "data/data/people_campaign_companies.txt",
        )
    )

    if os.getenv("PEOPLE_COMPANY_INPUT_FILE") is not None:
        company_input_file = os.getenv("PEOPLE_COMPANY_INPUT_FILE", "")
        company_input_source = "environment"
    else:
        company_input_file = yaml_company_input_file
        company_input_source = "yaml/default"

    yaml_max_companies = int(
        raw.get("max_companies_per_run", 5)
    )

    max_companies_per_run, max_companies_source = _env_int(
        "PEOPLE_MAX_COMPANIES_PER_RUN",
        yaml_max_companies,
    )
    _validate_positive_or_zero(
        "max_companies_per_run",
        max_companies_per_run,
    )

    max_targets_per_company, _ = _env_int(
        "PEOPLE_MAX_TARGETS_PER_COMPANY",
        int(raw.get("max_targets_per_company", 8)),
    )
    _validate_positive_or_zero(
        "max_targets_per_company",
        max_targets_per_company,
    )

    max_profiles_to_visit_per_run, _ = _env_int(
        "PEOPLE_MAX_PROFILES_TO_VISIT_PER_RUN",
        int(raw.get("max_profiles_to_visit_per_run", 10)),
    )
    _validate_positive_or_zero(
        "max_profiles_to_visit_per_run",
        max_profiles_to_visit_per_run,
    )

    dry_run, dry_run_source = _env_bool(
        "PEOPLE_DRY_RUN",
        bool(raw.get("dry_run", True)),
    )

    review_mode, review_mode_source = _env_bool(
        "PEOPLE_REVIEW_MODE",
        bool(raw.get("review_mode", True)),
    )

    yaml_classifier_mode = str(
        raw.get("classifier_mode", "rules_only")
    ).strip().lower()
    if yaml_classifier_mode not in {"rules_only", "rules_then_local_model"}:
        raise ValueError(
            f"classifier_mode must be 'rules_only' or 'rules_then_local_model', "
            f"got {yaml_classifier_mode!r}"
        )

    env_classifier_mode = os.getenv("PEOPLE_CLASSIFIER_MODE")
    if env_classifier_mode is not None and env_classifier_mode.strip():
        classifier_mode = env_classifier_mode.strip().lower()
        if classifier_mode not in {"rules_only", "rules_then_local_model"}:
            raise ValueError(
                f"PEOPLE_CLASSIFIER_MODE must be 'rules_only' or "
                f"'rules_then_local_model', got {env_classifier_mode!r}"
            )
    elif os.getenv("PEOPLE_ZERO_SHOT_ENABLED") is not None:
        # Legacy opt-in: PEOPLE_ZERO_SHOT_ENABLED=1 opts INTO the local-model
        # fallback (previously the Hugging Face zero-shot model).
        legacy_mode, _ = _env_bool(
            "PEOPLE_ZERO_SHOT_ENABLED",
            yaml_classifier_mode == "rules_then_local_model",
        )
        classifier_mode = (
            "rules_then_local_model" if legacy_mode else "rules_only"
        )
    else:
        classifier_mode = yaml_classifier_mode

    local_model_name = str(
        os.getenv("PEOPLE_LOCAL_MODEL")
        or raw.get("local_model_name", "qwen3:1.7b")
    ).strip() or "qwen3:1.7b"

    local_model_host = str(
        os.getenv("PEOPLE_LOCAL_MODEL_HOST")
        or raw.get("local_model_host", "http://127.0.0.1:11434")
    ).strip() or "http://127.0.0.1:11434"

    local_model_timeout_s, _ = _env_float(
        "PEOPLE_LOCAL_MODEL_TIMEOUT_S",
        float(raw.get("local_model_timeout_s", 10.0)),
    )
    if local_model_timeout_s <= 0:
        raise ValueError(
            f"local_model_timeout_s must be > 0, got {local_model_timeout_s}"
        )

    local_model_min_confidence, _ = _env_float(
        "PEOPLE_LOCAL_MODEL_MIN_CONFIDENCE",
        float(raw.get("local_model_min_confidence", 0.70)),
    )
    if not 0.0 <= local_model_min_confidence <= 1.0:
        raise ValueError(
            f"local_model_min_confidence must be in [0, 1], "
            f"got {local_model_min_confidence}"
        )

    ambiguous_requires_review, _ = _env_bool(
        "PEOPLE_AMBIGUOUS_REQUIRES_REVIEW",
        bool(raw.get("ambiguous_requires_review", True)),
    )

    config = PeopleCampaignConfig(
        company_input_file=company_input_file,
        max_targets_per_company=max_targets_per_company,
        max_companies_per_run=max_companies_per_run,
        max_profiles_to_visit_per_run=max_profiles_to_visit_per_run,
        max_load_attempts=int(raw.get("max_load_attempts", 6)),
        scrolls_per_load=int(raw.get("scrolls_per_load", 2)),
        scroll_pixels=int(raw.get("scroll_pixels", 1500)),
        page_settle_ms=int(raw.get("page_settle_ms", 800)),
        provider=str(raw.get("provider", "linkedin")),
        enabled=bool(raw.get("enabled", True)),
        dry_run=dry_run,
        review_mode=review_mode,
        connection_send_without_note=bool(
            raw.get("connection_send_without_note", True)
        ),
        log_path=str(
            raw.get(
                "log_path",
                "data/people_outreach_log.json",
            )
        ),
        pacing=pacing,
        classifier_mode=classifier_mode,
        local_model_name=local_model_name,
        local_model_host=local_model_host,
        local_model_timeout_s=local_model_timeout_s,
        local_model_min_confidence=local_model_min_confidence,
        ambiguous_requires_review=ambiguous_requires_review,
        config_path=str(resolved),
        company_input_source=company_input_source,
        max_companies_source=max_companies_source,
        dry_run_source=dry_run_source,
        review_mode_source=review_mode_source,
    )

    return config


def load_company_urls(
    path: str | os.PathLike[str],
) -> list[str]:
    """Read and normalize the configured one-URL-per-line company list."""
    company_file = Path(path)

    if not company_file.is_file():
        raise FileNotFoundError(
            f"company input file not found: {company_file}"
        )

    urls: list[str] = []
    seen: set[str] = set()

    for line_number, raw in enumerate(
        company_file.read_text(
            encoding="utf-8"
        ).splitlines(),
        start=1,
    ):
        entry = raw.strip()

        if not entry or entry.startswith("#"):
            continue

        try:
            url = normalize_company_url(entry)
        except ValueError as exc:
            raise ValueError(
                f"invalid company URL at "
                f"{company_file}:{line_number}: {exc}"
            ) from exc

        if url not in seen:
            urls.append(url)
            seen.add(url)

    return urls


_cache: PeopleCampaignConfig | None = None


def get_people_campaign_config(
    refresh: bool = False,
) -> PeopleCampaignConfig:
    global _cache

    if _cache is None or refresh:
        _cache = load_people_campaign_config()

    return _cache


def override_people_campaign_config(
    config: PeopleCampaignConfig | None,
) -> None:
    global _cache
    _cache = config