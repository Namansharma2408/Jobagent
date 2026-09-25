from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .models import FieldKind, FormField, FormOption


@dataclass
class CountryCodeResult:
    answer: str | None
    confidence: float
    reason: str
    matched_option: FormOption | None = None


class CountryCodeResolver:
    """
    Specialized deterministic handler for country and country-code selectors.
    
    Recognizes from:
    - question, label, placeholder
    - option list
    - profile location
    - profile phone country information
    
    Does NOT call LLM if deterministic match exists.
    """

    # Common country code patterns in option labels/values
    COUNTRY_CODE_INDICATORS = (
        "country code",
        "phone country",
        "mobile country",
        "dial code",
        "calling code",
        "isd code",
        "international code",
        "telephone code",
    )

    COUNTRY_INDICATORS = (
        "country",
        "country of residence",
        "country/region",
        "country or region",
        "nationality",
        "citizenship",
    )

    def __init__(
        self,
        profile: dict[str, Any],
    ) -> None:
        self.profile = profile

        # Profile-derived country signals
        self.profile_country = self._get_profile_country()

        self.profile_phone_code = "".join(
            ch
            for ch in str(
                self.profile.get(
                    "phone_country_code",
                    "",
                )
            )
            if ch.isdigit()
        )

        self.profile_nationality = str(
            self.profile.get(
                "nationality",
                "",
            )
        ).strip()

        self.profile_citizenship = str(
            self.profile.get(
                "citizenship",
                "",
            )
        ).strip()


    def _get_profile_country(self) -> str:
        """Get the strongest country signal from profile."""
        for key in ("current_country", "nationality", "citizenship", "permanent_country", "location"):
            val = self.profile.get(key, "")
            if val:
                return str(val).strip()
        return ""

    def classify_field(self, field: FormField) -> tuple[str, float]:
        """
        Classify if field is country-code, country, or neither.
        Returns (field_type, confidence) where field_type in {"country_code", "country", "none"}.
        """
        question = (field.question or "").lower()
        placeholder = (field.placeholder or "").lower()
        context = (field.context or "").lower()
        text = f"{question} {placeholder} {context}"

        # Check for country code indicators
        for indicator in self.COUNTRY_CODE_INDICATORS:
            if indicator in text:
                return "country_code", 0.9

        # Check for country indicators (but not country code)
        for indicator in self.COUNTRY_INDICATORS:
            if indicator in text and "code" not in text:
                return "country", 0.85

        # Check options for country-code-like pattern
        if field.kind in (FieldKind.SELECT, FieldKind.COMBOBOX) and field.options:
            if self._options_look_like_country_codes(field.options):
                return "country_code", 0.8
            if self._options_look_like_countries(field.options):
                return "country", 0.75

        return "none", 0.0

    def _options_look_like_country_codes(self, options: list[FormOption]) -> bool:
        """Heuristic: options look like +91, +1, +44 format."""
        if len(options) < 5:
            return False
        plus_count = 0
        for opt in options[:15]:
            label = (opt.label or "").strip()
            value = (opt.value or "").strip()
            if label.startswith("+") or value.startswith("+"):
                plus_count += 1
            # Also check for "code" in label
            if "code" in label.lower() or "isd" in label.lower():
                plus_count += 1
        return plus_count >= 3

    def _options_look_like_countries(self, options: list[FormOption]) -> bool:
        """Heuristic: options look like country names."""
        if len(options) < 5:
            return False
        country_words = {
            "india", "united states", "usa", "uk", "canada", "australia",
            "germany", "france", "japan", "china", "brazil", "mexico",
            "singapore", "netherlands", "sweden", "norway", "denmark",
            "finland", "switzerland", "austria", "belgium", "ireland",
            "new zealand", "south africa", "united arab emirates", "uae"
        }
        matches = 0
        for opt in options[:20]:
            label = (opt.label or "").lower()
            value = (opt.value or "").lower()
            for c in country_words:
                if c in label or c in value:
                    matches += 1
                    break
        return matches >= 3

    def resolve(self, field: FormField) -> CountryCodeResult:
        """Attempt deterministic resolution for country/country-code fields."""
        field_type, confidence = self.classify_field(field)
        
        if field_type == "none":
            return CountryCodeResult(None, 0.0, "not a country/country-code field")

        if field.kind not in (FieldKind.SELECT, FieldKind.COMBOBOX, FieldKind.RADIO):
            return CountryCodeResult(None, 0.0, f"unsupported kind {field.kind.value} for deterministic resolution")

        if not field.options:
            return CountryCodeResult(None, 0.0, "no options available for matching")

        if field_type == "country_code":
            return self._resolve_country_code(field)
        else:
            return self._resolve_country(field)

    def _resolve_country_code(
        self,
        field: FormField,
    ) -> CountryCodeResult:
        """Resolve country-code selector using profile phone country code."""

        if self.profile_phone_code:
            normalized_code = self.profile_phone_code

            for opt in field.options:
                label = (opt.label or "").strip()
                value = (opt.value or "").strip()

                label_digits = "".join(
                    ch for ch in label
                    if ch.isdigit()
                )

                value_digits = "".join(
                    ch for ch in value
                    if ch.isdigit()
                )

                # Exact digit equality.
                # 91 must match 91, not 591.
                if (
                    normalized_code == label_digits
                    or normalized_code == value_digits
                ):
                    return CountryCodeResult(
                        answer=opt.value or opt.label,
                        confidence=0.99,
                        reason=(
                            "exact phone country code digit "
                            f"match: {normalized_code}"
                        ),
                        matched_option=opt,
                    )

                # Explicit + prefix.
                if (
                    f"+{normalized_code}" == label
                    or f"+{normalized_code}" == value
                ):
                    return CountryCodeResult(
                        answer=opt.value or opt.label,
                        confidence=0.99,
                        reason=(
                            "phone country code with + prefix "
                            f"match: +{normalized_code}"
                        ),
                        matched_option=opt,
                    )

        # Secondary: profile country name
        if self.profile_country:
            profile_lower = self.profile_country.lower()

            for opt in field.options:
                label = (opt.label or "").lower()
                value = (opt.value or "").lower()

                if (
                    profile_lower in label
                    or profile_lower in value
                ):
                    return CountryCodeResult(
                        answer=opt.value or opt.label,
                        confidence=0.90,
                        reason=(
                            "profile country name match: "
                            f"{self.profile_country}"
                        ),
                        matched_option=opt,
                    )

        # Tertiary: nationality
        if self.profile_nationality:
            nationality_lower = (
                self.profile_nationality.lower()
            )

            for opt in field.options:
                label = (opt.label or "").lower()
                value = (opt.value or "").lower()

                if (
                    nationality_lower in label
                    or nationality_lower in value
                ):
                    return CountryCodeResult(
                        answer=opt.value or opt.label,
                        confidence=0.85,
                        reason=(
                            "nationality match: "
                            f"{self.profile_nationality}"
                        ),
                        matched_option=opt,
                    )

        return CountryCodeResult(
            answer=None,
            confidence=0.0,
            reason=(
                "no deterministic match for country_code "
                f"(profile_code={self.profile_phone_code}, "
                f"profile_country={self.profile_country})"
            ),
        )

    def _resolve_country(self, field: FormField) -> CountryCodeResult:
        """Resolve country selector using profile country."""
        # Try profile country signals in priority order
        signals = [
            ("current_country", self.profile_country, 0.99),
            ("nationality", self.profile_nationality, 0.95),
            ("citizenship", self.profile_citizenship, 0.95),
            ("permanent_country", self.profile.get("permanent_country", ""), 0.9),
        ]

        for signal_name, signal_value, base_conf in signals:
            if not signal_value:
                continue
            for opt in field.options:
                label = (opt.label or "").lower()
                value = (opt.value or "").lower()
                sig_lower = signal_value.lower()
                
                if sig_lower in label or sig_lower in value:
                    return CountryCodeResult(
                        answer=opt.value or opt.label,
                        confidence=base_conf,
                        reason=f"profile {signal_name} match: {signal_value}",
                        matched_option=opt,
                    )

        return CountryCodeResult(
            None,
            0.0,
            f"no deterministic match for country (profile_country={self.profile_country})",
        )


def create_country_resolver(profile: dict[str, Any]) -> CountryCodeResolver:
    return CountryCodeResolver(profile)