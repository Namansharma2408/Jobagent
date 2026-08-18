#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path


# ============================================================
# Configuration
# ============================================================

DEFAULT_OUTPUT = "tests/forms/generated"
DEFAULT_COUNT = 50

FIRST_NAME = "Naman"
LAST_NAME = "Sharma"
FULL_NAME = "Naman Sharma"
EMAIL = "namansharma.techwork@gmail.com"
PHONE = "8708450013"
COUNTRY_CODE = "+91"


# ============================================================
# Helpers
# ============================================================


def esc(value: str) -> str:
    return (
        value
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def base_html(
    title: str,
    body: str,
    script: str,
) -> str:

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">

<title>{esc(title)}</title>

<style>
    body {{
        font-family: Arial, sans-serif;
        margin: 30px;
        max-width: 900px;
    }}

    .form-page {{
        display: none;
    }}

    .form-page.active {{
        display: block;
    }}

    .field {{
        margin-bottom: 18px;
    }}

    label {{
        display: block;
        margin-bottom: 6px;
        font-weight: 600;
    }}

    input,
    select,
    textarea,
    button {{
        font-size: 16px;
        padding: 8px;
    }}

    input,
    select,
    textarea {{
        width: 100%;
        box-sizing: border-box;
    }}

    .radio-group,
    .checkbox-group {{
        margin-top: 8px;
    }}

    .radio-group label,
    .checkbox-group label {{
        font-weight: normal;
        display: block;
        margin: 6px 0;
    }}

    .actions {{
        display: flex;
        gap: 10px;
        margin-top: 25px;
    }}

    .error {{
        color: #b00020;
        margin-top: 6px;
    }}

    .hidden {{
        display: none;
    }}
</style>
</head>

<body>

<h1>{esc(title)}</h1>

<form id="application-form">

{body}

</form>

<script>
{script}
</script>

</body>
</html>
"""


def field_text(
    question: str,
    name: str,
    *,
    required: bool = True,
    input_type: str = "text",
    placeholder: str = "",
) -> str:

    required_attr = "required" if required else ""

    return f"""
<div class="field">
    <label for="{esc(name)}">
        {esc(question)}
        {"*" if required else ""}
    </label>

    <input
        id="{esc(name)}"
        name="{esc(name)}"
        type="{esc(input_type)}"
        placeholder="{esc(placeholder)}"
        {required_attr}
    >

    <div
        class="error"
        data-error-for="{esc(name)}"
    ></div>
</div>
"""


def field_select(
    question: str,
    name: str,
    options: list[tuple[str, str]],
    *,
    required: bool = True,
) -> str:

    required_attr = "required" if required else ""

    option_html = [
        '<option value="">Select...</option>'
    ]

    for value, label in options:

        option_html.append(
            (
                f'<option value="{esc(value)}">'
                f'{esc(label)}'
                f"</option>"
            )
        )

    return f"""
<div class="field">
    <label for="{esc(name)}">
        {esc(question)}
        {"*" if required else ""}
    </label>

    <select
        id="{esc(name)}"
        name="{esc(name)}"
        {required_attr}
    >
        {"".join(option_html)}
    </select>

    <div
        class="error"
        data-error-for="{esc(name)}"
    ></div>
</div>
"""


def field_radio(
    question: str,
    name: str,
    options: list[tuple[str, str]],
    *,
    required: bool = True,
) -> str:

    required_note = "*" if required else ""

    radios = []

    for index, (value, label) in enumerate(
        options
    ):

        radio_id = (
            f"{name}_{index}"
        )

        radios.append(
            f"""
<label for="{esc(radio_id)}">
    <input
        id="{esc(radio_id)}"
        name="{esc(name)}"
        value="{esc(value)}"
        type="radio"
        {"required" if required else ""}
    >
    {esc(label)}
</label>
"""
        )

    return f"""
<div class="field">
    <fieldset>
        <legend>
            {esc(question)}
            {required_note}
        </legend>

        <div
            class="radio-group"
            data-group="{esc(name)}"
        >
            {"".join(radios)}
        </div>
    </fieldset>

    <div
        class="error"
        data-error-for="{esc(name)}"
    ></div>
</div>
"""


def field_checkbox(
    question: str,
    name: str,
    *,
    required: bool = True,
) -> str:

    return f"""
<div class="field">
    <label
        for="{esc(name)}"
    >
        <input
            id="{esc(name)}"
            name="{esc(name)}"
            type="checkbox"
            {"required" if required else ""}
        >
        {esc(question)}
        {"*" if required else ""}
    </label>

    <div
        class="error"
        data-error-for="{esc(name)}"
    ></div>
</div>
"""


def field_file(
    question: str,
    name: str,
    *,
    required: bool = True,
) -> str:

    return f"""
<div class="field">
    <label for="{esc(name)}">
        {esc(question)}
        {"*" if required else ""}
    </label>

    <input
        id="{esc(name)}"
        name="{esc(name)}"
        type="file"
        {"required" if required else ""}
    >
</div>
"""


# ============================================================
# Shared application behavior
# ============================================================


MULTI_PAGE_JS = r"""
let currentPage = 0;

const pages = Array.from(
    document.querySelectorAll(".form-page")
);

const nextButton = document.getElementById(
    "next-button"
);

const backButton = document.getElementById(
    "back-button"
);

const reviewButton = document.getElementById(
    "review-button"
);

const submitButton = document.getElementById(
    "submit-button"
);

const status = document.getElementById(
    "status"
);


function visiblePage() {
    return pages[currentPage];
}


function requiredFieldsComplete(page) {

    const controls = Array.from(
        page.querySelectorAll(
            "input, select, textarea"
        )
    );

    for (const control of controls) {

        if (
            !control.required ||
            control.disabled
        ) {
            continue;
        }

        if (
            control.type === "radio"
        ) {

            const group = page.querySelectorAll(
                `input[type="radio"][name="${CSS.escape(control.name)}"]`
            );

            if (
                !Array.from(group)
                    .some(item => item.checked)
            ) {
                return false;
            }

            continue;
        }

        if (
            control.type === "checkbox"
        ) {

            if (!control.checked) {
                return false;
            }

            continue;
        }

        if (!control.value.trim()) {
            return false;
        }
    }

    return true;
}


function showPage(index) {

    currentPage = index;

    pages.forEach(
        (page, pageIndex) => {
            page.classList.toggle(
                "active",
                pageIndex === currentPage
            );
        }
    );

    backButton.style.display =
        currentPage === 0
            ? "none"
            : "inline-block";

    nextButton.style.display =
        currentPage < pages.length - 1
            ? "inline-block"
            : "none";

    reviewButton.style.display =
        currentPage === pages.length - 1
            ? "inline-block"
            : "none";

    submitButton.style.display =
        "none";

    status.textContent = "";
}


nextButton?.addEventListener(
    "click",
    (event) => {

        event.preventDefault();

        const page = visiblePage();

        if (!requiredFieldsComplete(page)) {
            status.textContent =
                "Required fields are incomplete.";
            return;
        }

        showPage(
            currentPage + 1
        );
    }
);


backButton?.addEventListener(
    "click",
    (event) => {

        event.preventDefault();

        if (currentPage > 0) {
            showPage(
                currentPage - 1
            );
        }
    }
);


reviewButton?.addEventListener(
    "click",
    (event) => {

        event.preventDefault();

        if (
            !requiredFieldsComplete(
                visiblePage()
            )
        ) {
            status.textContent =
                "Required fields are incomplete.";
            return;
        }

        reviewButton.style.display =
            "none";

        submitButton.style.display =
            "inline-block";

        status.textContent =
            "Review page ready.";
    }
);


submitButton?.addEventListener(
    "click",
    (event) => {

        event.preventDefault();

        if (
            !requiredFieldsComplete(
                visiblePage()
            )
        ) {
            status.textContent =
                "Required fields are incomplete.";
            return;
        }

        status.textContent =
            "Application submitted successfully.";

        document.body.dataset.submitted =
            "true";
    }
);


showPage(0);
"""


BUTTONS = """
<div class="actions">
    <button
        type="button"
        id="back-button"
    >
        Back
    </button>

    <button
        type="button"
        id="next-button"
    >
        Next
    </button>

    <button
        type="button"
        id="review-button"
    >
        Review
    </button>

    <button
        type="button"
        id="submit-button"
    >
        Submit application
    </button>
</div>

<div id="status"></div>
"""


# ============================================================
# Individual form generators
# ============================================================


def form_basic() -> str:

    body = f"""
<div class="form-page active">

    {field_text(
        "First name",
        "first_name",
    )}

    {field_text(
        "Last name",
        "last_name",
    )}

    {field_text(
        "Email address",
        "email",
        input_type="email",
    )}

    {field_text(
        "Mobile phone number",
        "phone",
        input_type="tel",
    )}

    {BUTTONS}

</div>
"""

    return base_html(
        "Basic application",
        body,
        MULTI_PAGE_JS,
    )


def form_phone_country_code() -> str:

    country_options = [
        ("+1", "United States (+1)"),
        ("+44", "United Kingdom (+44)"),
        ("+91", "India (+91)"),
        ("+61", "Australia (+61)"),
        ("+81", "Japan (+81)"),
        ("+49", "Germany (+49)"),
    ]

    body = f"""
<div class="form-page active">

    {field_select(
        "Phone country code",
        "phone_country_code",
        country_options,
    )}

    {field_text(
        "Mobile phone number",
        "phone",
        input_type="tel",
    )}

    {field_text(
        "Email address",
        "email",
        input_type="email",
    )}

    {BUTTONS}

</div>
"""

    return base_html(
        "Phone country code",
        body,
        MULTI_PAGE_JS,
    )


def form_radio() -> str:

    body = f"""
<div class="form-page active">

    {field_radio(
        "Are you legally authorized to work in India?",
        "work_authorization",
        [
            ("yes", "Yes"),
            ("no", "No"),
        ],
    )}

    {field_radio(
        "Will you require sponsorship?",
        "sponsorship",
        [
            ("yes", "Yes"),
            ("no", "No"),
        ],
    )}

    {BUTTONS}

</div>
"""

    return base_html(
        "Radio questions",
        body,
        MULTI_PAGE_JS,
    )


def form_checkbox() -> str:

    body = f"""
<div class="form-page active">

    {field_checkbox(
        "I confirm that the information provided is accurate.",
        "confirm_information",
    )}

    {field_checkbox(
        "I agree to receive communications.",
        "communications",
        required=False,
    )}

    {BUTTONS}

</div>
"""

    return base_html(
        "Checkbox questions",
        body,
        MULTI_PAGE_JS,
    )


def form_select() -> str:

    body = f"""
<div class="form-page active">

    {field_select(
        "Preferred language",
        "language",
        [
            ("english", "English"),
            ("hindi", "Hindi"),
            ("french", "French"),
            ("german", "German"),
        ],
    )}

    {field_select(
        "Current city",
        "city",
        [
            ("delhi", "Delhi"),
            ("bengaluru", "Bengaluru"),
            ("mumbai", "Mumbai"),
            ("hyderabad", "Hyderabad"),
        ],
    )}

    {BUTTONS}

</div>
"""

    return base_html(
        "Select fields",
        body,
        MULTI_PAGE_JS,
    )


def form_textarea() -> str:

    body = f"""
<div class="form-page active">

    <div class="field">

        <label for="why_role">
            Why are you interested in this role?*
        </label>

        <textarea
            id="why_role"
            name="why_role"
            required
            rows="5"
        ></textarea>

    </div>

    <div class="field">

        <label for="experience">
            Describe your relevant experience.*
        </label>

        <textarea
            id="experience"
            name="experience"
            required
            rows="5"
        ></textarea>

    </div>

    {BUTTONS}

</div>
"""

    return base_html(
        "Text areas",
        body,
        MULTI_PAGE_JS,
    )


def form_multiple_pages() -> str:

    page_one = f"""
<div class="form-page active">

    <h2>Personal details</h2>

    {field_text(
        "First name",
        "first_name",
    )}

    {field_text(
        "Last name",
        "last_name",
    )}

    {field_text(
        "Email address",
        "email",
        input_type="email",
    )}

    {field_text(
        "Mobile phone number",
        "phone",
        input_type="tel",
    )}

    {BUTTONS}

</div>
"""

    page_two = f"""
<div class="form-page">

    <h2>Professional details</h2>

    {field_text(
        "Years of experience",
        "experience_years",
        input_type="number",
    )}

    {field_select(
        "Highest qualification",
        "degree",
        [
            ("btech", "Bachelor of Technology"),
            ("bsc", "Bachelor of Science"),
            ("mtech", "Master of Technology"),
            ("msc", "Master of Science"),
        ],
    )}

    {field_radio(
        "Are you willing to relocate?",
        "relocate",
        [
            ("yes", "Yes"),
            ("no", "No"),
        ],
    )}

    {BUTTONS}

</div>
"""

    page_three = f"""
<div class="form-page">

    <h2>Additional details</h2>

    {field_text(
        "LinkedIn profile",
        "linkedin_url",
        input_type="url",
        required=False,
    )}

    {field_text(
        "GitHub profile",
        "github",
        input_type="url",
        required=False,
    )}

    {field_textarea(
        "Why are you a good fit?",
        "fit",
    )}

    {BUTTONS}

</div>
"""

    return base_html(
        "Multi-page application",
        page_one + page_two + page_three,
        MULTI_PAGE_JS,
    )


def field_textarea(
    question: str,
    name: str,
) -> str:

    return f"""
<div class="field">

    <label for="{esc(name)}">
        {esc(question)}*
    </label>

    <textarea
        id="{esc(name)}"
        name="{esc(name)}"
        required
        rows="5"
    ></textarea>

    <div
        class="error"
        data-error-for="{esc(name)}"
    ></div>

</div>
"""


def form_dynamic() -> str:

    body = f"""
<div class="form-page active">

    {field_radio(
        "Are you legally authorized to work in India?",
        "authorized",
        [
            ("yes", "Yes"),
            ("no", "No"),
        ],
    )}

    <div
        id="sponsorship-container"
        class="hidden"
    >

        {field_radio(
            "Will you require visa sponsorship?",
            "visa_sponsorship",
            [
                ("yes", "Yes"),
                ("no", "No"),
            ],
        )}

    </div>

    <div
        id="relocation-container"
        class="hidden"
    >

        {field_select(
            "Preferred relocation location",
            "relocation_location",
            [
                ("bangalore", "Bengaluru"),
                ("delhi", "Delhi"),
                ("mumbai", "Mumbai"),
                ("hyderabad", "Hyderabad"),
            ],
            required=False,
        )}

    </div>

    {BUTTONS}

</div>
"""

    script = MULTI_PAGE_JS + r"""

document
    .querySelectorAll(
        'input[name="authorized"]'
    )
    .forEach(
        input => {

            input.addEventListener(
                "change",
                () => {

                    const container =
                        document.getElementById(
                            "sponsorship-container"
                        );

                    if (
                        input.checked
                        && input.value === "yes"
                    ) {

                        container.classList.remove(
                            "hidden"
                        );

                        container
                            .querySelectorAll(
                                "input"
                            )
                            .forEach(
                                item => {
                                    item.required = true;
                                }
                            );

                    } else {

                        container.classList.add(
                            "hidden"
                        );

                        container
                            .querySelectorAll(
                                "input"
                            )
                            .forEach(
                                item => {
                                    item.required = false;
                                }
                            );
                    }
                }
            );

        }
    );


document
    .querySelectorAll(
        'input[name="visa_sponsorship"]'
    )
    .forEach(
        input => {

            input.addEventListener(
                "change",
                () => {

                    const relocation =
                        document.getElementById(
                            "relocation-container"
                        );

                    if (
                        input.checked
                        && input.value === "no"
                    ) {

                        relocation.classList.remove(
                            "hidden"
                        );

                    }

                }
            );

        }
    );
"""

    return base_html(
        "Dynamic conditional form",
        body,
        script,
    )


def form_combobox() -> str:

    body = f"""
<div class="form-page active">

    <div class="field">

        <label for="city_combo">
            Current city*
        </label>

        <input
            id="city_combo"
            name="city"
            role="combobox"
            aria-expanded="false"
            autocomplete="off"
            required
        >

        <div
            id="city_options"
            role="listbox"
            class="hidden"
        >
            <div
                role="option"
                data-value="delhi"
            >
                Delhi
            </div>

            <div
                role="option"
                data-value="bengaluru"
            >
                Bengaluru
            </div>

            <div
                role="option"
                data-value="mumbai"
            >
                Mumbai
            </div>

            <div
                role="option"
                data-value="hyderabad"
            >
                Hyderabad
            </div>
        </div>

    </div>

    {BUTTONS}

</div>
"""

    script = MULTI_PAGE_JS + r"""

const combo =
    document.getElementById(
        "city_combo"
    );

const options =
    document.querySelectorAll(
        "#city_options [role='option']"
    );

const optionContainer =
    document.getElementById(
        "city_options"
    );


combo.addEventListener(
    "focus",
    () => {

        optionContainer.classList.remove(
            "hidden"
        );

        combo.setAttribute(
            "aria-expanded",
            "true"
        );
    }
);


combo.addEventListener(
    "input",
    () => {

        const query =
            combo.value
                .toLowerCase()
                .trim();

        optionContainer
            .classList.remove(
                "hidden"
            );

        options.forEach(
            option => {

                option.style.display =
                    option.textContent
                        .toLowerCase()
                        .includes(query)
                        ? "block"
                        : "none";

            }
        );
    }
);


options.forEach(
    option => {

        option.addEventListener(
            "click",
            () => {

                combo.value =
                    option.textContent
                        .trim();

                combo.dataset.value =
                    option.dataset.value;

                combo.setAttribute(
                    "aria-expanded",
                    "false"
                );

                optionContainer.classList.add(
                    "hidden"
                );
            }
        );

    }
);
"""

    return base_html(
        "Custom combobox",
        body,
        script,
    )


def form_file_upload() -> str:

    body = f"""
<div class="form-page active">

    {field_file(
        "Upload your resume",
        "resume",
    )}

    {field_text(
        "Email address",
        "email",
        input_type="email",
    )}

    {BUTTONS}

</div>
"""

    return base_html(
        "Resume upload",
        body,
        MULTI_PAGE_JS,
    )


def form_validation() -> str:

    body = f"""
<div class="form-page active">

    {field_text(
        "Email address",
        "email",
        input_type="email",
    )}

    {field_text(
        "Years of experience",
        "experience_years",
        input_type="number",
    )}

    {BUTTONS}

</div>
"""

    script = MULTI_PAGE_JS + r"""

document
    .getElementById(
        "next-button"
    )
    .addEventListener(
        "click",
        () => {

            const email =
                document.getElementById(
                    "email"
                );

            const years =
                document.getElementById(
                    "experience_years"
                );

            if (
                email.value
                && !email.value.includes("@")
            ) {

                email.setCustomValidity(
                    "Invalid email"
                );

            } else {

                email.setCustomValidity(
                    ""
                );

            }

            if (
                years.value
                && Number(years.value) < 0
            ) {

                years.setCustomValidity(
                    "Experience cannot be negative"
                );

            } else {

                years.setCustomValidity(
                    ""
                );
            }
        }
    );
"""

    return base_html(
        "Validation form",
        body,
        script,
    )


# ============================================================
# Form catalog
# ============================================================


FORM_GENERATORS = [
    (
        "basic",
        form_basic,
    ),
    (
        "phone_country_code",
        form_phone_country_code,
    ),
    (
        "radio",
        form_radio,
    ),
    (
        "checkbox",
        form_checkbox,
    ),
    (
        "select",
        form_select,
    ),
    (
        "textarea",
        form_textarea,
    ),
    (
        "multiple_pages",
        form_multiple_pages,
    ),
    (
        "dynamic",
        form_dynamic,
    ),
    (
        "combobox",
        form_combobox,
    ),
    (
        "file_upload",
        form_file_upload,
    ),
    (
        "validation",
        form_validation,
    ),
]


# ============================================================
# Main
# ============================================================


def main() -> int:

    parser = argparse.ArgumentParser(
        description=(
            "Generate synthetic application "
            "form HTML fixtures."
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

    args = parser.parse_args()

    if args.count <= 0:
        raise SystemExit(
            "--count must be greater than 0"
        )

    random.seed(
        args.seed
    )

    output = (
        args.output.resolve()
    )

    output.mkdir(
        parents=True,
        exist_ok=True,
    )

    print(
        f"[fixtures] Output: {output}"
    )

    print(
        f"[fixtures] Count: {args.count}"
    )

    print(
        f"[fixtures] Templates: "
        f"{len(FORM_GENERATORS)}"
    )

    manifest = []

    for index in range(
        1,
        args.count + 1,
    ):

        name, generator = (
            FORM_GENERATORS[
                (index - 1)
                % len(FORM_GENERATORS)
            ]
        )

        html = generator()

        filename = (
            f"form_{index:03d}_{name}.html"
        )

        path = (
            output / filename
        )

        path.write_text(
            html,
            encoding="utf-8",
        )

        manifest.append(
            {
                "id": index,
                "name": name,
                "file": str(
                    path
                ),
            }
        )

        print(
            f"[fixtures] Created "
            f"{filename}"
        )

    manifest_path = (
        output / "manifest.json"
    )

    manifest_path.write_text(
        json.dumps(
            {
                "count": len(
                    manifest
                ),
                "seed": args.seed,
                "forms": manifest,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print(
        f"[fixtures] Manifest: "
        f"{manifest_path}"
    )

    print(
        "[fixtures] Done."
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(
        main()
    )