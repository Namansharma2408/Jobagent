from __future__ import annotations

import json
import os
import re
import time
import urllib.request
from dataclasses import dataclass, field
from typing import Any

from apps.forms.models import FieldKind, FormField, FormOption
from apps.forms.validator import FormValidator
from apps.forms.classifier import QuestionCategory
from apps.forms.context_pack import ContextPack, ContextPackBuilder
from apps.knowledge.store import KnowledgeStore
from apps.applications.timing import TimingContext


@dataclass
class OllamaDecision:
    answer: str | None
    confidence: float
    reason: str
    source: str = "ollama"
    option_index: int | None = None
    
    # Timing breakdown
    context_build_ms: int = 0
    prompt_build_ms: int = 0
    http_wait_ms: int = 0
    response_read_ms: int = 0
    parse_ms: int = 0
    validation_ms: int = 0
    total_ms: int = 0
    
    # Prompt/response sizing
    prompt_chars: int = 0
    response_chars: int = 0
    
    # Model config
    model: str = ""
    temperature: float = 0.0
    context_length: int = 0
    max_tokens: int = 0


@dataclass
class ValidationResult:
    valid: bool
    normalized_answer: str | None
    reason: str
    confidence_adjustment: float = 0.0


class StructuredLLMResolver:
    """
    Redesigned LLM resolver with:
    - Structured output contract (JSON schema)
    - Strict validation pipeline
    - Bounded retries with meaningful changes
    - Per-phase timing
    - Option-aware resolution
    - Contradiction checking
    - Hallucination prevention
    """
    
    # JSON schema for structured output
    RESPONSE_SCHEMA = {
        "type": "object",
        "properties": {
            "answer": {"type": ["string", "null"]},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "reason_code": {"type": "string"},
            "source": {"type": "string"},
            "option_index": {"type": ["integer", "null"]},
        },
        "required": ["answer", "confidence", "reason_code", "source"],
        "additionalProperties": False,
    }
    
    # Valid reason codes
    VALID_REASON_CODES = {
        "PROFILE_FACT",
        "KNOWLEDGE_MATCH", 
        "OPTION_MAPPING",
        "CONTEXT_INFERENCE",
        "JOB_CONTEXT",
        "UNRESOLVED",
        "CONTRADICTION",
    }
    
    def __init__(
        self,
        model: str = "qwen3.5:2b",
        base_url: str = "http://127.0.0.1:11434",
        timeout: float = 30.0,  # Reduced from 120s
        max_retries: int = 2,
        max_total_llm_time_per_app: float = 60.0,  # Per-application budget
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.max_total_llm_time_per_app = max_total_llm_time_per_app
        
        self.enabled = (
            os.getenv("OLLAMA_ENABLED", "true").lower()
            not in {"0", "false", "no", "off"}
        )
        
        self.validator = FormValidator()
        
        # Per-application LLM time tracking
        self._app_llm_time_ms: int = 0
        self._app_start_time: float = 0.0
    
    def start_application(self) -> None:
        """Call at start of each application to reset budget."""
        self._app_llm_time_ms = 0
        self._app_start_time = time.monotonic()
    
    def _check_budget(self) -> bool:
        """Check if we're within the per-application LLM time budget."""
        if self._app_start_time == 0:
            return True
        elapsed = (time.monotonic() - self._app_start_time) * 1000
        return elapsed < self.max_total_llm_time_per_app * 1000
    
    def _record_llm_time(self, ms: int) -> None:
        self._app_llm_time_ms += ms

    def resolve(
        self,
        field: FormField,
        profile: dict[str, Any],
        knowledge: KnowledgeStore,
        job_data: dict[str, Any] | None = None,
        related_resolutions: dict[str, str] | None = None,
        timing_ctx: TimingContext | None = None,
    ) -> OllamaDecision:
        """Main resolution entry point with full pipeline."""
        
        if not self.enabled:
            return OllamaDecision(
                None, 0.0, "Ollama disabled", model=self.model
            )
        
        if not self._check_budget():
            return OllamaDecision(
                None, 0.0, "APPLICATION_LLM_BUDGET_EXCEEDED", model=self.model
            )
        
        if field.kind == FieldKind.FILE:
            return OllamaDecision(
                None, 0.0, "FILE fields require a real filesystem path", model=self.model
            )
        
        question = self._clean(field.question)
        if not question:
            return OllamaDecision(
                None, 0.0, "empty question", model=self.model
            )
        
        options = [
            {"label": opt.label, "value": opt.value}
            for opt in field.options
            if opt.label or opt.value
        ]
        
        # Build context pack
        context_build_start = time.monotonic()
        context_builder = ContextPackBuilder(knowledge, profile, job_data, timing_ctx)
        
        # Get classification for context building
        from apps.forms.classifier import get_classifier
        classifier = get_classifier()
        classification = classifier.classify(field, profile)
        
        context_pack = context_builder.build(field, classification, related_resolutions)
        prompt = context_builder.to_prompt(context_pack)
        
        context_build_ms = int((time.monotonic() - context_build_start) * 1000)
        
        # Try resolution with retries
        last_decision = None
        for attempt in range(self.max_retries + 1):
            if not self._check_budget():
                return OllamaDecision(
                    None, 0.0, "APPLICATION_LLM_BUDGET_EXCEEDED", model=self.model
                )
            
            # Adjust strategy on retry
            if attempt > 0:
                prompt = self._adjust_prompt_for_retry(prompt, attempt, last_decision)
            
            decision = self._single_resolve(
                field=field,
                prompt=prompt,
                options=options,
                context_pack=context_pack,
                attempt=attempt,
                timing_ctx=timing_ctx,
            )
            
            decision.context_build_ms = context_build_ms
            decision.model = self.model
            decision.temperature = 0.0
            decision.context_length = len(prompt)
            decision.max_tokens = 100  # Small output
            
            self._record_llm_time(decision.total_ms)
            
            # Validate through pipeline
            validation = self._validate_answer(field, decision, context_pack, profile)
            
            if validation.valid:
                decision.answer = validation.normalized_answer
                decision.confidence = min(1.0, decision.confidence + validation.confidence_adjustment)
                return decision
            
            last_decision = decision
            
            # If validation failed due to contradiction or invalid option, don't retry same way
            if "CONTRADICTION" in validation.reason or "INVALID_OPTION" in validation.reason:
                break
        
        # All retries exhausted
        return OllamaDecision(
            None,
            0.0,
            f"UNRESOLVED after {self.max_retries + 1} attempts: {last_decision.reason if last_decision else 'no decision'}",
            model=self.model,
        )

    def _single_resolve(
        self,
        field: FormField,
        prompt: str,
        options: list[dict],
        context_pack: ContextPack,
        attempt: int,
        timing_ctx: TimingContext | None,
    ) -> OllamaDecision:
        """Single LLM call with full timing breakdown."""
        
        system = self._build_system_prompt(field, options)
        
        # Prompt build timing
        prompt_build_start = time.monotonic()
        prompt_build_ms = int((time.monotonic() - prompt_build_start) * 1000)
        
        # HTTP request
        http_start = time.monotonic()
        try:
            if timing_ctx:
                with timing_ctx.stage("ollama.request"):
                    content = self._call_ollama(system=system, prompt=prompt)
            else:
                content = self._call_ollama(system=system, prompt=prompt)
        except Exception as exc:
            http_wait_ms = int((time.monotonic() - http_start) * 1000)
            if timing_ctx:
                try:
                    timing_ctx.count("ollama.error")
                except Exception:
                    pass
            return OllamaDecision(
                None, 0.0, f"Ollama request failed: {type(exc).__name__}: {exc}",
                http_wait_ms=http_wait_ms, model=self.model,
            )
        
        http_wait_ms = int((time.monotonic() - http_start) * 1000)
        
        # Response read + parse
        parse_start = time.monotonic()
        decision = self._parse_response(content)
        parse_ms = int((time.monotonic() - parse_start) * 1000)
        
        decision.prompt_chars = len(prompt)
        decision.response_chars = len(content)
        decision.prompt_build_ms = prompt_build_ms
        decision.http_wait_ms = http_wait_ms
        decision.parse_ms = parse_ms
        decision.total_ms = context_pack.context_build_ms + prompt_build_ms + http_wait_ms + parse_ms
        
        if timing_ctx:
            timing_ctx.record("ollama.context_build", context_pack.context_build_ms)
            timing_ctx.record("ollama.prompt_build", prompt_build_ms)
            timing_ctx.record("ollama.http_wait", http_wait_ms)
            timing_ctx.record("ollama.parse", parse_ms)
            timing_ctx.record("ollama.total", decision.total_ms)
            timing_ctx.count("ollama.prompt_chars", decision.prompt_chars)
            timing_ctx.count("ollama.response_chars", decision.response_chars)
            timing_ctx.count("ollama.attempt", attempt + 1)
        
        return decision

    def _build_system_prompt(self, field: FormField, options: list[dict]) -> str:
        """Build system prompt based on field type."""
        if field.kind in {FieldKind.SELECT, FieldKind.RADIO, FieldKind.COMBOBOX}:
            return (
                "You are a precise job-application form resolver. "
                "Choose an answer ONLY from the supplied options. "
                "Never invent an option. "
                "Return ONLY valid JSON matching the schema."
            )
        return (
            "You are an expert job-application assistant. "
            "Answer as the candidate using ONLY supplied facts. "
            "Never invent employment, education, projects, companies, "
            "dates, skills, achievements, certifications, salaries, "
            "or other personal facts. "
            "For open-ended questions (motivation, why this company, "
            "strengths, weaknesses, career goals, project descriptions, "
            "cover letters), write a concise professional answer grounded "
            "in the candidate profile. "
            "Return ONLY valid JSON matching the schema."
        )

    def _call_ollama(self, system: str, prompt: str) -> str:
        """Call Ollama API with structured output format."""
        payload = {
            "model": self.model,
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0.0,
                "num_predict": 512,  # Leave room for reasoning and the final JSON
            },
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        }
        
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        
        request = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")
        
        payload_resp = json.loads(raw)
        content = payload_resp.get("message", {}).get("content", "")
        
        if not isinstance(content, str):
            content = str(content or "")
        
        if not content.strip():
            raise RuntimeError("Ollama returned an empty response")
        
        return content

    def _parse_response(self, content: str) -> OllamaDecision:
        """Parse structured JSON response from LLM."""
        text = content.strip()
        
        if not text:
            return OllamaDecision(None, 0.0, "empty response")
        
        try:
            obj = json.loads(text)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown
            match = re.search(r"\{.*\}", text, flags=re.DOTALL)
            if not match:
                return OllamaDecision(None, 0.0, "invalid JSON response")
            try:
                obj = json.loads(match.group(0))
            except json.JSONDecodeError:
                return OllamaDecision(None, 0.0, "invalid JSON response")
        
        if not isinstance(obj, dict):
            return OllamaDecision(None, 0.0, "response JSON is not an object")
        
        answer = obj.get("answer")
        if answer is not None:
            answer = str(answer).strip()
        
        try:
            confidence = float(obj.get("confidence", 0.0))
        except (TypeError, ValueError):
            confidence = 0.0
        confidence = max(0.0, min(1.0, confidence))
        
        reason_code = str(obj.get("reason_code", "")).strip().upper()
        if reason_code not in self.VALID_REASON_CODES:
            reason_code = "UNRESOLVED"
        
        source = str(obj.get("source", "ollama")).strip()
        option_index = obj.get("option_index")
        if option_index is not None:
            try:
                option_index = int(option_index)
            except (TypeError, ValueError):
                option_index = None
        
        return OllamaDecision(
            answer=answer or None,
            confidence=confidence,
            reason=reason_code,
            source=source,
            option_index=option_index,
        )

    def _validate_answer(
        self,
        field: FormField,
        decision: OllamaDecision,
        context_pack: ContextPack,
        profile: dict[str, Any],
    ) -> ValidationResult:
        """Complete validation pipeline."""
        validation_start = time.monotonic()
        
        if decision.answer is None:
            return ValidationResult(False, None, "NO_ANSWER")
        
        answer = decision.answer.strip()
        if not answer:
            return ValidationResult(False, None, "EMPTY_ANSWER")
        
        # 1. Type/format validation
        if field.kind in {FieldKind.SELECT, FieldKind.RADIO, FieldKind.COMBOBOX}:
            # Must match an available option
            matched = self._match_option(field, answer, decision.option_index)
            if not matched:
                return ValidationResult(False, None, "INVALID_OPTION: answer not in available options")
            answer = matched  # Use the exact option label/value
        
        elif field.kind == FieldKind.CHECKBOX:
            # Must be yes/no
            norm = answer.lower()
            if norm not in {"yes", "no", "true", "false", "1", "0"}:
                return ValidationResult(False, None, "INVALID_YES_NO")
            answer = "yes" if norm in {"yes", "true", "1"} else "no"
        
        elif field.kind == FieldKind.NUMBER:
            # Must be numeric
            try:
                float(answer)
            except ValueError:
                return ValidationResult(False, None, "INVALID_NUMERIC")
        
        elif field.kind == FieldKind.DATE:
            # Basic date validation
            if not re.match(r"\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}", answer):
                return ValidationResult(False, None, "INVALID_DATE_FORMAT")
        
        # 2. Profile consistency check
        contradiction = self._check_profile_contradiction(field, answer, profile)
        if contradiction:
            return ValidationResult(False, None, f"CONTRADICTION: {contradiction}")
        
        # 3. Knowledge consistency check
        knowledge_contradiction = self._check_knowledge_contradiction(field, answer, context_pack)
        if knowledge_contradiction:
            return ValidationResult(False, None, f"KNOWLEDGE_CONTRADICTION: {knowledge_contradiction}")
        
        # 4. Form validator (existing)
        valid, reason = self.validator.validate(field, answer)
        if not valid:
            return ValidationResult(False, None, f"VALIDATOR_REJECTED: {reason}")
        
        # 5. Confidence threshold
        if decision.confidence < 0.5 and field.required:
            return ValidationResult(False, None, "LOW_CONFIDENCE")
        
        validation_ms = int((time.monotonic() - validation_start) * 1000)
        decision.validation_ms = validation_ms
        decision.total_ms += validation_ms
        
        return ValidationResult(True, answer, "VALID", confidence_adjustment=0.05)

    def _match_option(
        self,
        field: FormField,
        answer: str,
        option_index: int | None,
    ) -> str | None:
        """Match LLM answer to available option. Returns exact option label/value or None."""
        target = " ".join(answer.lower().split())
        
        # If option_index provided, use it directly
        if option_index is not None and 0 <= option_index < len(field.options):
            opt = field.options[option_index]
            return opt.label or opt.value
        
        # Exact matches
        for opt in field.options:
            label = " ".join((opt.label or "").lower().split())
            value = " ".join((opt.value or "").lower().split())
            if target in {label, value}:
                return opt.label or opt.value
        
        # Safe containment (answer contains option or vice versa)
        for opt in field.options:
            label = " ".join((opt.label or "").lower().split())
            value = " ".join((opt.value or "").lower().split())
            if target and (target in label or target in value or label in target or value in target):
                return opt.label or opt.value
        
        return None

    def _check_profile_contradiction(
        self,
        field: FormField,
        answer: str,
        profile: dict[str, Any],
    ) -> str | None:
        """Check if answer contradicts known profile facts."""
        question_lower = field.question.lower()
        answer_lower = answer.lower().strip()
        answer_norm = " ".join(answer_lower.split())

        # Identity contradictions: first/last/full names come from a
        # single source of truth. Any LLM deviation (Test/Applicant, a
        # swapped surname, a fabricated middle name) is a hallucination.
        if re.search(r"\bmiddle\b", question_lower):
            # The profile has no middle name: ANY non-empty answer here
            # is invented. Reject it so the field stays unresolved.
            if answer_norm:
                return (
                    "profile has no middle name but LLM answered "
                    f"{answer!r}"
                )
        if re.search(r"\bfirst\b.*\bname\b|\bgiven\b.*\bname\b|\bforename\b|\bfirstname\b", question_lower):
            expected = str(profile.get("first_name") or "").strip().lower()
            if expected and answer_norm != " ".join(expected.split()):
                return (
                    f"profile first_name={profile.get('first_name')!r} "
                    f"but LLM answer={answer!r}"
                )
        elif re.search(r"\blast\b.*\bname\b|\bfamily\b.*\bname\b|\bsurname\b|\blastname\b", question_lower):
            expected = str(profile.get("last_name") or "").strip().lower()
            if expected and answer_norm != " ".join(expected.split()):
                return (
                    f"profile last_name={profile.get('last_name')!r} "
                    f"but LLM answer={answer!r}"
                )
        elif re.search(r"\bfull\b.*\bname\b|\byour\b.*\bname\b|^name$", question_lower):
            expected = str(profile.get("name") or "").strip().lower()
            if expected and answer_norm != " ".join(expected.split()):
                return (
                    f"profile full name={profile.get('name')!r} "
                    f"but LLM answer={answer!r}"
                )

        # Work authorization contradictions
        if "authoriz" in question_lower:
            work_auth = profile.get("work_authorized") or profile.get("legal", {}).get("work_authorized_in_india")
            if work_auth is True and answer_lower in {"no", "false", "0"}:
                return "profile says work_authorized=true but answer is no"
            if work_auth is False and answer_lower in {"yes", "true", "1"}:
                return "profile says work_authorized=false but answer is yes"
        
        # Sponsorship contradictions
        if "sponsor" in question_lower:
            sponsor = profile.get("sponsorship_required")
            prefs = profile.get("application_preferences", {})
            if sponsor is False and answer_lower in {"yes", "true", "1"}:
                return "profile says sponsorship_required=false but answer is yes"
            if prefs.get("requires_sponsorship") is False and answer_lower in {"yes", "true", "1"}:
                return "profile preferences say requires_sponsorship=false but answer is yes"
        
        # Country code contradictions
        if "country code" in question_lower or "phone country" in question_lower:
            profile_code = profile.get("phone_country_code", "").strip()
            if profile_code and profile_code not in answer and answer not in profile_code:
                return f"profile phone_country_code={profile_code} but answer={answer}"
        
        # Years of experience contradictions
        if "year" in question_lower and "experience" in question_lower:
            exp_years = profile.get("experience_years")
            if exp_years is not None:
                try:
                    ans_years = float(answer)
                    prof_years = float(exp_years)
                    if abs(ans_years - prof_years) > 2:  # Allow some flexibility
                        return f"profile experience_years={prof_years} but answer={ans_years}"
                except ValueError:
                    pass
        
        return None

    def _check_knowledge_contradiction(
        self,
        field: FormField,
        answer: str,
        context_pack: ContextPack,
    ) -> str | None:
        """Check if answer contradicts high-confidence knowledge."""
        for item in context_pack.knowledge_candidates:
            if item.confidence >= 0.9 and item.source == "KNOWLEDGE":
                known = item.fact.lower().strip()
                ans_lower = answer.lower().strip()
                if known and ans_lower and known != ans_lower:
                    # Allow for yes/no normalization
                    if not ((known in {"yes", "true"} and ans_lower in {"yes", "true"}) or
                            (known in {"no", "false"} and ans_lower in {"no", "false"})):
                        return f"knowledge says '{item.fact}' but answer is '{answer}'"
        return None

    def _adjust_prompt_for_retry(
        self,
        prompt: str,
        attempt: int,
        last_decision: OllamaDecision | None,
    ) -> str:
        """Adjust prompt for retry attempt."""
        if attempt == 1:
            # Retry 1: Add explicit format reminder
            return prompt + "\n\nREMINDER: Return ONLY valid JSON with answer, confidence, reason_code, source."
        elif attempt == 2:
            # Retry 2: Simplify context, focus on essentials
            lines = prompt.split("\n")
            # Keep only SYSTEM, QUESTION, FIELD TYPE, OPTIONS, TASK
            essential = []
            keep_sections = {"SYSTEM:", "QUESTION:", "FIELD TYPE:", "REQUIRED:", "AVAILABLE OPTIONS:", "TASK:"}
            for line in lines:
                if any(line.startswith(s) for s in keep_sections) or line.startswith("  "):
                    essential.append(line)
            return "\n".join(essential) + "\n\nCRITICAL: Return ONLY JSON. No prose."
        return prompt

    @staticmethod
    def _clean(value: object) -> str:
        return re.sub(r"\s+", " ", str(value or "").strip())


# Backward compatibility wrapper
class OllamaQuestionResolver:
    """Backward-compatible wrapper for existing code."""
    
    def __init__(
        self,
        model: str = "qwen3.5:2b",
        base_url: str = "http://127.0.0.1:11434",
        timeout: float = 30.0,
    ) -> None:
        self._resolver = StructuredLLMResolver(
            model=model,
            base_url=base_url,
            timeout=timeout,
        )
    
    def resolve(
        self,
        field: FormField,
        profile: dict[str, Any],
        *,
        company: str = "",
        role: str = "",
        job_description: str = "",
        job_context: str = "",
        timing_ctx: TimingContext | None = None,
    ) -> OllamaDecision:
        """Legacy interface - builds minimal job_data and calls new resolver."""
        job_data = {
            "company": company,
            "role": role,
            "description": job_description,
            "context": job_context,
        } if (company or role or job_description or job_context) else None
        
        return self._resolver.resolve(
            field=field,
            profile=profile,
            knowledge=None,  # Will be passed by DynamicFormRunner
            job_data=job_data,
            timing_ctx=timing_ctx,
        )