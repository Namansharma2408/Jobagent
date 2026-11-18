# Browser Form Mapping

**Version**: 1.0
**Date**: 2026-11-03
**Purpose**: Document deterministic mapping from validated answers to DOM controls.

---

## 1. Mapping Architecture

```
ValidatedAnswer (WS2)
        │
        ▼
map_answers_to_form_controls()
        │
        ├── Match by canonical question text
        │
        ├── Validate against field options
        │
        ├── Build resolver_hints dict
        │
        ▼
FormEngine.process(page, resolver_hints)
        │
        ▼
DynamicFormRunner._resolve_with_pipeline()
        │
        ├── Priority 1: resolver_hints (intelligence)
        ├── Priority 2: Country resolver
        ├── Priority 3: Legacy deterministic
        ├── Priority 4: Verified cache
        └── Priority 5: LLM fallback
        │
        ▼
FormExecutor.fill_field()
        │
        ▼
FormVerifier.verify_fill()
```

---

## 2. Field Type Mappings

### 2.1 Text Input (`FieldKind.TEXT` / `AnswerType.TEXT`)

**DOM**: `<input type="text">`, `<input type="search">`, `<input>` (no type)

**Mapping**:
```python
resolver_hints[field_id] = {
    "answer_value": "text string",
    "answer_text": "text string",  # Same for text
    "validation_status": "READY",
}
```

**Fill Action**: `element.fill(answer_value)`
**Verify**: `element.input_value() == answer_value`

**Edge Cases**:
- Placeholder text ≠ value
- Readonly fields → skip (warn)
- Maxlength attribute → truncate with warning

---

### 2.2 Textarea (`FieldKind.TEXTAREA` / `AnswerType.TEXTAREA`)

**DOM**: `<textarea>`

**Mapping**: Same as text input

**Fill Action**: `element.fill(answer_value)`
**Verify**: `element.input_value() == answer_value`

**Edge Cases**:
- Word/char limits → enforce before fill
- Rich text editors (contenteditable) → special handling needed

---

### 2.3 Email (`FieldKind.EMAIL` / `AnswerType.EMAIL`)

**DOM**: `<input type="email">`

**Mapping**: Same as text input

**Validation**:
- Format: `^[^@]+@[^@]+\.[^@]+$`
- Must match `ContactInfo.email` exactly

**Fill Action**: `element.fill(email)`
**Verify**: `element.input_value() == email`

---

### 2.4 Phone (`FieldKind.PHONE` / `AnswerType.PHONE`)

**DOM**: `<input type="tel">`, `<input type="text">` with phone mask

**Mapping**:
```python
resolver_hints[field_id] = {
    "answer_value": "+91 9876543210",  # Full with country code
    "validation_status": "READY",
}
```

**Complex Case - Phone Group**:
Some forms split phone into country code + number:
```html
<select id="phone-country">  <!-- FieldKind.SELECT -->
<input type="tel" id="phone-number">  <!-- FieldKind.TEXT -->
```

**Mapping**:
```python
# Country code field
resolver_hints["phone-country"] = {
    "answer_value": "+91",
    "selected_options": ["+91"],
}

# Number field
resolver_hints["phone-number"] = {
    "answer_value": "9876543210",
}
```

**Fill Order**: Country code first, then number

**Verify**: Both fields match expected values

---

### 2.5 Number / Integer (`FieldKind.NUMBER` / `AnswerType.NUMBER`, `AnswerType.INTEGER`)

**DOM**: `<input type="number">`, `<input type="text">` with numeric mask

**Mapping**:
```python
resolver_hints[field_id] = {
    "answer_value": 5,  # Integer or float
    "answer_text": "5",
    "validation_status": "READY",
}
```

**Fill Action**: `element.fill(str(value))`
**Verify**: `float(element.input_value()) == value`

**Validation**:
- Min/max attributes respected
- Step attribute (e.g., step="1" → integer only)
- Negative allowed only if field permits

---

### 2.6 Date (`FieldKind.DATE` / `AnswerType.DATE`)

**DOM**: `<input type="date">`, `<input type="text">` with date picker

**Mapping**:
```python
resolver_hints[field_id] = {
    "answer_value": "2026-01-15",  # ISO format YYYY-MM-DD
    "answer_text": "January 15, 2026",
    "validation_status": "READY",
}
```

**Formats Supported**:
- `YYYY-MM-DD` (HTML5 standard)
- `DD/MM/YYYY` (European)
- `MM/DD/YYYY` (US)

**Fill Action**:
- `type="date"`: `element.fill("2026-01-15")`
- Text with picker: May need JS to set value directly

**Verify**: Parse both as date, compare

---

### 2.7 URL (`FieldKind.URL` / `AnswerType.URL`)

**DOM**: `<input type="url">`

**Mapping**: Same as text input

**Validation**: Must be valid URL (http/https)

**Common Fields**: LinkedIn, GitHub, Portfolio, Personal Website

**Mapping**: DIRECT_RETRIEVAL from `ContactInfo`

---

### 2.8 Select / Combobox (`FieldKind.SELECT`, `FieldKind.COMBOBOX` / `AnswerType.SELECT`)

**DOM**: `<select>`, `[role="combobox"]`, custom dropdowns

**Mapping**:
```python
resolver_hints[field_id] = {
    "answer_value": "senior",  # Option VALUE (not label)
    "answer_text": "Senior (5-8 years)",
    "selected_options": ["senior"],
    "validation_status": "READY",
}
```

**Critical Rules**:
1. **Match by VALUE not label** - `option.value` attribute
2. **Exact match required** - no fuzzy matching
3. **Option must exist** - validate against `field.options`
4. **Single select** - exactly one option
5. **Enabled check** - skip disabled options

**Option Validation**:
```python
field_options = [opt.value for opt in field.options]
invalid = [o for o in selected_options if o not in field_options]
if invalid:
    validation_status = "BLOCKED"
    review_reason = f"Options {invalid} not available. Available: {field_options}"
```

**Combobox Handling**:
- May allow free text + suggestions
- If answer not in options → treat as text input (if allowed)
- Otherwise → BLOCKED

---

### 2.9 Radio Group (`FieldKind.RADIO` / `AnswerType.RADIO`)

**DOM**: `<input type="radio">` with shared `name` or `role="radiogroup"`

**Mapping**: Same as Select

**Group Handling**:
- All radios with same `name` = one group
- Exactly one selection per group
- `field.group_id` tracks group

**Mapping**:
```python
resolver_hints[field_id] = {
    "selected_options": ["yes"],  # Value of selected radio
}
```

**Fill Action**: Click the radio input with matching value
**Verify**: `element.is_checked() == True`

**Polarity Check**:
- Question: "Are you authorized?" → Options: "Yes", "No"
- Answer: "Yes" → select radio with value="yes"
- **Never** select "No" for positive assertion

---

### 2.10 Checkbox (`FieldKind.CHECKBOX` / `AnswerType.CHECKBOX`)

**DOM**: `<input type="checkbox">`, `[role="checkbox"]`

**Single Checkbox (Boolean)**:
```html
<input type="checkbox" name="agree_terms">
<label>I agree to terms</label>
```

**Mapping**:
```python
resolver_hints[field_id] = {
    "answer_value": True,  # or "yes", "on", "true"
    "selected_options": ["on"],  # Checkbox value when checked
    "validation_status": "READY",
}
```

**Fill Action**:
- If `answer_value` truthy and not checked → click
- If falsy and checked → click to uncheck

**Verify**: `element.is_checked() == expected_boolean`

**Checkbox Group (Multi-select)**:
```html
<fieldset>
  <legend>Skills</legend>
  <input type="checkbox" name="skills" value="python"> Python
  <input type="checkbox" name="skills" value="java"> Java
</fieldset>
```

**Mapping**:
```python
resolver_hints[field_id_python] = {"selected_options": ["python"]}
resolver_hints[field_id_java] = {"selected_options": ["java"]}
```

**Rules**:
- Each checkbox = independent field
- Check all that match answer
- Uncheck all that don't match
- **Never** check all to satisfy "required"

**Decline Options**:
- If option label contains "decline", "prefer not", "do not wish"
- Mark `is_decline_option = true`
- Only select if candidate explicitly chose to decline

---

### 2.11 File Upload (`FieldKind.FILE` / `AnswerType.FILE`)

**DOM**: `<input type="file">`

**Mapping**:
```python
resolver_hints[field_id] = {
    "answer_value": "/path/to/tailored_resume.pdf",
    "answer_text": "tailored_resume.pdf",
    "validation_status": "READY",
}
```

**Critical Requirements**:
1. **Must be verified tailored resume** - see Resume Policy
2. **File must exist** - `os.path.exists(path)`
3. **PDF verification** - `pdfplumber` extracts text, non-empty
3. **File size** - check site limits (usually <10MB)

**Fill Action**: `element.set_input_files(path)`
**Verify**: Cannot verify value directly; check for success indicator

**Multiple Files**:
- `multiple` attribute → accept list of paths
- Map each file to purpose (resume, cover letter, transcript)

---

### 2.12 Custom Widgets

**Common Types**:
- **Date range picker**: Two date fields (start, end)
- **Salary range**: Two number fields (min, max) or single with format
- **Location autocomplete**: Text input → select from suggestions
- **Skill tags**: Multi-select with chip UI
- **Rich text editor**: `contenteditable` div or iframe

**Strategy**:
1. Try standard mapping first
2. If custom widget detected → HUMAN_REVIEW
3. Log widget type for future automation

**Detection**:
```python
custom_indicators = [
    "[contenteditable]",
    ".rich-text-editor",
    ".date-range-picker",
    ".salary-slider",
    ".tag-input",
    "[role='listbox']",  # Custom dropdown
]
```

---

## 3. Option Validation Details

### 3.1 Value vs Label Matching

```python
# Field options from scanner:
field.options = [
    FormOption(value="senior", label="Senior (5-8 years)"),
    FormOption(value="lead", label="Lead/Principal"),
]

# Answer from intelligence:
answer.selected_options = ["Senior (5-8 years)"]  # WRONG - label not value

# Correct:
answer.selected_options = ["senior"]  # Value
```

**Rule**: Always match by `option.value`, never `option.label`

### 3.2 Case Sensitivity

- Values: **Case-sensitive** match
- Labels: Case-insensitive for display only

### 3.3 Polarity Validation

```python
# Question: "Are you legally authorized to work in the US?"
# Options: "Yes" (value="yes"), "No" (value="no")

# Candidate authorized → answer "Yes" → select value="yes"
# Candidate NOT authorized → answer "No" → select value="no"

# NEVER invert logic
# If question is "Are you NOT authorized?" → still select based on fact
```

**Polarity Check Function**:
```python
def validate_polarity(question_text: str, answer_value: str, options: List[Option]) -> bool:
    """Check if answer polarity matches question intent."""
    negative_indicators = ["not", "don't", "do not", "never", "unable", "without"]
    question_lower = question_text.lower()

    is_negative_question = any(neg in question_lower for neg in negative_indicators)

    # If question is negative and answer is "yes", might be inverted
    # This is a heuristic - log warning for review
    if is_negative_question and answer_value.lower() in ("yes", "true", "on"):
        logger.warning(f"Possible polarity inversion: {question_text}")
        return False
    return True
```

---

## 4. Multi-Step Form Mapping

### 4.1 Step-Aware Mapping

```python
# In ApplicationIntelligenceContext
step_question_map: Dict[int, List[str]] = {}  # step_num -> question_ids
form_steps_scanned: int = 0

# When mapping answers:
for question in question_set.questions:
    # Know which step this question came from
    source_step = get_source_step(question.question_id)

    # Only map to fields on current step
    if current_step == source_step:
        map_to_field(question)
```

### 4.2 Repeated Questions Across Steps

```python
# _merge_question_sets() tracks source_steps
question.source_steps = [1, 3]  # Appeared on steps 1 and 3

# When mapping:
for field_id, question in field_to_question.items():
    # If question appeared on multiple steps
    # Ensure same answer used everywhere
    if question.question_id in generated_answers:
        use_same_answer(field_id, generated_answers[question.question_id])
```

---

## 5. Verification & Rollback

### 5.1 Post-Fill Verification

```python
# In FormVerifier.verify_fill()
for field in snapshot.fields:
    if field.field_id in filled_field_ids:
        expected = resolver_hints[field.field_id]["answer_value"]
        actual = get_field_value(field)

        if not values_match(expected, actual):
            logger.error(f"Verification failed: {field.field_id} expected={expected} actual={actual}")
            return False
```

### 5.2 Rollback on Failure

If verification fails:
1. Log failure with details
2. Attempt to clear and re-fill (once)
3. If still fails → mark field as unresolved
4. Continue with other fields
5. At end: if critical fields failed → HITL

---

## 6. Configuration

```yaml
# config/automation.yaml
form_mapping:
  strict_option_validation: true
  polarity_check: true
  verify_after_fill: true
  max_fill_retries: 1

  # Custom widget handling
  custom_widgets:
    date_range_picker: "human_review"
    salary_slider: "human_review"
    rich_text_editor: "human_review"
    tag_input: "human_review"

  # File upload
  file_upload:
    max_size_mb: 10
    allowed_types: ["pdf"]
    verify_pdf_extraction: true
```

---

## 7. Testing Requirements

### 7.1 Unit Tests Per Field Type

| Field Type | Test Cases |
|------------|------------|
| TEXT | Basic fill, maxlength, readonly, special chars |
| EMAIL | Valid/invalid format, case sensitivity |
| PHONE | With/without country code, formatting |
| NUMBER | Integer/float, min/max, step, negative |
| DATE | ISO format, locale formats, date picker |
| SELECT | Exact value match, missing option, disabled option |
| RADIO | Group selection, polarity, required |
| CHECKBOX | Single boolean, multi-select, decline option |
| FILE | Path exists, PDF valid, size limit, multiple |

### 7.2 Integration Tests

- Full form scan → extract → classify → answer → map → fill → verify
- Multi-step form with repeated questions
- High-risk question blocking
- Option validation rejection
- Verification failure rollback

---

## 8. Observability

**Log Fields**:
```json
{
  "application_id": 12345,
  "job_id": "linkedin_123",
  "stage": "form_mapping",
  "field_id": "experience_years",
  "question_id": "q_a1b2c3",
  "subcategory": "TOTAL_EXPERIENCE_YEARS",
  "answer_value": 5,
  "selected_options": [],
  "validation_status": "READY",
  "mapped": true,
  "fill_verified": true,
  "duration_ms": 5
}
```

**Metrics**:
- Mapping success rate
- Option validation failure rate
- Verification failure rate
- Fill retry count
