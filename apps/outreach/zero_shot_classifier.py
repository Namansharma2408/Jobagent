"""Local pretrained zero-shot role classification for People Outreach.

Uses an already-trained Hugging Face zero-shot model
(default: ``facebook/bart-large-mnli``) through
``transformers.pipeline("zero-shot-classification", ...)``.

Strict boundaries for this module:

- No training, no fine-tuning, no dataset creation.
- No OpenAI / Ollama / OpenRouter / Gemini / Groq / hosted-inference API.
- No Playwright, no LinkedIn navigation, no persistence, no ranking.
- Operates only on already-extracted title/headline/company strings.
- Never raises to callers: every failure mode (missing dependency,
  download failure, inference error) returns ``None`` so the
  deterministic classifier in ``classification.py`` remains the
  authoritative safety fallback.

Lazy loading: the pipeline is created on the first ``classify`` call
that actually needs it and then reused (singleton). Nothing in this
module loads a model at import time, so unrelated workflows pay no
startup cost.

Test-safety: unit tests must never trigger a multi-GB model download.
Real pipeline construction is therefore skipped inside a pytest run
unless ``PEOPLE_ZERO_SHOT_ALLOW_REAL_MODEL=1`` is set explicitly.
Use ``python -m apps.outreach.zero_shot_classifier --self-test`` for
the explicit real-model integration check.
"""

from __future__ import annotations

import logging
import os
import threading
from dataclasses import dataclass

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Centralized configuration (env overrides supported).
# ---------------------------------------------------------------------------

ZERO_SHOT_MODEL_NAME = "facebook/bart-large-mnli"

ZERO_SHOT_HYPOTHESIS_TEMPLATE = (
    "This person's current professional role is {}."
)

#: Minimum top-label model score for the prediction to be usable.
ZERO_SHOT_MIN_SCORE = 0.60

#: Minimum margin between the top two labels for an unambiguous prediction.
ZERO_SHOT_MIN_MARGIN = 0.10

#: Maximum classification-text length (chars); inputs are truncated.
ZERO_SHOT_MAX_TEXT_CHARS = 1000


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw.strip())
    except ValueError:
        logger.warning("ZERO_SHOT_INVALID_CONFIG %s=%r; using %r", name, raw, default)
        return default


def zero_shot_enabled_default() -> bool:
    """Whether zero-shot fallback is enabled (default True, People only)."""
    raw = os.getenv("PEOPLE_ZERO_SHOT_ENABLED")
    if raw is None:
        return True
    return raw.strip().lower() not in {"0", "false", "no", "off"}


def zero_shot_model_name() -> str:
    return (
        os.getenv("PEOPLE_ZERO_SHOT_MODEL") or ZERO_SHOT_MODEL_NAME
    ).strip() or ZERO_SHOT_MODEL_NAME


def zero_shot_min_score() -> float:
    return _env_float("PEOPLE_ZERO_SHOT_MIN_SCORE", ZERO_SHOT_MIN_SCORE)


def zero_shot_min_margin() -> float:
    return _env_float("PEOPLE_ZERO_SHOT_MIN_MARGIN", ZERO_SHOT_MIN_MARGIN)


def zero_shot_device_name() -> str:
    return (os.getenv("PEOPLE_ZERO_SHOT_DEVICE") or "auto").strip().lower() or "auto"


# ---------------------------------------------------------------------------
# Candidate labels: descriptive natural language (never bare category names).
# Order is stable and part of the deterministic contract.
# ---------------------------------------------------------------------------

#: Short keys for the candidate labels below (stable, deterministic order).
ZERO_SHOT_LABEL_KEYS: tuple[str, ...] = (
    "founder_or_cofounder",
    "technical_leadership",
    "engineering",
    "engineering_management",
    "recruiting_or_talent_acquisition",
    "nonengineering_business",
    "education_content_training",
    "insufficient_current_role_evidence",
)

ZERO_SHOT_CANDIDATE_LABELS: tuple[str, ...] = (
    "a founder or co-founder of a company",
    "a chief technology officer or technical engineering leader",
    "a software engineering professional",
    "an engineering manager or engineering team leader",
    "a recruiter or talent acquisition professional",
    "a non-engineering business, sales, marketing, or operations professional",
    "an education, curriculum, training, or content development professional",
    "a person whose current professional role is unclear or provides insufficient evidence",
)

assert len(ZERO_SHOT_LABEL_KEYS) == len(ZERO_SHOT_CANDIDATE_LABELS)

LABEL_TO_KEY: dict[str, str] = dict(
    zip(ZERO_SHOT_CANDIDATE_LABELS, ZERO_SHOT_LABEL_KEYS)
)


# ---------------------------------------------------------------------------
# Optional dependencies (never raise at import).
# ---------------------------------------------------------------------------

try:  # transformers is optional; absence means deterministic-only mode.
    from transformers import pipeline as _hf_pipeline  # type: ignore
except Exception:  # pragma: no cover - exercised via mock tests
    _hf_pipeline = None  # type: ignore


def is_zero_shot_available() -> bool:
    """True when the transformers pipeline factory is importable."""
    return _hf_pipeline is not None


# ---------------------------------------------------------------------------
# Text construction from already-extracted pipeline data.
# ---------------------------------------------------------------------------

def build_classification_text(
    title: str = "",
    headline: str = "",
    company_name: str = "",
    max_chars: int = ZERO_SHOT_MAX_TEXT_CHARS,
) -> str:
    """Build one controlled classification text (current-role dominant).

    Only includes fields that actually exist; never invents information.
    """
    parts: list[str] = []
    current = (title or "").strip()
    head = (headline or "").strip()
    company = (company_name or "").strip()
    if current:
        parts.append(f"Title: {current}")
    if head and head != current:
        parts.append(f"Headline: {head}")
    if company:
        parts.append(f"Company: {company}")
    text = "\n".join(parts).strip()
    if max_chars and len(text) > max_chars:
        text = text[:max_chars].strip()
    return text


# ---------------------------------------------------------------------------
# Prediction + classifier (lazy singleton pipeline).
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ZeroShotPrediction:
    """Top-label zero-shot result (model scores, not calibrated)."""

    label: str
    score: float
    scores: tuple[tuple[str, float], ...] = ()

    @property
    def key(self) -> str:
        return LABEL_TO_KEY.get(self.label, "")

    @property
    def margin(self) -> float:
        if len(self.scores) < 2:
            return float(self.score)
        try:
            return float(self.scores[0][1]) - float(self.scores[1][1])
        except Exception:
            return 0.0


class ZeroShotRoleClassifier:
    """Thin wrapper around a lazily-loaded HF zero-shot pipeline.

    ``pipeline_factory`` is injectable for unit tests so no model
    download is ever required to exercise this class.
    """

    def __init__(
        self,
        model_name: str | None = None,
        device: str | None = None,
        hypothesis_template: str | None = None,
        pipeline_factory=None,
    ) -> None:
        self._model_name = model_name or zero_shot_model_name()
        self._device = device or zero_shot_device_name()
        self._hypothesis_template = (
            hypothesis_template or ZERO_SHOT_HYPOTHESIS_TEMPLATE
        )
        self._pipeline_factory = pipeline_factory
        self._pipeline = None
        self._load_failed = False
        self._lock = threading.Lock()

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def hypothesis_template(self) -> str:
        return self._hypothesis_template

    def _resolve_device(self):
        """Return pipeline ``device`` arg: 0 for CUDA, -1 for CPU."""
        name = (self._device or "auto").strip().lower()
        if name in {"cpu", "-1"}:
            return -1
        if name == "cuda":
            return 0
        # "auto": CUDA when safely available, else CPU. Never require a GPU.
        try:
            import torch  # type: ignore

            if torch.cuda.is_available():
                return 0
        except Exception:
            pass
        return -1

    def _under_pytest_without_opt_in(self) -> bool:
        return (
            "PYTEST_CURRENT_TEST" in os.environ
            and os.getenv("PEOPLE_ZERO_SHOT_ALLOW_REAL_MODEL") != "1"
        )

    def _ensure_pipeline(self):
        """Return the shared pipeline, loading it once; None on failure."""
        if self._pipeline is not None:
            return self._pipeline
        if self._load_failed:
            return None
        with self._lock:
            if self._pipeline is not None:
                return self._pipeline
            if self._load_failed:
                return None
            factory = self._pipeline_factory or _hf_pipeline
            if factory is None:
                logger.warning("ZERO_SHOT_MODEL_UNAVAILABLE transformers-missing")
                self._load_failed = True
                return None
            if self._pipeline_factory is None and self._under_pytest_without_opt_in():
                # Never download a multi-GB model implicitly during unit tests.
                logger.info("ZERO_SHOT_MODEL_UNAVAILABLE pytest-guard")
                self._load_failed = True
                return None
            try:
                if self._pipeline_factory is not None:
                    self._pipeline = self._pipeline_factory(
                        "zero-shot-classification",
                        model=self._model_name,
                    )
                else:
                    self._pipeline = factory(
                        "zero-shot-classification",
                        model=self._model_name,
                        device=self._resolve_device(),
                    )
            except Exception as exc:
                logger.warning(
                    "ZERO_SHOT_MODEL_LOAD_FAILED model=%s error=%s",
                    self._model_name,
                    type(exc).__name__,
                )
                self._load_failed = True
                return None
            return self._pipeline

    def classify(
        self,
        text: str,
        candidate_labels: tuple[str, ...] | list[str] | None = None,
        hypothesis_template: str | None = None,
        multi_label: bool = False,
    ) -> ZeroShotPrediction | None:
        """Classify one text; None when unavailable/failed/empty."""
        cleaned = (text or "").strip()
        if not cleaned:
            return None
        pipe = self._ensure_pipeline()
        if pipe is None:
            logger.info("ZERO_SHOT_FALLBACK_DETERMINISTIC model-unavailable")
            return None
        labels = list(candidate_labels or ZERO_SHOT_CANDIDATE_LABELS)
        template = hypothesis_template or self._hypothesis_template
        try:
            raw = pipe(
                cleaned,
                candidate_labels=labels,
                hypothesis_template=template,
                multi_label=multi_label,
            )
        except Exception as exc:
            logger.warning(
                "ZERO_SHOT_INFERENCE_FAILED error=%s", type(exc).__name__
            )
            return None
        try:
            if isinstance(raw, list):
                raw = raw[0]
            out_labels = list(raw.get("labels", ()))
            out_scores = list(raw.get("scores", ()))
            if not out_labels or not out_scores:
                return None
            pairs = tuple(
                (str(label), float(score))
                for label, score in zip(out_labels, out_scores)
            )
            top_label, top_score = pairs[0]
            return ZeroShotPrediction(
                label=top_label, score=top_score, scores=pairs
            )
        except Exception as exc:
            logger.warning(
                "ZERO_SHOT_INFERENCE_FAILED error=%s", type(exc).__name__
            )
            return None


# ---------------------------------------------------------------------------
# Process-wide singleton (lazy, reused across profiles).
# ---------------------------------------------------------------------------

_instance: ZeroShotRoleClassifier | None = None
_instance_lock = threading.Lock()


def get_zero_shot_classifier(
    model_name: str | None = None,
    device: str | None = None,
) -> ZeroShotRoleClassifier:
    """Return the shared classifier (created once, then reused)."""
    global _instance
    if _instance is not None:
        if model_name is not None and _instance.model_name != model_name:
            with _instance_lock:
                if _instance is not None and _instance.model_name != model_name:
                    _instance = ZeroShotRoleClassifier(
                        model_name=model_name, device=device
                    )
        return _instance
    with _instance_lock:
        if _instance is None:
            _instance = ZeroShotRoleClassifier(model_name=model_name, device=device)
        elif model_name is not None and _instance.model_name != model_name:
            _instance = ZeroShotRoleClassifier(model_name=model_name, device=device)
        return _instance


def reset_zero_shot_classifier() -> None:
    """Drop the shared instance (for tests)."""
    global _instance
    with _instance_lock:
        _instance = None


# ---------------------------------------------------------------------------
# Explicit real-model integration check (NOT part of the unit suite).
# ---------------------------------------------------------------------------

_SELF_TEST_TEXTS: tuple[tuple[str, str, str], ...] = (
    ("Building Stork | CTO", "Building Stork | CTO", "Stork"),
    ("Engineering Leader @ Rewst", "Engineering Leader @ Rewst", "Rewst"),
    ("Founding Engineer @ Kepler", "Founding Engineer @ Kepler", "Kepler"),
    ("Senior Curriculum Developer at Rewst", "Senior Curriculum Developer at Rewst", "Rewst"),
    ("Helping MSPs Automate for Efficiency and Security", "Helping MSPs Automate for Efficiency and Security", ""),
)


def self_test() -> int:
    """Load the real model and classify fixed examples. Returns exit code."""
    print(f"model: {zero_shot_model_name()}")
    print(f"hypothesis_template: {ZERO_SHOT_HYPOTHESIS_TEMPLATE}")
    print(f"device: {zero_shot_device_name()}")
    if not is_zero_shot_available():
        print("ZERO_SHOT_MODEL_UNAVAILABLE: transformers is not installed")
        return 2
    clf = ZeroShotRoleClassifier()
    ok = True
    for title, headline, company in _SELF_TEST_TEXTS:
        text = build_classification_text(title, headline, company)
        pred = clf.classify(text)
        if pred is None:
            print(f"title={title!r} -> NO_PREDICTION (fallback)")
            continue
        second = pred.scores[1][1] if len(pred.scores) > 1 else 0.0
        print(
            f"title={title!r} -> label={pred.key or pred.label!r} "
            f"score={pred.score:.3f} second={second:.3f} "
            f"margin={pred.margin:.3f}"
        )
    return 0 if ok else 1


if __name__ == "__main__":  # pragma: no cover - manual integration check
    import sys

    args = sys.argv[1:]
    if args in (["--self-test"], ["--selftest"], ["self-test"]):
        raise SystemExit(self_test())
    print("usage: python -m apps.outreach.zero_shot_classifier --self-test")
    raise SystemExit(2)
