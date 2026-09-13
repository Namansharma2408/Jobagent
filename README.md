# Ollama Browser Job Agent

This is a Playwright + Ollama browser agent for streaming job discovery and
application.

The architecture is deliberately different from a selector-heavy scraper:

```text
LinkedIn / external page
        |
        v
Playwright
        |
        v
semantic DOM snapshot
        |
        v
Ollama planner
        |
        v
structured BrowserAction JSON
        |
        v
Playwright executor
        |
        v
new page state
        |
        +----> Ollama observes again
```

The agent therefore does:

```text
SEARCH -> OPEN JOB -> ANALYZE -> APPLY -> NEXT JOB
```

instead of collecting all jobs first.

## Important design choices

- Playwright is the only browser controller.
- Ollama only reasons over a semantic DOM snapshot and returns one action.
- No guessed LinkedIn CSS selector is required for the core navigation loop.
- `data-agent-id` values are injected into the current live DOM and used as
  action targets.
- Candidate facts come from `config/profile.json`.
- The model must not invent candidate information.
- CAPTCHA/checkpoint/security challenges stop the run.
- Final submission is disabled by default with `auto_submit=false`.
- External applications are supported as normal browser navigation when
  `allow_external_applications=true`.
- Every job is logged so the agent does not repeatedly process the same job.

## Setup

Create a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

Make your config files:

```bash
cp config/profile.example.json config/profile.json
cp config/search_config.example.json config/search_config.json
```

Edit both files.

Put the resume at:

```text
config/resume.pdf
```

or change `resume_path` in the profile.

## Ollama

Make sure Ollama is running:

```bash
ollama serve
```

Then make sure the configured model exists:

```bash
ollama list
```

The default model in this project is:

```text
gpt-oss:20b
```

You can choose another model:

```bash
python main.py --model your-model:tag
```

Ollama structured outputs are used with a JSON schema, so the model response
is validated before Playwright executes it.

## First run

Start with:

```bash
python main.py --dry-run --limit 3
```

Then test one real application with:

```bash
python main.py --limit 1
```

Keep:

```json
"auto_submit": false
```

until you have inspected the agent's behavior.

When you deliberately want the agent to perform final submissions:

```json
"auto_submit": true
```

## Architecture (post-cleanup)

- **Server/application layer: Django only.** `jobagent_django/` + `apps/*`;
  no FastAPI/uvicorn deployment remains.
- **HITL transport: Telegram only.** `PendingUserQuestion` → Telegram Bot
  API → webhook `/api/webhooks/telegram/` → answer → `READY_TO_RESUME` →
  resume. Twilio/WhatsApp removed.
- **LLM interface: `apps.llm.LLMRouter`** (small-model-first, Ollama
  transport). `OLLAMA_URL` env configures the host.
- **Candidate truth: candidate graph tables** (`candidate_entities` /
  `candidate_facts` / `candidate_relationships`, migrated from
  `profile.json` + `knowledge.json`) + `config/facts.json` fact store.
- **Reusable question bank: SQLite** `questions` / `question_aliases` /
  `question_keywords`; `config/knowledge.json` `answers` remains the
  runtime answer source.
- **Application tracking: SQLite** `applied_jobs_tracking`
  (`apps.applications.sqlite_logger`); per-application state in
  `applications` / `application_questions`, active human input in
  `notifications_pending_user_question`, idempotency in
  `notifications_telegram_update`.
- **Configs:** `.env` = secrets/runtime; `config/*.json|txt` = persistent
  user config; database = application state.
- **Dashboard:** Django views + Jinja2 UI at `/`, REST at `/api/...`,
  admin at `/admin/`.

## Human-in-the-loop (Telegram)

Unknown required field → `PendingUserQuestion` (token `Q-XXXXXX`,
`WAITING_FOR_USER`) → Telegram message via `transaction.on_commit` →
user replies `Q-XXXXXX <answer>` → webhook validates
(`TELEGRAM_ALLOWED_USER_ID` allow-list or DB identity), checks
`update_id` idempotency, validates answer type → `ANSWERED` →
application `READY_TO_RESUME` → worker resumes from checkpoint
(serializable form snapshot + field id, never live Playwright objects).

```bash
python manage.py telegram_poll          # dev/long-polling (not with webhook)
python manage.py check_telegram         # config check
python manage.py send_test_telegram     # send test message
```

## Search behavior

The searcher uses LinkedIn's current `/jobs/search-results/` route and extracts
job IDs from both:

```text
/jobs/view/<id>/
/jobs/search-results/?currentJobId=<id>
```

It converts them to direct job URLs:

```text
https://www.linkedin.com/jobs/view/<id>/
```

Jobs are yielded immediately. The main loop applies to each job before the
search generator continues.

## Debugging

Inspect any page:

```bash
python dom-debug.py "https://www.linkedin.com/jobs/view/123456789/"
```

Files are saved under:

```text
debug_dom/
```

The most useful files are:

```text
snapshot.json
page.html
visible_text.txt
page.png
```

## Daily career page monitoring

The agent can watch every company career page listed in
`config/career_pages.txt`, remember which postings it has already
seen (SQLite database `data/pages.db`), and automatically apply only
to openings that appeared since the last run:

```bash
# Detect AND apply to new openings (caps from search_config.json apply)
python main.py --monitor --headless

# Detect only - never apply (safe first run)
python main.py --monitor --scan-only --headless
```

Each run writes a JSON report under `data/reports/` and records page
health (ok / empty / broken) plus per-page job counts in `data/pages.db`.

Check that every configured page still works:

```bash
python scripts/health_check_career_pages.py --fast      # HTTP reachability
python scripts/health_check_career_pages.py --browser   # real extraction test
python scripts/health_check_career_pages.py             # same as --browser
```

The browser mode uses the same extractors as the application agent,
so "OK" means postings are really discoverable, not just reachable.
The script exits 1 when any page is broken.

### Run it automatically once a day (systemd user timer)

```bash
mkdir -p ~/.config/systemd/user
cp deploy/jobagent-monitor.service deploy/jobagent-monitor.timer \
   ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now jobagent-monitor.timer
loginctl enable-linger $USER   # keep the timer alive when logged out

systemctl --user list-timers jobagent-monitor.timer
journalctl --user -u jobagent-monitor.service -f
```

Default schedule is 09:00 local time; edit `OnCalendar=` in the timer
unit to change it. A cron alternative: `0 9 * * * cd /home/naman/CodeFiles/Jobagent && venv/bin/python main.py --monitor --headless >> logs/monitor.log 2>&1`.

## Application modes

### LinkedIn Easy Apply

The model sees the live DOM, finds the Easy Apply control, opens the form,
fills fields, advances through steps, and identifies the final submit control.

### External Apply

If the job has something like:

```text
Apply on company website
```

the model can follow the external link when external applications are enabled.

This is intentionally not implemented as a separate Google Forms/Greenhouse/
Workday scraper. The model observes the new page and reasons about the page
semantically.

## Safety

Do not use the agent to bypass CAPTCHA, identity verification, or other
security controls.

Do not put your LinkedIn password in `profile.json`.

The persistent browser profile lives in:

```text
data/browser_profile/
```

Keep it out of git.
