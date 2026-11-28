---
kind: generated-index
generated: true
status: indexed
evidence_type: static_analysis
scope: configuration-files
---

# Configuration index

Configuration and data files that are part of the first-party repository. Secrets and local credential stores are excluded.

- [[docs/knowledge_graph/generated/INDEX|Generated index]]
- [[docs/knowledge_graph/SYSTEM_MAP|SYSTEM_MAP]] — which subsystem reads what
- [[docs/knowledge_graph/systems/Pacing-and-Retries|Pacing and retries]] — `config/automation.yaml`

## Environment variables read by first-party code

- `AUTOMATION_CONFIG_PATH` — read by [[apps__pacing__config|apps/pacing/config.py]]
- `DISPLAY` — read by [[scripts__wellfound_live_apply|scripts/wellfound_live_apply.py]], [[scripts__wellfound_live_dryrun|scripts/wellfound_live_dryrun.py]]
- `DJANGO_ALLOWED_HOSTS` — read by [[jobagent_django__settings|jobagent_django/settings.py]]
- `DJANGO_DEBUG` — read by [[jobagent_django__settings|jobagent_django/settings.py]]
- `DJANGO_SECRET_KEY` — read by [[jobagent_django__settings|jobagent_django/settings.py]]
- `EMAIL` — read by [[apps__authagent__auth_universal|apps/authagent/auth_universal.py]]
- `EMAIL_DISCOVERY_CONFIG_PATH` — read by [[apps__email_discovery__config|apps/email_discovery/config.py]]
- `JOBAGENT_ALLOW_SUBMIT` — read by [[apps__applications__management__commands__application_submit|apps/applications/management/commands/application_submit.py]]
- `JOBAGENT_AUTOMATION_CONFIG` — read by [[apps__application_intelligence__resume__latex_tailor|apps/application_intelligence/resume/latex_tailor.py]], [[apps__applications__job_policy|apps/applications/job_policy.py]], [[apps__forms__llm_key_picker|apps/forms/llm_key_picker.py]], [[apps__pacing__daily_cap|apps/pacing/daily_cap.py]]
- `JOBAGENT_INDEED_AUTHORIZED_APPLY` — read by [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]]
- `JOBAGENT_INDEED_AUTHORIZED_BROWSER` — read by [[apps__jobboards__boards__indeed|apps/jobboards/boards/indeed.py]]
- `JOBAGENT_LLM_KEY_PICKER` — read by [[apps__forms__llm_key_picker|apps/forms/llm_key_picker.py]]
- `JOBAGENT_PROFILE_LEGACY_FALLBACK` — read by [[apps__forms__resolver|apps/forms/resolver.py]]
- `JOBAGENT_RESUME_TAILORING` — read by [[apps__application_intelligence__resume__latex_tailor|apps/application_intelligence/resume/latex_tailor.py]]
- `JOBAGENT_WAAS_AUTHORIZED_BROWSER` — read by [[apps__company_intel__management__commands__company_intel_discover|apps/company_intel/management/commands/company_intel_discover.py]], [[apps__company_intel__sources__waas_browser|apps/company_intel/sources/waas_browser.py]]
- `LEADGEN_CONFIG` — read by [[apps__leadgen__config|apps/leadgen/config.py]]
- `LINKEDIN_EMAIL` — read by [[apps__authagent__auth|apps/authagent/auth.py]]
- `LINKEDIN_PASSWORD` — read by [[apps__authagent__auth|apps/authagent/auth.py]]
- `MISTRAL_API_KEY` — read by [[apps__knowledge__resolution__llm_resolver|apps/knowledge/resolution/llm_resolver.py]], [[apps__llm__mistral|apps/llm/mistral.py]], [[scripts__filter_greenhouse_jobs|scripts/filter_greenhouse_jobs.py]]
- `MISTRAL_MODEL` — read by [[apps__llm__mistral|apps/llm/mistral.py]], [[scripts__wellfound_live_dryrun|scripts/wellfound_live_dryrun.py]]
- `MISTRAL_TITLE` — read by [[apps__llm__mistral|apps/llm/mistral.py]]
- `OLLAMA_ENABLED` — read by [[apps__knowledge__resolution__ollama|apps/knowledge/resolution/ollama.py]], [[apps__knowledge__resolution__ollama_v2|apps/knowledge/resolution/ollama_v2.py]], [[tests__test_application_hardening|tests/test_application_hardening.py]], [[tests__test_upload_validation|tests/test_upload_validation.py]]
- `OLLAMA_TIMEOUT` — read by [[apps__knowledge__resolution__ollama|apps/knowledge/resolution/ollama.py]]
- `OLLAMA_URL` — read by [[apps__llm__llm_router|apps/llm/llm_router.py]]
- `OPENCODE_BIN` — read by [[apps__llm__opencode_provider|apps/llm/opencode_provider.py]]
- `OPENCODE_MODEL` — read by [[apps__llm__opencode_provider|apps/llm/opencode_provider.py]]
- `OPENROUTER_API_KEY` — read by [[apps__llm__openrouter|apps/llm/openrouter.py]]
- `OPENROUTER_MODEL` — read by [[apps__llm__openrouter|apps/llm/openrouter.py]], [[scripts__wellfound_live_dryrun|scripts/wellfound_live_dryrun.py]]
- `OPENROUTER_REFERER` — read by [[apps__llm__openrouter|apps/llm/openrouter.py]]
- `OPENROUTER_TITLE` — read by [[apps__llm__openrouter|apps/llm/openrouter.py]]
- `PASSWORD` — read by [[apps__authagent__auth_universal|apps/authagent/auth_universal.py]]
- `PENDING_QUESTIONS_FILE` — read by [[apps__forms__dynamic|apps/forms/dynamic.py]]
- `PEOPLE_CAMPAIGN_CONFIG` — read by [[apps__outreach__people_config|apps/outreach/people_config.py]]
- `PEOPLE_CLASSIFIER_MODE` — read by [[apps__outreach__classification|apps/outreach/classification.py]], [[apps__outreach__people_config|apps/outreach/people_config.py]], [[tests__test_local_model_hybrid|tests/test_local_model_hybrid.py]]
- `PEOPLE_COMPANY_INPUT_FILE` — read by [[apps__outreach__people_config|apps/outreach/people_config.py]]
- `PEOPLE_LOCAL_MODEL` — read by [[apps__outreach__people_config|apps/outreach/people_config.py]]
- `PEOPLE_LOCAL_MODEL_HOST` — read by [[apps__outreach__people_config|apps/outreach/people_config.py]]
- `PEOPLE_ZERO_SHOT_ALLOW_REAL_MODEL` — read by [[apps__outreach__zero_shot_classifier|apps/outreach/zero_shot_classifier.py]]
- `PEOPLE_ZERO_SHOT_DEVICE` — read by [[apps__outreach__zero_shot_classifier|apps/outreach/zero_shot_classifier.py]]
- `PEOPLE_ZERO_SHOT_ENABLED` — read by [[apps__outreach__classification|apps/outreach/classification.py]], [[apps__outreach__people_config|apps/outreach/people_config.py]], [[apps__outreach__zero_shot_classifier|apps/outreach/zero_shot_classifier.py]]
- `PEOPLE_ZERO_SHOT_MODEL` — read by [[apps__outreach__zero_shot_classifier|apps/outreach/zero_shot_classifier.py]]
- `PERFORMANCE_DEBUG` — read by [[apps__applications__timing|apps/applications/timing.py]], [[apps__forms__dynamic|apps/forms/dynamic.py]], [[apps__forms__executor|apps/forms/executor.py]], [[apps__knowledge__resolution__ollama|apps/knowledge/resolution/ollama.py]], [[apps__observability__integration|apps/observability/integration.py]]
- `PYTEST_CURRENT_TEST` — read by [[apps__questions__apps|apps/questions/apps.py]]
- `TELEGRAM_ALLOWED_USER_ID` — read by [[apps__applications__application|apps/applications/application.py]], [[apps__notifications__management__commands__check_telegram|apps/notifications/management/commands/check_telegram.py]], [[apps__notifications__management__commands__send_test_telegram|apps/notifications/management/commands/send_test_telegram.py]], [[apps__notifications__management__commands__telegram_poll|apps/notifications/management/commands/telegram_poll.py]], [[apps__notifications__webhook|apps/notifications/webhook.py]]
- `TELEGRAM_BOT_TOKEN` — read by [[apps__notifications__management__commands__check_telegram|apps/notifications/management/commands/check_telegram.py]], [[apps__notifications__management__commands__configure_telegram_webhook|apps/notifications/management/commands/configure_telegram_webhook.py]], [[apps__notifications__management__commands__telegram_poll|apps/notifications/management/commands/telegram_poll.py]]
- `TELEGRAM_WEBHOOK_SECRET` — read by [[apps__notifications__management__commands__check_telegram|apps/notifications/management/commands/check_telegram.py]], [[apps__notifications__webhook|apps/notifications/webhook.py]]

## Configuration files

- `config/ats_config.json` — json, sha256 `2e9db8d16a0d373a…`
- `config/automation.yaml` — yaml, sha256 `a2c652a8e08eb655…`
- `config/people_campaign.yaml` — yaml, sha256 `666a9b614454aace…`
- `config/profile.example.json` — json, sha256 `e3c2dbcc1b93b7ca…`
- `config/search_config.example.json` — json, sha256 `96c290dfcc538cf9…`

## Excluded by design

Applicant data, secrets and runtime state are **not** indexed: `.env`, `config/profile.json`, `config/facts.json`, `config/knowledge.json`, `config/answer_cache.json`, `config/semantic_index.json`, `config/backups/`, `config/snapshots/`, `data/` (including the browser profile) and `logs/`.

