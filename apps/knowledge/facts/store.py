from __future__ import annotations

import json
import time
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
from typing import Any


class FactSource(str, Enum):
    USER = "user"
    CV = "cv"
    VERIFIED_PROFILE = "verified_profile"
    VERIFIED_KNOWLEDGE = "verified_knowledge"
    APPLICATION = "application"
    JOB_DESCRIPTION = "job_description"
    DETERMINISTIC_DERIVATION = "deterministic_derivation"
    KNOWLEDGE_BASE = "knowledge_base"
    LLM_INFERENCE = "llm_inference"
    LLM = "llm"
    SYSTEM = "system"
    UNKNOWN = "unknown"


class FactStatus(str, Enum):
    ACTIVE = "active"
    HISTORICAL = "historical"
    SUPERSEDED = "superseded"
    USER_CONFIRMED = "user_confirmed"
    CV_SUPPORTED = "cv_supported"
    DERIVED = "derived"
    NEEDS_VERIFICATION = "needs_verification"


class FactType(str, Enum):
    STRING = "string"
    BOOLEAN = "boolean"
    INTEGER = "integer"
    FLOAT = "float"
    DATE = "date"
    DATETIME = "datetime"
    COUNTRY = "country"
    COUNTRY_CODE = "country_code"
    SKILL = "skill"
    DURATION = "duration"
    LIST = "list"
    ENUM = "enum"


SOURCE_PRIORITY = {
    FactSource.USER: 100,
    FactSource.CV: 95,
    FactSource.VERIFIED_PROFILE: 90,
    FactSource.VERIFIED_KNOWLEDGE: 80,
    FactSource.APPLICATION: 75,
    FactSource.DETERMINISTIC_DERIVATION: 70,
    FactSource.KNOWLEDGE_BASE: 60,
    FactSource.JOB_DESCRIPTION: 55,
    FactSource.LLM_INFERENCE: 50,
    FactSource.LLM: 50,
    FactSource.SYSTEM: 10,
    FactSource.UNKNOWN: 0,
}

# Evidence hierarchy per contract §5 (ordered preference).
EVIDENCE_HIERARCHY = [
    FactSource.USER,
    FactSource.CV,
    FactSource.VERIFIED_PROFILE,
    FactSource.VERIFIED_KNOWLEDGE,
    FactSource.APPLICATION,
    FactSource.DETERMINISTIC_DERIVATION,
    FactSource.KNOWLEDGE_BASE,
    FactSource.LLM_INFERENCE,
    FactSource.LLM,
]


@dataclass
class FactProvenance:
    source: FactSource
    confidence: float
    created_at: str
    updated_at: str
    verified_at: str | None = None
    verified_by: str | None = None
    derivation_rule: str | None = None
    derivation_params: dict[str, Any] = field(default_factory=dict)
    editable: bool = True
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FactProvenance:
        d = dict(data)
        src = d.get("source", FactSource.UNKNOWN)
        if isinstance(src, FactSource):
            pass
        elif isinstance(src, str):
            try:
                d["source"] = FactSource(src)
            except ValueError:
                # Backward compat: legacy values.
                legacy_map = {
                    "verified_knowledge": FactSource.VERIFIED_KNOWLEDGE,
                    "verified_profile": FactSource.VERIFIED_PROFILE,
                    "knowledge": FactSource.KNOWLEDGE_BASE,
                    "profile": FactSource.VERIFIED_PROFILE,
                    "derived": FactSource.DETERMINISTIC_DERIVATION,
                    "derivation": FactSource.DETERMINISTIC_DERIVATION,
                }
                d["source"] = legacy_map.get(src, FactSource.UNKNOWN)
        else:
            d["source"] = FactSource.UNKNOWN
        # Drop unknown keys for forward compat.
        allowed = {f.name for f in __import__("dataclasses").fields(cls)}
        d = {k: v for k, v in d.items() if k in allowed}
        return cls(**d)


@dataclass
class Fact:
    key: str
    value: Any
    value_type: FactType
    provenance: FactProvenance
    version: int = 1
    dependencies: list[str] = field(default_factory=list)
    # Contract §1: context-specific facts must never collapse.
    context: str = ""
    source_reference: str | None = None
    valid_from: str | None = None
    valid_to: str | None = None
    status: str = "active"

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "value": self.value,
            "value_type": self.value_type.value,
            "provenance": self.provenance.to_dict(),
            "version": self.version,
            "dependencies": self.dependencies,
            "context": self.context,
            "source_reference": self.source_reference,
            "valid_from": self.valid_from,
            "valid_to": self.valid_to,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Fact:
        provenance_data = data.get("provenance", {})
        if isinstance(provenance_data, dict):
            # Backward compat: provenance may be a plain string.
            if isinstance(provenance_data, str):
                provenance_data = {"source": provenance_data}
            try:
                provenance = FactProvenance.from_dict(provenance_data)
            except TypeError:
                # Older payloads with missing keys.
                now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                provenance = FactProvenance(
                    source=FactSource(provenance_data.get("source", "unknown")),
                    confidence=float(provenance_data.get("confidence", 1.0)),
                    created_at=provenance_data.get("created_at", now),
                    updated_at=provenance_data.get("updated_at", now),
                    verified_at=provenance_data.get("verified_at"),
                    verified_by=provenance_data.get("verified_by"),
                    derivation_rule=provenance_data.get("derivation_rule"),
                    derivation_params=provenance_data.get("derivation_params", {}),
                    editable=provenance_data.get("editable", True),
                    notes=provenance_data.get("notes", ""),
                )
        else:
            provenance = FactProvenance(
                source=FactSource(provenance_data) if isinstance(provenance_data, str) else FactSource.UNKNOWN,
                confidence=1.0,
                created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                updated_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            )
        return cls(
            key=data["key"],
            value=data["value"],
            value_type=FactType(data["value_type"]),
            provenance=provenance,
            version=data.get("version", 1),
            dependencies=data.get("dependencies", []),
            context=str(data.get("context", "") or ""),
            source_reference=data.get("source_reference"),
            valid_from=data.get("valid_from"),
            valid_to=data.get("valid_to"),
            status=str(data.get("status", "active") or "active"),
        )

    def is_active(self, at: str | None = None) -> bool:
        """Temporal validity check per contract §19.

        A fact with status historical/superseded is never active.
        valid_to == None means open-ended.
        String comparison works for ISO-8601 and 'Month YYYY' is treated
        as opaque (caller must resolve); we only enforce status here plus
        ISO date range when both bounds parse.
        """
        if self.status in ("historical", "superseded"):
            return False
        if at is None or not self.valid_from and not self.valid_to:
            return self.status in (
                "active", "user_confirmed", "cv_supported", "derived",
            )
        try:
            from datetime import datetime

            def _parse(v: str | None):
                if not v:
                    return None
                for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d", "%Y-%m", "%B %Y", "%b %Y"):
                    try:
                        if fmt == "%Y-%m":
                            return datetime.strptime(v[:7], fmt)
                        return datetime.strptime(v, fmt)
                    except ValueError:
                        continue
                return None

            now = _parse(at) or datetime.now()
            start = _parse(self.valid_from)
            end = _parse(self.valid_to)
            if start and now < start.replace(tzinfo=None):
                return False
            if end and now > end.replace(tzinfo=None):
                return False
            return True
        except Exception:
            return self.status == "active"

    def get_value(self) -> Any:
        return self.value

    def get_typed_value(self) -> Any:
        if self.value_type == FactType.INTEGER:
            return int(self.value)
        elif self.value_type == FactType.FLOAT:
            return float(self.value)
        elif self.value_type == FactType.BOOLEAN:
            if isinstance(self.value, str):
                return self.value.lower() in ("true", "yes", "1", "y")
            return bool(self.value)
        elif self.value_type == FactType.DATE:
            if isinstance(self.value, str):
                return self.value
            return str(self.value)
        elif self.value_type == FactType.LIST:
            if isinstance(self.value, str):
                return [v.strip() for v in self.value.split(",") if v.strip()]
            return list(self.value) if self.value else []
        return str(self.value)


class FactStore:
    """
    Canonical fact store for applicant facts.

    Stores explicit facts with provenance, types, and versioning.
    Does NOT store derived answers - those are computed by the rule engine.
    """

    def __init__(self, path: str | Path = "config/facts.json") -> None:
        self.path = Path(path)
        self._facts: dict[str, Fact] = {}
        self._loaded = False

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return {
                "version": 1,
                "updated_at": None,
                "facts": {},
            }

        try:
            mtime = self.path.stat().st_mtime
            if hasattr(self, "_cached_mtime") and self._cached_mtime == mtime and self._loaded:
                return {"facts": {k: v.to_dict() for k, v in self._facts.items()}}
        except OSError:
            mtime = None

        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, TypeError) as exc:
            print(f"[facts] load failed: {type(exc).__name__}: {exc}")
            return {"version": 1, "updated_at": None, "facts": {}}

        if not isinstance(data, dict):
            return {"version": 1, "updated_at": None, "facts": {}}

        if not isinstance(data.get("facts"), dict):
            data["facts"] = {}

        self._cached_mtime = mtime
        return data

    def load(self) -> None:
        if self._loaded:
            return
        data = self._load()
        self._facts = {}
        for key, fact_data in data.get("facts", {}).items():
            try:
                self._facts[key] = Fact.from_dict(fact_data)
            except Exception as exc:
                print(f"[facts] failed to load fact {key}: {exc}")
        self._loaded = True

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)

        data = {
            "version": 1,
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "facts": {k: v.to_dict() for k, v in self._facts.items()},
        }

        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        temporary.replace(self.path)

        try:
            self._cached_mtime = self.path.stat().st_mtime
        except OSError:
            self._cached_mtime = None

    def get(self, key: str) -> Fact | None:
        self.load()
        return self._facts.get(key)

    def get_value(self, key: str, default: Any = None) -> Any:
        fact = self.get(key)
        if fact is None:
            return default
        return fact.get_typed_value()

    def set(
        self,
        key: str,
        value: Any,
        value_type: FactType,
        source: FactSource = FactSource.USER,
        confidence: float = 1.0,
        derivation_rule: str | None = None,
        derivation_params: dict[str, Any] | None = None,
        editable: bool | None = None,
        context: str | None = None,
        source_reference: str | None = None,
        valid_from: str | None = None,
        valid_to: str | None = None,
        status: str | None = None,
    ) -> Fact:
        self.load()

        existing = self._facts.get(key)
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        if existing is not None:
            existing_priority = SOURCE_PRIORITY.get(existing.provenance.source, 0)
            new_priority = SOURCE_PRIORITY.get(source, 0)

            if new_priority < existing_priority and existing.provenance.source not in (FactSource.LLM_INFERENCE, FactSource.LLM):
                print(f"[facts] refusing to overwrite {key}: existing source {existing.provenance.source.value} has higher priority than {source.value}")
                return existing

            if new_priority == existing_priority and existing.provenance.source == FactSource.USER and source != FactSource.USER:
                print(f"[facts] refusing to overwrite user-provided fact {key} with {source.value}")
                return existing

            # Contract §7 in §10 / §25: never let older answer silently
            # override newer explicit fact — version must increase and
            # context must match when both carry context.
            if existing.context and context and existing.context != context:
                # Different contexts are different facts; refuse to collapse.
                # Caller must use a distinct key (e.g. current_living_city
                # vs permanent_home_city). Keep existing to avoid corruption.
                print(f"[facts] refusing to collapse contexts for {key}: {existing.context!r} vs {context!r}")
                return existing

            created_at = existing.provenance.created_at
            verified_at = existing.provenance.verified_at
            version = existing.version + 1
            # Preserve temporal/context fields when caller does not supply.
            if context is None:
                context = existing.context
            if source_reference is None:
                source_reference = existing.source_reference
            if valid_from is None:
                valid_from = existing.valid_from
            if valid_to is None:
                valid_to = existing.valid_to
            if status is None:
                status = existing.status
        else:
            created_at = now
            verified_at = now if source in (FactSource.USER, FactSource.CV, FactSource.VERIFIED_PROFILE, FactSource.VERIFIED_KNOWLEDGE) else None
            version = 1
            if context is None:
                context = ""
            if status is None:
                status = "active"

        # Default editable based on source: verified sources are not editable
        if editable is None:
            editable = source not in (FactSource.VERIFIED_PROFILE, FactSource.VERIFIED_KNOWLEDGE, FactSource.CV)

        provenance = FactProvenance(
            source=source,
            confidence=max(0.0, min(1.0, confidence)),
            created_at=created_at,
            updated_at=now,
            verified_at=verified_at,
            derivation_rule=derivation_rule,
            derivation_params=derivation_params or {},
            editable=editable,
        )

        fact = Fact(
            key=key,
            value=value,
            value_type=value_type,
            provenance=provenance,
            version=version,
            context=context or "",
            source_reference=source_reference,
            valid_from=valid_from,
            valid_to=valid_to,
            status=status or "active",
        )

        self._facts[key] = fact
        self._save()
        return fact

    def get_active(self, key: str, at: str | None = None) -> Fact | None:
        """Return fact only if temporally active (§19)."""
        fact = self.get(key)
        if fact is None:
            return None
        return fact if fact.is_active(at) else None

    def get_by_context(self, context: str) -> dict[str, Fact]:
        self.load()
        return {k: v for k, v in self._facts.items() if v.context == context}

    def supersede(self, key: str, reason: str = "") -> bool:
        """Mark a fact superseded (never delete truth; §19/§26)."""
        self.load()
        fact = self._facts.get(key)
        if fact is None:
            return False
        fact.status = "superseded"
        fact.provenance.notes = (fact.provenance.notes + f" | superseded: {reason}").strip(" |")
        self._save()
        return True

    def delete(self, key: str) -> bool:
        self.load()
        if key in self._facts:
            del self._facts[key]
            self._save()
            return True
        return False

    def all_facts(self) -> dict[str, Fact]:
        self.load()
        return dict(self._facts)

    def get_by_prefix(self, prefix: str) -> dict[str, Fact]:
        self.load()
        return {k: v for k, v in self._facts.items() if k.startswith(prefix)}

    def get_by_type(self, fact_type: FactType) -> dict[str, Fact]:
        self.load()
        return {k: v for k, v in self._facts.items() if v.value_type == fact_type}

    def get_by_source(self, source: FactSource) -> dict[str, Fact]:
        self.load()
        return {k: v for k, v in self._facts.items() if v.provenance.source == source}

    def iter_facts(self):
        self.load()
        return iter(self._facts.items())

    def count(self) -> int:
        self.load()
        return len(self._facts)

    def clear(self) -> None:
        self._facts.clear()
        self._save()


def create_fact_store(path: str | Path = "config/facts.json") -> FactStore:
    return FactStore(path)


def create_fact_from_profile(profile: dict[str, Any]) -> dict[str, Fact]:
    """Create canonical facts from the existing profile.json."""
    facts = {}
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    fact_mappings = {
        "first_name": ("personal.first_name", FactType.STRING),
        "last_name": ("personal.last_name", FactType.STRING),
        "name": ("personal.full_name", FactType.STRING),
        "email": ("contact.email", FactType.STRING),
        "phone": ("contact.phone", FactType.STRING),
        "phone_country_code": ("contact.phone_country_code", FactType.COUNTRY_CODE),
        "current_country": ("location.current_country", FactType.COUNTRY),
        "nationality": ("location.nationality", FactType.COUNTRY),
        "citizenship": ("location.citizenship", FactType.COUNTRY),
        "current_city": ("location.current_city", FactType.STRING),
        "current_state": ("location.current_state", FactType.STRING),
        "permanent_city": ("location.permanent_city", FactType.STRING),
        "permanent_state": ("location.permanent_state", FactType.STRING),
        "permanent_country": ("location.permanent_country", FactType.COUNTRY),
        "date_of_birth": ("personal.date_of_birth", FactType.DATE),
        "linkedin": ("contact.linkedin", FactType.STRING),
        "github": ("contact.github", FactType.STRING),
        "portfolio": ("contact.portfolio", FactType.STRING),
        "resume_path": ("contact.resume_path", FactType.STRING),
        "education": ("education.education", FactType.STRING),
        "degree": ("education.degree", FactType.STRING),
        "field_of_study": ("education.field_of_study", FactType.STRING),
        "university": ("education.university", FactType.STRING),
        "university_short": ("education.university_short", FactType.STRING),
        "university_location": ("education.university_location", FactType.STRING),
        "degree_start": ("education.degree_start", FactType.STRING),
        "graduation_year": ("education.graduation_year", FactType.INTEGER),
        "cgpa": ("education.cgpa", FactType.FLOAT),
        "experience_years": ("experience.total_years", FactType.INTEGER),
        "current_role": ("experience.current_role", FactType.STRING),
        "current_company": ("experience.current_company", FactType.STRING),
        "current_role_start": ("experience.current_role_start", FactType.STRING),
        "currently_employed": ("experience.currently_employed", FactType.BOOLEAN),
        "work_authorized": ("authorization.work_authorized", FactType.BOOLEAN),
        "sponsorship_required": ("authorization.sponsorship_required", FactType.BOOLEAN),
        "notice_period_days": ("availability.notice_period_days", FactType.INTEGER),
        "serving_notice_period": ("availability.serving_notice_period", FactType.STRING),
        "willing_to_relocate": ("preferences.willing_to_relocate", FactType.BOOLEAN),
        "remote_work": ("preferences.remote_work", FactType.BOOLEAN),
        "onsite_work": ("preferences.onsite_work", FactType.BOOLEAN),
        "hybrid_work": ("preferences.hybrid_work", FactType.BOOLEAN),
        "current_ctc": ("compensation.current_ctc", FactType.STRING),
        "expected_ctc": ("compensation.expected_ctc", FactType.STRING),
        "language": ("personal.language", FactType.STRING),
        "skill_experience_years": ("skills.experience_years", FactType.LIST),
    }

    for profile_key, (fact_key, fact_type) in fact_mappings.items():
        value = profile.get(profile_key)
        if value is not None:
            if fact_type == FactType.INTEGER:
                try:
                    value = int(value) if value != "" else 0
                except (ValueError, TypeError):
                    continue
            elif fact_type == FactType.FLOAT:
                try:
                    value = float(value)
                except (ValueError, TypeError):
                    continue
            elif fact_type == FactType.BOOLEAN:
                if isinstance(value, str):
                    value = value.lower() in ("true", "yes", "1", "y")
                else:
                    value = bool(value)
            elif fact_type == FactType.LIST and isinstance(value, dict):
                value = ", ".join(f"{k}: {v}" for k, v in value.items())

            provenance = FactProvenance(
                source=FactSource.VERIFIED_PROFILE,
                confidence=1.0,
                created_at=now,
                updated_at=now,
                verified_at=now,
                editable=False,
            )

            facts[fact_key] = Fact(
                key=fact_key,
                value=value,
                value_type=fact_type,
                provenance=provenance,
                version=1,
            )

    # Handle work_authorization array (new format)
    work_auth_list = profile.get("work_authorization", [])
    if work_auth_list:
        for wa in work_auth_list:
            country = wa.get("country", "")
            if not country:
                continue

            # authorization.work_authorized for each country
            fact_key = f"authorization.work_authorized.{country.lower().replace(' ', '_')}"
            authorized = wa.get("authorized", False)
            provenance = FactProvenance(
                source=FactSource.VERIFIED_PROFILE,
                confidence=1.0,
                created_at=now,
                updated_at=now,
                verified_at=now,
                editable=False,
            )
            facts[fact_key] = Fact(
                key=fact_key,
                value=authorized,
                value_type=FactType.BOOLEAN,
                provenance=provenance,
                version=1,
            )

            # authorization.sponsorship_required for each country
            fact_key = f"authorization.sponsorship_required.{country.lower().replace(' ', '_')}"
            requires_sponsorship = wa.get("requires_sponsorship", True)
            facts[fact_key] = Fact(
                key=fact_key,
                value=requires_sponsorship,
                value_type=FactType.BOOLEAN,
                provenance=provenance,
                version=1,
            )

            # Also set legacy keys for India (backward compatibility)
            if country.lower() == "india":
                # authorization.work_authorized (legacy)
                facts["authorization.work_authorized"] = Fact(
                    key="authorization.work_authorized",
                    value=authorized,
                    value_type=FactType.BOOLEAN,
                    provenance=provenance,
                    version=1,
                )
                # authorization.sponsorship_required (legacy)
                facts["authorization.sponsorship_required"] = Fact(
                    key="authorization.sponsorship_required",
                    value=requires_sponsorship,
                    value_type=FactType.BOOLEAN,
                    provenance=provenance,
                    version=1,
                )

    return facts


def load_profile_into_fact_store(profile_path: str | Path, facts_path: str | Path = "config/facts.json") -> FactStore:
    """Load profile.json into the canonical fact store."""
    import json
    profile = json.loads(Path(profile_path).read_text(encoding="utf-8"))
    facts = create_fact_from_profile(profile)

    store = FactStore(facts_path)
    for key, fact in facts.items():
        store._facts[key] = fact
    store._loaded = True
    store._save()
    return store
