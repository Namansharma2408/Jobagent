# Persistence and Audit Design

**Version**: 1.0
**Date**: 2026-11-03
**Purpose**: Define persistence schema, audit trail, and data integrity for Application Intelligence.

---

## 1. Persistence Strategy

### 1.1 Design Principles

1. **Use existing Django models** where possible (`Application`, `ApplicationQuestion`)
2. **Extend, don't duplicate** - add JSON fields for structured intelligence data
3. **Schema versioning** on every persisted intelligence object
4. **Idempotent writes** - same input = same persisted state
5. **Audit trail** - every change tracked with timestamp and actor
6. **No secrets** - never persist passwords, tokens, PII beyond what's needed

---

## 2. Database Schema

### 2.1 Existing Models (Extended)

#### Application (apps/applications/models.py)

```python
class Application(models.Model):
    id = models.AutoField(primary_key=True)
    company = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    role = models.CharField(max_length=255, null=True, blank=True)
    location = models.CharField(max_length=255, null=True, blank=True)
    url = models.TextField(null=True, blank=True)
    job_description = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=30, default="discovered", db_index=True)
    metadata_json = models.TextField(default="{}")  # EXTENDED
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
```

**metadata_json Extended Structure**:
```json
{
  "schema_version": "1.0",
  "job_intelligence": {
    "job_context": {...},
    "job_classification": {...},
    "extraction_warnings": [...],
    "completeness": "partial",
    "extraction_confidence": 0.85
  },
  "question_intelligence": {
    "question_set": {...},
    "classification_summary": {...},
    "total_questions": 15,
    "knockout_count": 2
  },
  "candidate_intelligence": {
    "answers_generated": 12,
    "answers_validated": 10,
    "high_risk_unresolved": 2,
    "strategies_used": {
      "DIRECT_RETRIEVAL": 5,
      "CALCULATED": 3,
      "TEMPLATE_GENERATION": 2,
      "LLM_GENERATION": 2,
      "HUMAN_REVIEW": 2
    }
  },
  "resume": {
    "master_hash": "sha256...",
    "tailored_hash": "sha256...",
    "tailoring_version": "1.0",
    "evidence_manifest": [...],
    "verification_result": "PASSED"
  },
  "audit_trail": [
    {"timestamp": "...", "event": "jd_extracted", "details": {...}},
    {"timestamp": "...", "event": "questions_classified", "details": {...}},
    {"timestamp": "...", "event": "answers_generated", "details": {...}},
    {"timestamp": "...", "event": "form_filled", "details": {...}},
    {"timestamp": "...", "event": "submitted", "details": {...}}
  ]
}
```

#### ApplicationQuestion (apps/applications/models.py)

```python
class ApplicationQuestion(models.Model):
    id = models.AutoField(primary_key=True)
    application = models.ForeignKey(Application, on_delete=models.CASCADE, ...)
    field_id = models.CharField(max_length=255)
    question = models.TextField()
    canonical_key = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    group_name = models.CharField(max_length=100, null=True, blank=True, db_index=True)
    field_kind = models.CharField(max_length=30, null=True, blank=True)
    required = models.BooleanField(default=True)
    options_json = models.TextField(null=True, blank=True)
    answer = models.TextField(null=True, blank=True)
    answer_source = models.CharField(max_length=30, null=True, blank=True)
    confidence = models.FloatField(default=0.0)
    reasoning = models.TextField(null=True, blank=True)
    graph_fact_ids_json = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=20, default="unresolved", db_index=True)
    warnings_json = models.TextField(null=True, blank=True)
    position = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
```

**Extended Usage**:
- `canonical_key` to `question.canonical_question` (v1.0)
- `answer_source` to `ValidatedAnswer.answer_strategy` (e.g., "DIRECT_RETRIEVAL")
- `confidence` to `ValidatedAnswer.confidence`
- `reasoning` to `ValidatedAnswer.review_reason` + validation details
- `graph_fact_ids_json` to `ValidatedAnswer.evidence_ids`
- `warnings_json` to validation warnings, mapping warnings
- `status` to `validation_status` (READY, NEEDS_HUMAN_REVIEW, BLOCKED, etc.)

---

### 2.2 New Models (If Needed)

#### JobIntelligence (Optional - if metadata_json insufficient)

```python
class JobIntelligence(models.Model):
    """Persisted JobContext and Classification."""
    application = models.OneToOneField(Application, on_delete=models.CASCADE, related_name="job_intelligence")
    schema_version = models.CharField(max_length=20, default="1.0")

    # JobContext (serialized)
    job_context_json = models.TextField()

    # JobClassification (serialized)
    job_classification_json = models.TextField()

    # Extraction metadata
    raw_description = models.TextField()
    extraction_method = models.CharField(max_length=20)  # DETERMINISTIC, HYBRID
    extraction_confidence = models.FloatField()
    completeness = models.CharField(max_length=20)  # complete, partial, minimal
    warnings_json = models.TextField(default="[]")

    # Timestamps
    extracted_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
```

#### QuestionIntelligence (Optional)

```python
class QuestionIntelligence(models.Model):
    """Persisted QuestionSet with classifications."""
    application = models.OneToOneField(Application, on_delete=models.CASCADE, related_name="question_intelligence")
    schema_version = models.CharField(max_length=20, default="1.0")

    question_set_json = models.TextField()  # Serialized QuestionSet
    total_questions = models.IntegerField()
    required_count = models.IntegerField()
    knockout_count = models.IntegerField()
    classified_count = models.IntegerField()
    ambiguous_count = models.IntegerField()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
```

#### AnswerValidation (Optional)

```python
class AnswerValidation(models.Model):
    """Persisted validated answers with full traceability."""
    application_question = models.ForeignKey(ApplicationQuestion, on_delete=models.CASCADE, related_name="validations")
    schema_version = models.CharField(max_length=20, default="1.0")

    # Answer content
    answer_text = models.TextField()
    answer_value = models.TextField(null=True, blank=True)  # JSON for complex values
    selected_options_json = models.TextField(default="[]")

    # Strategy & validation
    answer_strategy = models.CharField(max_length=30)  # DIRECT_RETRIEVAL, CALCULATED, etc.
    evidence_ids_json = models.TextField(default="[]")
    supported_claims_json = models.TextField(default="[]")
    confidence = models.FloatField()
    validation_status = models.CharField(max_length=30)  # READY, NEEDS_HUMAN_REVIEW, etc.
    validation_errors_json = models.TextField(default="[]")

    # Human review
    requires_human_review = models.BooleanField(default=False)
    review_reason = models.TextField(null=True, blank=True)
    reviewed_by = models.CharField(max_length=100, null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
```

#### ResumeArtifact (Optional)

```python
class ResumeArtifact(models.Model):
    """Persisted resume tailoring artifacts."""
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="resume_artifacts")
    schema_version = models.CharField(max_length=20, default="1.0")

    master_resume_hash = models.CharField(max_length=64)  # SHA256
    tailored_resume_hash = models.CharField(max_length=64)
    tailoring_version = models.CharField(max_length=20)

    # File paths
    master_resume_path = models.TextField()
    tailored_resume_path = models.TextField()

    # Evidence & verification
    evidence_manifest_json = models.TextField()  # List of evidence IDs used
    verification_result = models.CharField(max_length=20)  # PASSED, FAILED
    verification_errors_json = models.TextField(default="[]")

    # Metadata
    tailored_at = models.DateTimeField()
    uploaded = models.BooleanField(default=False)
    uploaded_at = models.DateTimeField(null=True, blank=True)
    upload_field_id = models.CharField(max_length=255, null=True, blank=True)
```

---

## 3. Persistence Operations

### 3.1 Write Path

```python
# In ApplicationIntelligenceEngine.record_outcome() and workflow hooks

def persist_job_intelligence(ctx: ApplicationIntelligenceContext):
    """Persist JobContext and Classification."""
    app = Application.objects.get(id=ctx.application_id)

    # Update metadata_json
    metadata = json.loads(app.metadata_json or "{}")
    metadata["job_intelligence"] = {
        "job_context": ctx.job_context.to_dict() if ctx.job_context else None,
        "job_classification": ctx.job_classification.to_dict() if ctx.job_classification else None,
        "extraction_warnings": ctx.jd_extraction_result.warnings if ctx.jd_extraction_result else [],
        "completeness": ctx.job_context.completeness if ctx.job_context else "minimal",
        "extraction_confidence": ctx.job_context.extraction_confidence if ctx.job_context else 0.0,
    }
    metadata["schema_version"] = "1.0"
    app.metadata_json = json.dumps(metadata)
    app.save(update_fields=["metadata_json", "updated_at"])


def persist_question_intelligence(ctx: ApplicationIntelligenceContext):
    """Persist QuestionSet and Classifications."""
    app = Application.objects.get(id=ctx.application_id)

    metadata = json.loads(app.metadata_json or "{}")
    metadata["question_intelligence"] = {
        "question_set": ctx.question_set.to_dict() if ctx.question_set else None,
        "total_questions": ctx.question_set.total_questions if ctx.question_set else 0,
        "classified_count": ctx.question_set.classified_count if ctx.question_set else 0,
        "knockout_count": ctx.question_set.knockout_count if ctx.question_set else 0,
    }
    app.metadata_json = json.dumps(metadata)
    app.save(update_fields=["metadata_json", "updated_at"])

    # Also update ApplicationQuestion records
    if ctx.question_set:
        for q in ctx.question_set.questions:
            ApplicationQuestion.objects.update_or_create(
                application_id=ctx.application_id,
                field_id=q.source_field_id,
                defaults={
                    "question": q.question_text,
                    "canonical_key": q.canonical_question,
                    "group_name": q.group_id or None,
                    "field_kind": q.field_kind,
                    "required": q.required,
                    "options_json": json.dumps([{"value": o.value, "label": o.label} for o in q.options]),
                    "answer_source": q.classification_method,
                    "confidence": q.classification_confidence,
                    "reasoning": q.classification_reasoning,
                    "graph_fact_ids_json": json.dumps([]),  # Filled later
                    "status": q.criticality.value,
                    "warnings_json": json.dumps([]),
                    "position": q.dom_index,
                }
            )


def persist_candidate_intelligence(ctx: ApplicationIntelligenceContext):
    """Persist GeneratedAnswers and Validation."""
    app = Application.objects.get(id=ctx.application_id)

    metadata = json.loads(app.metadata_json or "{}")
    strategy_counts = Counter(a.answer_strategy for a in ctx.generated_answers.values())
    metadata["candidate_intelligence"] = {
        "answers_generated": len(ctx.generated_answers),
        "answers_validated": sum(1 for a in ctx.generated_answers.values() if a.validation_status == "READY"),
        "high_risk_unresolved": sum(1 for a in ctx.generated_answers.values() if a.requires_human_review),
        "strategies_used": dict(strategy_counts),
    }
    app.metadata_json = json.dumps(metadata)
    app.save(update_fields=["metadata_json", "updated_at"])

    # Update ApplicationQuestion with answers
    for qid, answer in ctx.generated_answers.items():
        # Find question by question_id
        try:
            aq = ApplicationQuestion.objects.get(
                application_id=ctx.application_id,
                # Match by canonical_key or field_id
            )
            aq.answer = answer.answer_text
            aq.answer_source = answer.answer_strategy
            aq.confidence = answer.confidence
            aq.graph_fact_ids_json = json.dumps(answer.evidence_ids)
            aq.status = answer.validation_status
            aq.warnings_json = json.dumps([answer.review_reason] if answer.review_reason else [])
            aq.save(update_fields=["answer", "answer_source", "confidence", "graph_fact_ids_json", "status", "warnings_json", "updated_at"])
        except ApplicationQuestion.DoesNotExist:
            pass

    # Update metadata with strategy summary
    app.metadata_json = json.dumps(metadata)
    app.save(update_fields=["metadata_json", "updated_at"])


def persist_resume_artifact(ctx: ApplicationIntelligenceContext, tailored_resume: TailoredResume):
    """Persist resume tailoring artifact."""
    ResumeArtifact.objects.create(
        application_id=ctx.application_id,
        schema_version="1.0",
        master_resume_hash=tailored_resume.master_resume_hash,
        tailored_resume_hash=tailored_resume.tailored_resume_hash,
        tailoring_version=tailored_resume.tailoring_version,
        master_resume_path=tailored_resume.master_resume_path,
        tailored_resume_path=tailored_resume.tailored_resume_path,
        evidence_manifest_json=json.dumps(tailored_resume.evidence_manifest),
        verification_result=tailored_resume.verification_result,
        verification_errors_json=json.dumps(tailored_resume.verification_errors),
        tailored_at=timezone.now(),
    )
```

---

### 3.2 Read Path

```python
def get_application_intelligence_summary(application_id: int) -> dict:
    """Get complete intelligence summary for an application."""
    app = Application.objects.get(id=application_id)
    metadata = json.loads(app.metadata_json or "{}")

    questions = ApplicationQuestion.objects.filter(application_id=application_id).order_by("position")

    return {
        "application_id": application_id,
        "job_intelligence": metadata.get("job_intelligence", {}),
        "question_intelligence": metadata.get("question_intelligence", {}),
        "candidate_intelligence": metadata.get("candidate_intelligence", {}),
        "resume": metadata.get("resume", {}),
        "questions": [
            {
                "field_id": q.field_id,
                "question": q.question,
                "canonical_key": q.canonical_key,
                "category": q.status,  # Using status for category temporarily
                "answer": q.answer,
                "answer_source": q.answer_source,
                "confidence": q.confidence,
                "status": q.status,
                "evidence_ids": json.loads(q.graph_fact_ids_json or "[]"),
            }
            for q in questions
        ],
        "audit_trail": metadata.get("audit_trail", []),
    }
```

---

## 4. Audit Trail

### 4.1 Event Types

```python
AUDIT_EVENTS = {
    "JOB_INTELLIGENCE": [
        "jd_extraction_started",
        "jd_extraction_completed",
        "jd_normalization_completed",
        "job_classification_completed",
        "jd_extraction_failed",
    ],
    "QUESTION_INTELLIGENCE": [
        "form_scan_completed",
        "question_extraction_completed",
        "question_normalization_completed",
        "question_classification_completed",
        "question_classification_failed",
    ],
    "CANDIDATE_INTELLIGENCE": [
        "evidence_retrieval_completed",
        "answer_generation_completed",
        "answer_validation_completed",
        "answer_blocked",
        "answer_requires_review",
        "human_review_requested",
    ],
    "FORM_EXECUTION": [
        "form_scan_completed",
        "form_fill_started",
        "form_fill_completed",
        "form_verification_passed",
        "form_verification_failed",
        "hitl_requested",
        "hitl_answer_received",
    ],
    "RESUME": [
        "resume_tailoring_started",
        "resume_tailoring_completed",
        "resume_verification_passed",
        "resume_verification_failed",
        "resume_uploaded",
        "resume_upload_failed",
    ],
    "SUBMISSION": [
        "submission_approval_checked",
        "submission_approved",
        "submission_blocked",
        "submission_started",
        "submission_confirmed",
        "submission_failed",
        "submission_unknown",
    ],
}
```

### 4.2 Audit Record Format

```python
def add_audit_event(application_id: int, event: str, details: dict):
    app = Application.objects.get(id=application_id)
    metadata = json.loads(app.metadata_json or "{}")

    audit_trail = metadata.get("audit_trail", [])
    audit_trail.append({
        "timestamp": timezone.now().isoformat(),
        "event": event,
        "details": details,
        "schema_version": "1.0",
    })

    # Keep last 100 events
    metadata["audit_trail"] = audit_trail[-100:]
    app.metadata_json = json.dumps(metadata)
    app.save(update_fields=["metadata_json", "updated_at"])
```

### 4.3 Example Audit Events

```json
{
  "timestamp": "2026-11-03T10:15:30.123Z",
  "event": "answer_generation_completed",
  "details": {
    "question_id": "q_a1b2c3d4",
    "subcategory": "TOTAL_EXPERIENCE_YEARS",
    "strategy": "CALCULATED",
    "confidence": 0.9,
    "validation_status": "READY",
    "evidence_ids": ["experience_calculation"],
    "duration_ms": 12
  },
  "schema_version": "1.0"
}

{
  "timestamp": "2026-11-03T10:16:45.678Z",
  "event": "answer_blocked",
  "details": {
    "question_id": "q_e5f6g7h8",
    "subcategory": "SPONSORSHIP_REQUIRED",
    "strategy": "TEMPLATE_GENERATION",
    "reason": "High-risk category requires explicit candidate approval",
    "validation_status": "NEEDS_HUMAN_REVIEW",
    "requires_human_review": true
  },
  "schema_version": "1.0"
}
```

---

## 5. Schema Versioning & Migration

### 5.1 Versioning Rules

1. **Every persisted object** has `schema_version` field
2. **Major version** (1.0 to 2.0): Breaking changes, requires migration
3. **Minor version** (1.0 to 1.1): Additive fields, backward compatible
4. **Read path** must handle all supported versions
5. **Write path** always writes current version

### 5.2 Supported Versions

| Object | Current Version | Supported Versions |
|--------|-----------------|-------------------|
| JobContext | 1.0 | 1.0 |
| JobClassification | 1.0 | 1.0 |
| QuestionSet | 1.0 | 1.0 |
| ExtractedQuestion | 1.0 | 1.0 |
| GeneratedAnswer | 1.0 | 1.0 |
| ValidatedAnswer | 1.0 | 1.0 |
| FormDetectionOutput | 1.0 | 1.0 |
| ValidatedAnswer | 1.0 | 1.0 |

### 5.3 Migration Strategy

```python
def migrate_job_context(data: dict, from_version: str, to_version: str) -> dict:
    """Migrate JobContext between schema versions."""
    if from_version == "1.0" and to_version == "1.1":
        # Add new field with default
        data.setdefault("new_field", "default_value")
        data["schema_version"] = "1.1"
    return data


def migrate_all_applications():
    """Batch migrate all applications to current schema."""
    for app in Application.objects.all():
        metadata = json.loads(app.metadata_json or "{}")

        # Migrate job_intelligence
        if "job_intelligence" in metadata:
            ji = metadata["job_intelligence"]
            if ji.get("schema_version", "1.0") != "1.0":
                ji = migrate_job_context(ji, ji.get("schema_version", "1.0"), "1.0")
                metadata["job_intelligence"] = ji

        # ... other migrations

        app.metadata_json = json.dumps(metadata)
        app.save(update_fields=["metadata_json"])
```

---

## 6. Data Integrity

### 6.1 Constraints

1. **ApplicationQuestion uniqueness**: `(application_id, field_id)` unique
2. **Foreign keys**: ApplicationQuestion to Application (CASCADE)
3. **Non-null**: `application_id`, `field_id`, `question` required
4. **JSON validation**: All `_json` fields must be valid JSON

### 6.2 Idempotency

```python
def upsert_application_question(application_id: int, field_id: str, **data) -> ApplicationQuestion:
    """Idempotent upsert for application questions."""
    obj, created = ApplicationQuestion.objects.update_or_create(
        application_id=application_id,
        field_id=field_id,
        defaults=data,
    )
    return obj
```

### 6.3 Concurrency

- Use `select_for_update()` when updating same application from multiple processes
- `Application.metadata_json` updates are last-write-wins (acceptable for audit trail)
- For critical updates (status changes), use explicit locking

---

## 7. PII & Security

### 7.1 Data Classification

| Data | Classification | Handling |
|------|----------------|----------|
| Candidate name, email, phone | PII | Store, redact in logs |
| Work authorization details | Sensitive PII | Store, encrypt at rest |
| Salary expectations | Sensitive | Store, restrict access |
| Resume content | PII | Store, hash for integrity |
| Passwords, tokens | Secrets | **NEVER** persist |

### 7.2 Redaction in Logs

```python
def redact_for_logging(data: dict) -> dict:
    """Redact sensitive fields for logging."""
    sensitive_keys = {
        "password", "token", "secret", "api_key", "ssn",
        "social_security", "bank_account", "passport",
        "driver_license", "credit_card"
    }

    redacted = {}
    for k, v in data.items():
        if any(s in k.lower() for s in sensitive_keys):
            redacted[k] = "[REDACTED]"
        elif isinstance(v, dict):
            redacted[k] = redact_for_logging(v)
        else:
            redacted[k] = v
    return redacted
```

---

## 8. Retention & Cleanup

### 8.1 Retention Policy

| Data Type | Retention | Cleanup |
|-----------|-----------|---------|
| Application metadata | 7 years | Archive after 1 year |
| ApplicationQuestion | 7 years | Archive with application |
| ResumeArtifact | 7 years | Delete files after 1 year |
| Audit trail | 7 years | Keep in metadata_json |
| Approved answers | Indefinite | Never delete |

### 8.2 Cleanup Commands

```python
# management/commands/cleanup_intelligence.py
def cleanup_old_applications(days: int = 365):
    """Archive old applications."""
    cutoff = timezone.now() - timedelta(days=days)
    old_apps = Application.objects.filter(created_at__lt=cutoff, status__in=["applied", "rejected", "skipped"])

    for app in old_apps:
        # Move to archive table / compress metadata
        archive_application(app)

    # Clean up resume files
    for artifact in ResumeArtifact.objects.filter(application__in=old_apps, uploaded=True):
        if os.path.exists(artifact.tailored_resume_path):
            os.remove(artifact.tailored_resume_path)
        artifact.tailored_resume_path = ""
        artifact.save()
```
