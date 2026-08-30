# JobAgent — Knowledge Graph + Human-in-the-Loop Application Agent

## 1. Purpose

JobAgent is a software/IT job-application assistant designed around one principle:

> The candidate's knowledge is the source of truth; an application is processed as a complete context rather than as a collection of unrelated questions.

The system should automatically resolve the common 90% of application fields while stopping and asking the user whenever an important fact is missing, ambiguous, contradictory, or unsafe to infer.

Automatic submission is **disabled by default** and should only be introduced after the system has demonstrated sufficient maturity.

---

# 2. Current Technology Constraints

The project already has:

- Python
- FastAPI
- HTML frontend
- SQLite
- SQLAlchemy
- Playwright/browser automation
- Ollama
- `nomic-embed-text`
- Mistral API

Use these technologies.

## Do NOT introduce

- Streamlit
- React
- Next.js
- Vue
- a separate frontend framework
- Neo4j
- a separate vector database
- a separate graph database
- Redis unless a concrete requirement appears
- another backend framework

The existing FastAPI + HTML frontend is the application UI and API layer.

---

# 3. Core Architecture

```text
                       ┌──────────────────────┐
                       │      HTML UI         │
                       │  Existing frontend   │
                       └──────────┬───────────┘
                                  │
                                  ▼
                       ┌──────────────────────┐
                       │       FastAPI        │
                       │ API + page routes    │
                       └──────────┬───────────┘
                                  │
                                  ▼
                       ┌──────────────────────┐
                       │ Application Engine   │
                       └──────────┬───────────┘
                                  │
                                  ▼
                       ┌──────────────────────┐
                       │ Application Context  │
                       │ Builder              │
                       └──────────┬───────────┘
                                  │
                 ┌────────────────┼────────────────┐
                 │                │                │
                 ▼                ▼                ▼
          Knowledge Graph      FTS5           Semantic
             Search            Search           Search
                 │                │                │
                 └────────────────┼────────────────┘
                                  ▼
                       ┌──────────────────────┐
                       │ Context Resolver     │
                       └──────────┬───────────┘
                                  │
                         ┌────────┴────────┐
                         ▼                 ▼
                      Mistral           Ollama
                      Primary           Fallback
                         │                 │
                         └────────┬────────┘
                                  ▼
                       ┌──────────────────────┐
                       │ Consistency/Safety  │
                       │ Validator            │
                       └──────────┬───────────┘
                                  │
                         ┌────────┴─────────┐
                         ▼                  ▼
                     Resolved          Needs User
                       field            clarification
                         │                  │
                         └────────┬─────────┘
                                  ▼
                         Complete Application
                                  │
                                  ▼
                           Manual Review
                                  │
                                  ▼
                              Submit
```

---

# 4. Single Database Principle

The runtime source of truth is:

```text
data/jobagent.db
```

The database should eventually contain:

```text
candidate_entities
candidate_facts
candidate_relationships

questions
question_aliases
question_keywords

applications
application_questions
application_answers

user_questions
review_items

llm_runs
audit_log
system_settings
```

Existing JSON files such as:

```text
config/knowledge.json
config/semantic_index.json
```

can remain as import/export backups, but runtime code must not depend on them once the migration is complete.

---

# 5. Knowledge Graph

The graph is relationally implemented in SQLite.

Neo4j is not required at the current scale.

## 5.1 Entities

An entity is a meaningful candidate object.

Examples:

```text
Candidate
IIT Bhilai
B.Tech CSE
C++
Python
React
FastAPI
Django
PostgreSQL
LMS
Brom
Ecera
```

Suggested model:

```text
CandidateEntity
----------------
id
entity_type
name
normalized_name
description
metadata_json
confidence
source
created_at
updated_at
```

Entity types can include:

```text
candidate
person
organization
education
degree
skill
technology
project
job
experience
location
certification
achievement
language
tool
domain
```

---

# 6. Candidate Facts

Facts are atomic statements.

Examples:

```text
Candidate -> studied_at -> IIT Bhilai
Candidate -> has_degree -> B.Tech CSE
Candidate -> graduation_year -> 2027
Candidate -> has_skill -> C++
Candidate -> has_skill -> Python
Candidate -> built -> LMS
```

Suggested model:

```text
CandidateFact
----------------
id
subject_entity_id
predicate
object_entity_id
object_value
value_type
confidence
source
source_reference
valid_from
valid_to
metadata_json
created_at
updated_at
```

`object_entity_id` is used when the object is another graph entity.

`object_value` is used for primitive values:

```text
2027
3
"India"
"30 days"
```

---

# 7. Candidate Relationships

Relationships represent graph edges.

Example:

```text
Candidate
   │
   ├── has_skill ───────> C++
   ├── has_skill ───────> Python
   ├── studied_at ──────> IIT Bhilai
   └── built ───────────> LMS
```

Suggested model:

```text
CandidateRelationship
----------------------
id
source_entity_id
relationship_type
target_entity_id
confidence
source
metadata_json
created_at
updated_at
```

Canonical relationship types should be reused.

Examples:

```text
has_skill
studied_at
worked_at
built
contributed_to
uses
located_in
graduated_from
has_experience_with
```

---

# 8. Knowledge Questions

The existing question bank remains useful.

However, a question is no longer the fundamental source of truth.

Example:

```text
How many years of C++ experience do you have?
```

should resolve through graph facts such as:

```text
Candidate
  ↓
has_experience_with
  ↓
C++
  ↓
experience_years
  ↓
3
```

The same underlying fact can answer:

```text
How many years of C++ experience?
Describe your C++ experience.
When did you start C++?
What C++ projects have you worked on?
```

The system should avoid storing contradictory copies of the same fact.

---

# 9. Embeddings

Embeddings are retrieval infrastructure, not the source of truth.

Current embedding model:

```text
nomic-embed-text:latest
```

Store embeddings in SQLite.

Embedding text should incorporate:

```text
question
canonical
category
technology
aliases
keywords
```

When an answer changes, its embedding normally does not need to change.

When retrieval metadata changes, regenerate the embedding.

---

# 10. Hybrid Retrieval

Retrieval should combine:

```text
exact matching
FTS5 keyword matching
semantic similarity
metadata matching
graph relevance
```

Conceptually:

```text
final_score =
    exact_score
    + keyword_score
    + semantic_score
    + metadata_score
    + graph_score
```

Weights must be configurable.

Do not scatter ranking constants throughout the code.

---

# 11. Complete Application Context

The most important architectural change is that the entire application is processed together.

Do NOT do:

```text
question 1 → resolver → answer
question 2 → resolver → answer
question 3 → resolver → answer
```

Instead:

```text
Complete application
        ↓
ApplicationContext
        ↓
Question normalization
        ↓
Question grouping
        ↓
Entity extraction
        ↓
Graph retrieval
        ↓
Hybrid retrieval
        ↓
Candidate context
        ↓
LLM
        ↓
Validation
        ↓
Complete form
```

---

# 12. Application Context

The context should include:

```text
company
role
location
job description
all questions
field types
required/optional state
options
known dependencies
application metadata
```

Do not send the entire candidate graph to the LLM.

Retrieve only the relevant graph neighborhood.

---

# 13. Question Groups

Related questions should be grouped.

Example:

```text
C++ group
├── years
├── start date
├── experience
├── projects
└── standards

Education group
├── university
├── degree
├── major
└── graduation year

Work authorization group
├── authorization
├── country
└── sponsorship
```

The resolver should answer groups coherently.

---

# 14. LLM Architecture

Primary provider:

```text
Mistral API
```

Fallback:

```text
Ollama
```

Flow:

```text
Request
  ↓
Mistral
  ↓
success → response
  ↓
rate limited / unavailable
  ↓
Ollama
```

Log:

```text
provider
model
latency
status
error
application_id
request_id
```

Never log API keys, passwords, cookies, or tokens.

---

# 15. LLM Rules

The LLM can:

```text
summarize known facts
rephrase answers
adapt answer length
combine related facts
interpret company-specific wording
```

It must NOT silently invent:

```text
experience duration
employment history
salary
degree
citizenship
visa status
work authorization
projects
certifications
companies
```

If a required fact is unavailable:

```text
NEEDS_USER_INPUT
```

---

# 16. Human-in-the-Loop

This is a core feature, not an error state.

When the system gets stuck, it should ask the user.

Example:

```text
I need one detail before continuing.

The application asks:

"Will you now or in the future require visa sponsorship?"

I don't have a verified answer.

Please choose:
[ Yes ] [ No ]
```

After the user answers:

```text
user answer
    ↓
validate
    ↓
store as candidate fact
    ↓
update graph
    ↓
resume application
```

---

# 17. User Question Queue

Persist questions in SQLite.

Suggested model:

```text
UserQuestion
----------------
id
application_id
question
reason
required
options_json
status
answer
created_at
answered_at
```

Statuses:

```text
pending
answered
skipped
invalidated
```

An application must be pausable and resumable.

---

# 18. When the Agent Must Ask

The agent should ask the user when:

- a required candidate fact is missing;
- two facts conflict;
- a company-specific question has no safe answer;
- a legal/work authorization question cannot be established;
- an explicit personal choice is required;
- the system cannot distinguish between multiple valid interpretations;
- the agent is about to make a consequential assumption.

It must not guess.

Good:

```text
The application asks for your salary expectation.

I don't have a verified salary expectation in your knowledge base.

What should I enter?
```

Bad:

```text
I'll use 10 LPA.
```

---

# 19. Resolution Priority

Use this order:

```text
1. Explicit user-provided fact
2. Verified structured candidate fact
3. Existing graph relationship
4. Exact question match
5. Hybrid retrieval
6. Contextual LLM reasoning
7. User clarification
8. Leave unresolved
```

Never use unsupported LLM invention as a fallback.

---

# 20. Contradiction Detection

Before finalizing an application, compare generated answers with graph facts.

Example:

```text
Graph:
C++ experience = 2 years

Generated:
C++ experience = 4 years
```

Reject the generated answer.

Check at least:

```text
experience duration
graduation year
degree
current employment
location
salary
work authorization
visa sponsorship
project names
company names
```

Return a review item rather than silently resolving the contradiction.

---

# 21. Application State Machine

Use explicit states:

```text
discovered
opened
parsed
context_built
partially_resolved
needs_user
ready_for_review
approved
submitted
failed
cancelled
```

Never submit from:

```text
needs_user
partially_resolved
failed
```

---

# 22. Submission Safety

Current default:

```text
AUTO_SUBMIT_ENABLED=false
```

The application should reach:

```text
ready_for_review
```

before submission.

The user must explicitly approve the application.

Only after extensive real-world validation should an optional autosubmit mode be considered.

---

# 23. Maturity Metrics

Track:

```text
applications processed
fields processed
automatic resolution %
user clarification %
unresolved %
contradiction count
LLM fallback count
manual correction count
submission failures
```

Example:

```text
Automatic resolution: 94%
Human clarification: 5%
Unresolved: 1%
Contradictions: 0
```

Maturity should be based on aggregate results over many applications, not one successful run.

---

# 24. FastAPI Backend

The existing FastAPI application is the backend.

Do not create another backend service.

Suggested modules:

```text
core/
├── database/
├── graph/
├── retrieval/
├── applications/
├── llm/
├── human/
└── ...
```

FastAPI routes should remain thin.

A route should call a service, not contain business logic.

Example:

```text
POST /applications/{id}/resolve
        ↓
ApplicationService
        ↓
ContextBuilder
        ↓
Resolver
```

---

# 25. HTML Frontend

The existing HTML frontend is the dashboard.

Do not replace it with Streamlit or a JavaScript framework merely for convenience.

Use:

```text
HTML
CSS
minimal JavaScript
FastAPI templates/routes
```

where appropriate.

The dashboard should feel like a real application, not an admin dump.

---

# 26. Dashboard Information Architecture

The main navigation should contain:

```text
Overview
Knowledge
Knowledge Graph
Applications
Review Queue
User Questions
Retrieval Testing
LLM Runs
Settings
```

The UI should prioritize operational work.

---

# 27. Dashboard — Overview

Display:

```text
Knowledge facts
Entities
Relationships
Questions
Applications
Pending user questions
Unresolved fields
Average confidence
Mistral requests
Ollama fallbacks
```

Use compact cards.

Use charts only where they communicate a trend.

Do not fill the page with decorative charts.

---

# 28. Dashboard — Knowledge

Provide:

```text
search
filter
view
edit
create
history
```

Show:

```text
fact/question
answer/value
category
technology
confidence
source
embedding status
updated time
```

Do not make users edit raw JSON.

---

# 29. Dashboard — Knowledge Graph

Provide a visual local-neighborhood graph.

Example:

```text
                 IIT Bhilai
                      │
                  studied_at
                      │
                   Candidate
                  /    |    \
             skill   built   degree
              /       |        \
            C++      LMS       B.Tech
```

For large graphs, do not render the entire graph.

Use:

```text
entity search
relationship filters
local neighborhood
entity detail
```

Clicking an entity should reveal:

```text
facts
relationships
source
confidence
related questions
```

---

# 30. Dashboard — Applications

Show:

```text
company
role
status
resolution %
required unresolved fields
confidence
errors
last updated
```

Application detail should contain:

```text
application context
all fields
answer
confidence
answer source
graph facts used
warnings
user questions
validation state
```

---

# 31. Dashboard — Review Queue

This should be one of the most important screens.

Only show things requiring attention.

Example:

```text
┌─────────────────────────────────────────┐
│ USER INPUT REQUIRED                     │
│                                         │
│ Will you require visa sponsorship?      │
│                                         │
│ [ YES ]                    [ NO ]       │
└─────────────────────────────────────────┘
```

After answering:

```text
Save
→ update graph
→ update candidate fact
→ resume application
```

---

# 32. Dashboard — User Experience Rules

The frontend must:

- never expose raw JSON as the main interface;
- use clear typography;
- maintain consistent spacing;
- use a consistent color/token system;
- show clear loading states;
- show clear success/error states;
- show warnings prominently;
- make destructive actions require confirmation;
- use tables for dense data;
- use cards for summaries;
- use tabs for related information;
- support search and filtering;
- preserve application state;
- make pending user questions obvious;
- show why an answer was selected;
- show confidence without pretending it is certainty;
- make manual correction easy;
- avoid unnecessary animations;
- avoid giant forms with no grouping;
- use responsive layouts;
- keep primary actions visually obvious;
- provide empty states;
- provide pagination for large datasets.

The dashboard should be optimized for **daily operational use**, not for demonstrating technical features.

---

# 33. Dashboard Visual Language

Use a restrained professional design.

Recommended structure:

```text
Sidebar
    navigation

Top bar
    page title
    application/system status
    user actions

Main content
    summary
    filters
    primary content
    secondary details
```

Use visual emphasis for:

```text
green  → resolved/success
yellow → requires review
red    → error/blocking
neutral → informational
```

Do not overuse colors.

Important information must still be understandable without color.

---

# 34. Multi-Agent Development

The project should be divided into independent workstreams.

## Agent A — Database

Own:

```text
SQLAlchemy models
SQLite schema
migrations
indexes
transactions
repositories
```

Do not modify UI.

---

## Agent B — Knowledge Graph

Own:

```text
entity creation
fact extraction
relationship creation
graph traversal
graph validation
```

Do not modify browser automation.

---

## Agent C — Retrieval

Own:

```text
FTS5
semantic retrieval
hybrid ranking
retrieval evaluation
```

Preserve public interfaces.

---

## Agent D — Application Context

Own:

```text
application parsing
question grouping
context building
dependencies
relevant graph retrieval
```

---

## Agent E — LLM

Own:

```text
Mistral
Ollama
fallback routing
structured output
prompts
retries
LLM logging
```

---

## Agent F — Human-in-the-Loop

Own:

```text
user question queue
pause/resume
clarification
fact updates
conflict resolution
```

---

## Agent G — FastAPI + HTML Dashboard

Own:

```text
FastAPI routes
HTML templates
CSS
minimal JavaScript
dashboard pages
graph visualization
review UI
```

Do not rewrite the core business logic.

---

## Agent H — Testing

Own:

```text
unit tests
integration tests
retrieval benchmarks
graph consistency
application fixtures
LLM mocks
end-to-end tests
```

---

# 35. Parallel Development Rules

Safe:

```text
Agent A → database
Agent B → graph
Agent C → retrieval
Agent D → context
Agent E → LLM
Agent F → human loop
Agent G → dashboard
Agent H → testing
```

Unsafe:

```text
multiple agents editing models.py
multiple agents redesigning application state
multiple agents changing hybrid_search.py
```

Shared core files require ownership.

---

# 36. Agent Handoff Protocol

Every agent must report:

```text
## Completed

- ...

## Files Changed

- ...

## Interface Changes

- ...

## Database Changes

- ...

## Tests

- ...

## Known Issues

- ...

## Decisions Needed

- ...

## Recommended Next Agent

- ...
```

This allows another agent to continue without reconstructing the previous agent's work.

---

# 37. Agent Stop-and-Ask Protocol

If an agent encounters an important unresolved product decision, it should stop and ask the user.

Examples:

```text
The application asks a company-specific question that cannot be safely inferred.
```

or:

```text
Two candidate facts conflict.
```

or:

```text
The application requires a value not present in the candidate graph.
```

The agent should create a persistent `UserQuestion` and pause the application rather than guessing.

---

# 38. Testing

## Unit tests

Test:

```text
normalization
graph creation
graph traversal
question grouping
ranking
embedding serialization
state transitions
```

## Integration tests

Test:

```text
SQLite → graph
SQLite → retrieval
graph → context
context → resolver
resolver → application
```

## Human-loop tests

Test:

```text
missing fact
question created
user answers
fact saved
application resumes
```

## End-to-end tests

Use fixtures for:

```text
software engineering
education
salary
work authorization
project
experience
behavioral
```

---

# 39. Retrieval Evaluation

Maintain benchmark questions.

Examples:

```text
How many years have you worked with C++?
→ cpp_experience

What did you study?
→ education

When do you graduate?
→ graduation_year

Tell me about your LMS.
→ lms_project

What is your current CTC?
→ current_ctc
```

Track:

```text
top-1 accuracy
top-3 accuracy
false positives
unresolved rate
```

---

# 40. Observability

Log:

```text
application_id
question_id
retrieval candidates
selected source
confidence
LLM provider
LLM model
fallback
latency
user intervention
validation result
timestamp
```

Never log:

```text
API keys
passwords
cookies
tokens
```

---

# 41. Configuration

Use environment variables:

```text
MISTRAL_API_KEY
MISTRAL_MODEL
OLLAMA_URL
OLLAMA_MODEL
EMBEDDING_MODEL
DATABASE_URL
AUTO_SUBMIT_ENABLED
```

Defaults should be safe.

Especially:

```text
AUTO_SUBMIT_ENABLED=false
```

---

# 42. Setup

Create virtual environment:

```bash
python -m venv venv
source venv/bin/activate
```

Install:

```bash
pip install -r requirements.txt
```

If browser automation is required:

```bash
playwright install
```

Install Ollama and verify:

```bash
ollama list
```

Install embedding model:

```bash
ollama pull nomic-embed-text
```

Set Mistral:

```bash
export MISTRAL_API_KEY="..."
```

---

# 43. Database Setup

Run:

```bash
python scripts/migrate_knowledge_db.py
```

Expected:

```text
490 knowledge entries
490 embeddings
```

Verify the database before switching runtime retrieval.

---

# 44. Start FastAPI

Use the existing FastAPI entry point.

Typical command:

```bash
uvicorn <existing_module>:app --reload
```

Do not create a second FastAPI application.

The exact module depends on the current repository.

---

# 45. Start HTML Dashboard

The existing FastAPI HTML routes/templates should serve the dashboard.

Do not introduce Streamlit.

The UI should use FastAPI's existing template mechanism and static asset handling.

---

# 46. Application Lifecycle

```text
Discover job
    ↓
Open application
    ↓
Parse complete form
    ↓
Build ApplicationContext
    ↓
Retrieve relevant graph
    ↓
Resolve groups
    ↓
Validate answers
    ↓
Create UserQuestions if required
    ↓
Pause/resume
    ↓
Complete required fields
    ↓
Ready for review
    ↓
User approves
    ↓
Submit
```

---

# 47. Autosubmit Maturity Gate

Do not enable autosubmit initially.

Before considering it, demonstrate:

```text
high automatic resolution rate
near-zero contradiction rate
zero unexplained missing required fields
successful human-review workflow
stable browser automation
reliable application state persistence
reliable recovery from crashes
```

Then introduce a configuration switch.

Even then, sensitive fields can remain confirmation-required.

---

# 48. Implementation Phases

## Phase 1 — Database Graph

Build:

```text
CandidateEntity
CandidateFact
CandidateRelationship
repositories
migrations
indexes
```

Migrate existing knowledge.

---

## Phase 2 — Graph Layer

Build:

```text
graph builder
graph traversal
question → graph mapping
graph validation
```

---

## Phase 3 — Retrieval

Build:

```text
FTS5
semantic retrieval
hybrid ranking
graph-aware retrieval
```

---

## Phase 4 — Application Context

Build:

```text
complete form parser
question grouping
entity extraction
context builder
dependency detection
```

---

## Phase 5 — LLM

Build:

```text
Mistral client
Ollama fallback
structured generation
prompt system
logging
```

---

## Phase 6 — Human Loop

Build:

```text
UserQuestion
pause/resume
clarification
knowledge updates
contradiction resolution
```

---

## Phase 7 — FastAPI + HTML Dashboard

Build:

```text
overview
knowledge
graph
applications
review queue
user questions
retrieval testing
LLM monitoring
settings
```

---

## Phase 8 — Testing

Build:

```text
unit
integration
retrieval benchmark
application fixtures
end-to-end
```

---

## Phase 9 — Controlled Submission

Only after the system is mature.

---

# 49. Definition of Done

A feature is complete when:

```text
implemented
+
tested
+
integrated
+
documented
+
does not break existing behavior
```

A resolver is not complete simply because it returns an answer.

It must also:

```text
identify its source
provide confidence
detect missing facts
avoid unsupported invention
support human clarification
persist state
```

---

# 50. Final Architecture

```text
                     Job Website
                          │
                          ▼
                 Browser/Form Parser
                          │
                          ▼
                  Complete Application
                          │
                          ▼
                 Application Context
                          │
             ┌────────────┼────────────┐
             ▼            ▼            ▼
          Graph          FTS5       Semantic
          Search        Search       Search
             │            │            │
             └────────────┼────────────┘
                          ▼
                  Context Builder
                          │
                          ▼
                    Mistral API
                          │
                    rate limited?
                       /     \
                     yes      no
                     │         │
                     ▼         ▼
                  Ollama     Answer
                     │
                     └───────┐
                             ▼
                    Answer Validator
                             │
                   ┌─────────┴─────────┐
                   ▼                   ▼
               Resolved           Needs User
                   │                   │
                   │                   ▼
                   │             User Question
                   │                   │
                   │                   ▼
                   │             Update Graph
                   │                   │
                   └──────────┬────────┘
                              ▼
                         Ready Review
                              │
                         User Approval
                              │
                              ▼
                           Submit
```

---

# 51. Immediate Work Order

Do not implement the entire system in one change.

Start with:

```text
Agent A:
SQLite graph schema + repository
```

Then in parallel:

```text
Agent B:
graph builder/traversal

Agent C:
FTS5 + semantic + hybrid retrieval

Agent G:
FastAPI + HTML dashboard redesign
```

After the database contract is stable:

```text
Agent D:
ApplicationContext

Agent E:
Mistral/Ollama

Agent F:
Human-in-the-loop
```

Finally:

```text
Agent H:
integration/evaluation
```

The dashboard agent must follow the dashboard rules in this document and use the **existing FastAPI + HTML stack**.

The system's highest priority is:

```text
correctness
explainability
human intervention
resumability
```

not maximum automation.
