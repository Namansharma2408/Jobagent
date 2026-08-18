#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import os
import random
import re
import time
from pathlib import Path

from mistralai.client import Mistral


# ============================================================
# Configuration
# ============================================================

DEFAULT_OUTPUT = "tests/forms/generated"
DEFAULT_COUNT = 50
DEFAULT_MODEL = "mistral-large-latest"

MISTRAL_API_KEY_ENV = "MISTRAL_API_KEY"


# ============================================================
# Client
# ============================================================


class MistralClient:
    """
    Small isolated wrapper around the Mistral API.

    If you later change Mistral -> OpenRouter -> Ollama,
    only this class needs to change.
    """

    def __init__(
        self,
        api_key: str,
        model: str,
    ) -> None:
        if not api_key:
            raise ValueError(
                "MISTRAL_API_KEY is not set"
            )

        self.client = Mistral(
            api_key=api_key
        )

        self.model = model

    def generate(
        self,
        prompt: str,
        *,
        temperature: float = 0.8,
        max_tokens: int = 12000,
    ) -> str:

        response = self.client.chat.complete(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an expert QA engineer "
                        "specialized in browser automation, "
                        "HTML forms, accessibility and "
                        "job application workflows."
                    ),
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={
                "type": "json_object",
            },
        )

        content = (
            response.choices[0]
            .message
            .content
        )

        if not content:
            raise RuntimeError(
                "Mistral returned an empty response"
            )

        return str(content)


# ============================================================
# HTML extraction
# ============================================================


def extract_json(text: str) -> dict:
    """
    Extract JSON even if the model surrounds it with
    markdown fences.
    """

    text = text.strip()

    if text.startswith("```"):
        text = re.sub(
            r"^```(?:json)?\s*",
            "",
            text,
            flags=re.IGNORECASE,
        )

        text = re.sub(
            r"\s*```$",
            "",
            text,
        )

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    match = re.search(
        r"\{.*\}",
        text,
        flags=re.DOTALL,
    )

    if not match:
        raise ValueError(
            "Could not find JSON object in Mistral response"
        )

    return json.loads(
        match.group(0)
    )


# ============================================================
# Scenario generation
# ============================================================


FIELD_TYPES = [
    "text",
    "email",
    "phone",
    "number",
    "date",
    "url",
    "textarea",
    "select",
    "radio",
    "checkbox",
    "combobox",
    "file",
]


DIFFICULTIES = [
    "normal",
    "hard",
    "very_hard",
    "adversarial",
]


def build_prompt(
    index: int,
    difficulty: str,
    seed: int,
) -> str:

    random.seed(seed)

    return f"""
Generate ONE realistic browser-based job application form
fixture for testing an automated form-filling agent.

This is fixture #{index}.

Difficulty:
{difficulty}

Your job is NOT to write a simple demo form.

Create a realistic and potentially difficult application workflow.

The generated fixture must test the agent's ability to:

1. Discover fields dynamically.
2. Correctly determine required vs optional fields.
3. Understand semantic questions.
4. Resolve profile information.
5. Resolve knowledge-base information.
6. Handle fields whose labels differ from their HTML names.
7. Handle fields whose visible labels differ from their values.
8. Handle select options.
9. Handle radio groups.
10. Handle checkboxes.
11. Handle textarea questions.
12. Handle motivation questions.
13. Handle "Why do you want to work here?".
14. Handle "Why are you interested in this role?".
15. Handle "Why should we hire you?".
16. Handle cover-letter-like questions.
17. Handle salary expectations.
18. Handle experience questions.
19. Handle education questions.
20. Handle location questions.
21. Handle work authorization.
22. Handle sponsorship.
23. Handle relocation.
24. Handle LinkedIn/GitHub URLs.
25. Handle resume uploads.
26. Handle custom comboboxes.
27. Handle multiple pages.
28. Handle fields appearing dynamically.
29. Handle conditional fields.
30. Handle validation errors.
31. Handle optional fields.
32. Handle fields with aria-label.
33. Handle fields with aria-labelledby.
34. Handle labels using <label for>.
35. Handle labels using wrapper <label>.
36. Handle fieldsets and legends.
37. Handle fields that initially appear disabled.
38. Handle JavaScript state changes.
39. Handle realistic application review pages.
40. Handle successful submission.

IMPORTANT:

The form must be deterministic.

Do NOT depend on external network requests.

Do NOT load external JavaScript.

Do NOT use external CSS.

Everything must be contained in ONE HTML file.

The file must work with Playwright using:

    file:///absolute/path/form.html

Use inline CSS and inline JavaScript.

The form must expose real HTML controls wherever possible.

Use native controls for:
- input
- textarea
- select
- radio
- checkbox
- file

You may use ARIA custom controls for combobox scenarios.

The form should look like a realistic job application.

Use realistic questions.

Examples:

- First name
- Last name
- Email address
- Mobile phone number
- Current city
- State
- Country
- Highest qualification
- Years of experience
- Primary programming language
- GitHub profile
- LinkedIn profile
- Are you legally authorized to work?
- Will you require sponsorship?
- Are you willing to relocate?
- Expected salary
- Notice period
- Why are you interested in this role?
- Why do you want to work with us?
- Describe your relevant experience.
- Tell us about a project you are proud of.
- Why should we hire you?
- Cover letter
- Upload your resume

IMPORTANT TESTING REQUIREMENT:

Do NOT make every field simple.

Mix easy and difficult fields.

Use:

- unusual but realistic labels
- different HTML names
- different option values
- abbreviations
- labels with punctuation
- labels containing "*"
- aria-label
- aria-labelledby
- fieldsets
- hidden containers
- delayed fields
- conditional fields
- optional fields
- required fields
- multiple pages

For difficult/very_hard/adversarial fixtures, deliberately introduce
realistic browser-automation challenges.

Examples:

- a required field becomes visible only after another answer
- a field becomes enabled after 500ms
- options are rendered after focus
- a combobox uses role="combobox"
- a field has no useful placeholder
- label and name differ substantially
- a radio question is represented using a fieldset
- a field is initially hidden
- a textarea has a long question
- a form contains optional fields between required fields
- validation prevents navigation
- review must be reached before submit
- submit sets document.body.dataset.submitted="true"

DO NOT create impossible or broken HTML.

The browser must be able to complete the workflow.

The final submission must be detectable through:

    document.body.dataset.submitted === "true"

or another deterministic DOM state that you describe.

Return ONLY valid JSON.

JSON schema:

{{
  "name": "short_fixture_name",
  "description": "what this fixture tests",
  "difficulty": "{difficulty}",
  "pages": 1,
  "features": [
    "textarea",
    "conditional",
    "combobox"
  ],
  "expected_required_fields": [
    "First name",
    "Email address"
  ],
  "html": "<!DOCTYPE html>..."
}}

Rules:

- html must contain the COMPLETE HTML document.
- No markdown.
- No ``` fences.
- No explanation outside JSON.
- No external URLs.
- No external resources.
- No network requests.
- No randomness at runtime.
- Use deterministic JavaScript.
- Use accessible labels wherever realistic.
- Keep the HTML reasonably sized.
- Include all CSS and JS inline.

Random seed:
{seed}
"""


# ============================================================
# Fixture validation
# ============================================================


def validate_fixture(
    fixture: dict,
) -> tuple[bool, list[str]]:

    errors: list[str] = []

    required_keys = {
        "name",
        "description",
        "difficulty",
        "pages",
        "features",
        "expected_required_fields",
        "html",
    }

    missing = required_keys - set(
        fixture.keys()
    )

    if missing:
        errors.append(
            f"missing keys: {sorted(missing)}"
        )

    html = str(
        fixture.get("html", "")
    )

    if not html:
        errors.append(
            "html is empty"
        )
        return False, errors

    lower = html.lower()

    if "<!doctype html>" not in lower:
        errors.append(
            "missing <!DOCTYPE html>"
        )

    if "<html" not in lower:
        errors.append(
            "missing <html>"
        )

    if "<form" not in lower:
        errors.append(
            "missing <form>"
        )

    if "<script" not in lower:
        errors.append(
            "missing JavaScript"
        )

    # We want self-contained fixtures.
    forbidden_external_patterns = [
        "https://",
        "http://",
        "<script src=",
        '<link rel="stylesheet"',
    ]

    for pattern in forbidden_external_patterns:
        if pattern in lower:
            errors.append(
                f"external resource detected: {pattern}"
            )

    # Need at least one actual form control.
    controls = sum(
        lower.count(
            f"<{tag}"
        )
        for tag in (
            "input",
            "textarea",
            "select",
            "button",
        )
    )

    if controls == 0:
        errors.append(
            "no form controls detected"
        )

    # Submission marker must exist.
    if (
        "dataset.submitted" not in lower
        and "submitted" not in lower
    ):
        errors.append(
            "no deterministic submission marker"
        )

    return (
        not errors,
        errors,
    )


# ============================================================
# Fallback repair prompt
# ============================================================


def build_repair_prompt(
    fixture: dict,
    errors: list[str],
) -> str:

    html = fixture.get(
        "html",
        "",
    )

    return f"""
Repair this generated HTML application fixture.

Validation errors:

{json.dumps(errors, indent=2)}

The fixture must:

- remain a complete HTML document
- contain inline CSS
- contain inline JavaScript
- contain a <form>
- contain real form controls
- work offline with Playwright
- not use external resources
- have deterministic behavior
- expose successful submission through:

    document.body.dataset.submitted = "true"

Do not simplify the fixture.

Preserve its intended complexity.

Return ONLY JSON:

{{
  "name": "...",
  "description": "...",
  "difficulty": "...",
  "pages": 1,
  "features": [],
  "expected_required_fields": [],
  "html": "<!DOCTYPE html>..."
}}

Current fixture:

{json.dumps(html)}
"""


# ============================================================
# Generation
# ============================================================


def generate_fixture(
    client: MistralClient,
    index: int,
    difficulty: str,
    seed: int,
    retries: int = 3,
) -> dict:

    prompt = build_prompt(
        index=index,
        difficulty=difficulty,
        seed=seed,
    )

    for attempt in range(
        1,
        retries + 1,
    ):

        print(
            f"[mistral] fixture={index} "
            f"attempt={attempt}/{retries}"
        )

        raw = client.generate(
            prompt,
            temperature=0.75,
            max_tokens=16000,
        )

        fixture = extract_json(
            raw
        )

        valid, errors = validate_fixture(
            fixture
        )

        if valid:
            print(
                f"[mistral] fixture={index} "
                "validation=OK"
            )
            return fixture

        print(
            f"[mistral] fixture={index} "
            f"validation=FAILED: {errors}"
        )

        repair_prompt = build_repair_prompt(
            fixture,
            errors,
        )

        raw = client.generate(
            repair_prompt,
            temperature=0.2,
            max_tokens=16000,
        )

        fixture = extract_json(
            raw
        )

        valid, errors = validate_fixture(
            fixture
        )

        if valid:
            return fixture

        prompt = build_prompt(
            index=index,
            difficulty=difficulty,
            seed=seed + attempt,
        )

    raise RuntimeError(
        f"Could not generate valid fixture {index}"
    )


# ============================================================
# Difficulty selection
# ============================================================


def difficulty_for(
    index: int,
) -> str:

    # Keep a healthy mixture instead of making every
    # generated form maximally difficult.

    pattern = (
        index % 10
    )

    if pattern in {0, 1, 2}:
        return "normal"

    if pattern in {3, 4, 5, 6}:
        return "hard"

    if pattern in {7, 8}:
        return "very_hard"

    return "adversarial"


# ============================================================
# Main
# ============================================================


def main() -> int:

    parser = argparse.ArgumentParser(
        description=(
            "Generate complex synthetic application "
            "form fixtures using Mistral."
        )
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            DEFAULT_OUTPUT
        ),
    )

    parser.add_argument(
        "--count",
        type=int,
        default=DEFAULT_COUNT,
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
    )

    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
    )

    parser.add_argument(
        "--difficulty",
        choices=DIFFICULTIES,
        default=None,
    )

    args = parser.parse_args()

    if args.count <= 0:
        raise SystemExit(
            "--count must be greater than 0"
        )

    api_key = os.getenv(
        MISTRAL_API_KEY_ENV
    )

    if not api_key:
        raise SystemExit(
            "MISTRAL_API_KEY environment variable "
            "is not set."
        )

    client = MistralClient(
        api_key=api_key,
        model=args.model,
    )

    output = (
        args.output.resolve()
    )

    output.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("=" * 80)
    print("[fixtures] MISTRAL FORM GENERATOR")
    print("=" * 80)
    print(
        f"[fixtures] output: {output}"
    )
    print(
        f"[fixtures] count: {args.count}"
    )
    print(
        f"[fixtures] model: {args.model}"
    )
    print("=" * 80)

    manifest = []

    for index in range(
        1,
        args.count + 1,
    ):

        difficulty = (
            args.difficulty
            or difficulty_for(index)
        )

        seed = (
            args.seed + index
        )

        print()
        print(
            f"[fixtures] "
            f"{index}/{args.count} "
            f"difficulty={difficulty}"
        )

        started = time.monotonic()

        try:

            fixture = generate_fixture(
                client=client,
                index=index,
                difficulty=difficulty,
                seed=seed,
            )

            name = re.sub(
                r"[^a-zA-Z0-9_-]+",
                "_",
                str(
                    fixture.get(
                        "name",
                        f"fixture_{index}",
                    )
                ).strip(),
            ).lower()

            if not name:
                name = (
                    f"fixture_{index}"
                )

            filename = (
                f"form_{index:03d}_{name}.html"
            )

            path = (
                output / filename
            )

            path.write_text(
                fixture["html"],
                encoding="utf-8",
            )

            metadata_path = (
                output
                / f"form_{index:03d}_{name}.json"
            )

            metadata = {
                "id": index,
                "name": name,
                "description": fixture.get(
                    "description",
                    "",
                ),
                "difficulty": fixture.get(
                    "difficulty",
                    difficulty,
                ),
                "pages": fixture.get(
                    "pages",
                    1,
                ),
                "features": fixture.get(
                    "features",
                    [],
                ),
                "expected_required_fields": fixture.get(
                    "expected_required_fields",
                    [],
                ),
                "html_file": str(path),
                "generated_by": "mistral",
                "model": args.model,
                "seed": seed,
                "generation_seconds": round(
                    time.monotonic()
                    - started,
                    2,
                ),
            }

            metadata_path.write_text(
                json.dumps(
                    metadata,
                    indent=2,
                ),
                encoding="utf-8",
            )

            manifest.append(
                metadata
            )

            print(
                f"[fixtures] CREATED: "
                f"{filename}"
            )

        except Exception as exc:

            print(
                f"[fixtures] FAILED "
                f"{index}: "
                f"{type(exc).__name__}: {exc}"
            )

    manifest_path = (
        output / "manifest.json"
    )

    manifest_path.write_text(
        json.dumps(
            {
                "count": len(manifest),
                "requested": args.count,
                "seed": args.seed,
                "model": args.model,
                "forms": manifest,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print()
    print("=" * 80)
    print(
        f"[fixtures] Generated: "
        f"{len(manifest)}/{args.count}"
    )
    print(
        f"[fixtures] Manifest: "
        f"{manifest_path}"
    )
    print("=" * 80)

    return (
        0
        if len(manifest) == args.count
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(
        main()
    )