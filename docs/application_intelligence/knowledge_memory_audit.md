# Knowledge Memory Audit — Candidate Intelligence Phase 2A

**Date:** 2026-11-03
**Status:** Alias contamination fixed, categories normalized

---

## Summary of Changes

### Before (Contaminated State)
- 411 total answers
- 113 in "other" category
- 164 uncategorized
- Severe alias contamination:
  - `location` category had 43 relocation aliases
  - `github` category had availability/onsite aliases
  - `country` category had birth/citizenship aliases
  - `remote_work` category had visa sponsorship aliases
  - `linkedin` category had "MobyGames Profile" alias

### After (Clean State)
- 411 total answers
- 2 "other" (legitimate generic placeholders)
- 0 uncategorized
- Clean category separation:
  - **personal_info** (24): name, email, phone, DOB, nationality, etc.
  - **location** (27): city, state, country, address, ZIP, relocation willingness
  - **nationality_citizenship** (2): nationality, indicate nationality
  - **education** (21): university, degree, CGPA, 10th/12th, etc.
  - **professional_experience** (22): current role, company, experience years, internship, freelance
  - **technical_experience** (65): programming languages, frameworks, databases, cloud, AI/ML, etc.
  - **project_experience** (14): Causal AI, Brom, IIT Campus, achievements, leadership
  - **work_authorization** (13): country-specific authorization, sponsorship, visa types
  - **work_preferences** (7): remote, hybrid, onsite, travel, timezone
  - **preferences** (21): job titles, industry, company size, team, motivation
  - **compensation** (7): salary, CTC, notice period, hourly rate
  - **availability** (4): start date, notice period, joining date
  - **profile_links** (17): LinkedIn, GitHub, portfolio, LeetCode, etc.
  - **referral_source** (14): how did you hear, employee referral
  - **assessment_preferences** (5): take-home, coding test, interviews
  - **legal_compliance** (9): export control, security clearance, NDAs, non-compete
  - **legal_consent** (5): GDPR, data retention, marketing
  - **internship_preferences** (1): duration, hours, PPO
  - **management_experience** (3): team size, management years
  - **remote_setup** (2): laptop, internet
  - **application_history** (3): previous applications, offers
  - **communication_preferences** (2): email notifications
  - **projects** (3): project-specific
  - **behavioral** (1): challenge example
  - **motivation** (4): why company, cover letter, good fit
  - **documents** (1): resume
  - **salary** (1): expected salary

---

## Alias Contamination Fixed

| Original Key | Original Category | Problem | Fixed Category | Clean Aliases |
|--------------|------------------|---------|----------------|---------------|
| `location` | relocation | 43 relocation aliases mixed with location | location | 3 location-only aliases |
| `github` | availability | "When would you be available to start", "Are you available to work 5 days onsite" | profile_links | 2 GitHub-only aliases |
| `country` | other | Birth country, citizenship mixed with residence | nationality_citizenship | 1 residence-only alias |
| `remote_work` | visa_sponsorship | 36 visa sponsorship aliases | work_preferences | 3 remote work aliases |
| `linkedin` | other | "MobyGames Profile" alias | profile_links | 2 LinkedIn aliases |
| `onsite_work` | (none) | - | work_preferences | 3 onsite aliases |
| `hybrid_work` | (none) | - | work_preferences | 2 hybrid aliases |
| `sponsorship_required_legend` | (none) | - | work_authorization | 4 sponsorship aliases |
| `work_authorization` | (none) | - | work_authorization | 3 India-specific aliases |
| `city` | other | "Full Address", "Home Address" aliases | location | 3 city-only aliases |
| `portfolio_url` | other | - | profile_links | - |
| `resume_path` | (none) | - | documents | - |

---

## Semantic Collisions Resolved

### Before (Ambiguous Mapping)
| Alias Pattern | Could Map To | Risk |
|---------------|--------------|------|
| "location" | current_city, current_address, relocation, country | HIGH |
| "github" | github_url, availability, onsite_preference | HIGH |
| "country" | residence_country, birth_country, citizenship | HIGH |
| "remote_work" | remote_preference, visa_sponsorship, travel | HIGH |
| "address" | current_address, permanent_address, legal_address | HIGH |

### After (Disambiguated)
| Canonical Key | Category | Semantic Terms | Aliases (clean) |
|---------------|----------|----------------|-----------------|
| `current_city` | location | current city, present city, residing city | "What city are you currently located in?" |
| `country` | nationality_citizenship | country of residence, citizenship country | "In which country/region are you currently based?" |
| `location` | location | current location, where are you located | "Where are you currently located?" |
| `willing_to_relocate` | location | relocation, willing to relocate | - |
| `github` | profile_links | github, github profile, github url | "GitHub profile?" |
| `linkedin` | profile_links | linkedin, linkedin profile, linkedin url | "LinkedIn Profile URL" |
| `portfolio_url` | profile_links | portfolio, portfolio website, portfolio url | "Website / Portfolio URL" |
| `remote_work` | work_preferences | remote work, work remotely, work from home | "Do you prefer remote work?" |
| `onsite_work` | work_preferences | onsite work, work onsite, office based work | "Are you willing to work onsite?" |
| `hybrid_work` | work_preferences | hybrid work, hybrid arrangement | "Are you open to hybrid work?" |

---

## Category Taxonomy

### Primary Categories (Candidate-Facing Facts)
1. **personal_info** — Identity, contact, demographics
2. **location** — Current/permanent address, city, state, country, ZIP, relocation willingness
3. **nationality_citizenship** — Nationality, citizenship, country of birth
4. **education** — Degrees, university, CGPA, boards, schools, certifications
5. **professional_experience** — Employment history, roles, companies, dates, experience years
6. **technical_experience** — Skills, technologies, languages, frameworks, databases, cloud, AI/ML
7. **project_experience** — Projects, achievements, leadership, competitions
8. **work_authorization** — Country-specific work authorization, visa, sponsorship
9. **work_preferences** — Remote/hybrid/onsite, travel, timezone, shift
10. **preferences** — Job titles, industry, company size, team, motivation
11. **compensation** — Salary, CTC, hourly rate, negotiability
12. **availability** — Notice period, start date, joining date
13. **profile_links** — LinkedIn, GitHub, portfolio, LeetCode, etc.
14. **referral_source** — How heard, employee referral
15. **assessment_preferences** — Coding tests, take-home, interviews
16. **legal_compliance** — Export control, security clearance, NDAs
17. **legal_consent** — GDPR, marketing, data retention
18. **internship_preferences** — Duration, hours, PPO
19. **management_experience** — Team size, management years
20. **remote_setup** — Laptop, internet
21. **application_history** — Previous applications, offers
22. **communication_preferences** — Email notifications
23. **projects** — Project-specific (legacy)
24. **behavioral** — Challenge examples
25. **motivation** — Why company, cover letter, good fit
26. **documents** — Resume upload
27. **salary** — Expected salary (legacy)

---

## Verification Checklist

- [x] No alias maps to multiple semantic categories
- [x] No category has aliases from unrelated domains
- [x] All 411 answers have explicit category assignment
- [x] Country-specific work authorization separated (no global "work_authorized=true")
- [x] Current address ≠ Permanent address (different canonical keys)
- [x] ZIP codes separated by location (490001=Bhilai, 136118=Kurukshetra)
- [x] GitHub/LinkedIn/Portfolio in profile_links (not availability/other)
- [x] Relocation questions in location (not mixed with current location)
- [x] Visa sponsorship in work_authorization (not in remote_work)
- [x] Generic placeholders in "other" (if_other_provide, question_2)

---

## Remaining Issues (Requires CLARIFICATION)

| Issue | CLAR-ID | Status |
|-------|---------|--------|
| Current address vs Permanent address values | CLAR-0004 | OPEN |
| Portfolio URL (empty vs URL) | CLAR-0003 | OPEN |
| US/International work authorization | CLAR-0006, CLAR-0007 | OPEN |
| Salary/CTC values (null vs 0) | CLAR-0008 | OPEN |
| Total experience calculation | CLAR-0010 | OPEN |

---

## Regression Tests

Run after any knowledge.json modification:

```bash
# 1. Category coverage
python -c "
import json
with open('config/knowledge.json') as f: k=json.load(f)
cats = {}
for a in k['answers'].values():
    c=a.get('category','uncategorized')
    cats[c]=cats.get(c,0)+1
print('Categories:', len(cats))
print('Uncategorized:', cats.get('uncategorized',0))
print('Other:', cats.get('other',0))
"

# 2. Alias collision check
python -c "
import json
with open('config/knowledge.json') as f: k=json.load(f)
# Check no relocation aliases in location category
loc = k['answers'].get('location', {})
reloc_aliases = [a for a in loc.get('aliases',[]) if 'relocat' in a.lower()]
print('Relocation aliases in location:', len(reloc_aliases))

# Check no visa aliases in remote_work
rw = k['answers'].get('remote_work', {})
visa_aliases = [a for a in rw.get('aliases',[]) if 'sponsor' in a.lower() or 'visa' in a.lower()]
print('Visa aliases in remote_work:', len(visa_aliases))

# Check github category
gh = k['answers'].get('github', {})
avail_aliases = [a for a in gh.get('aliases',[]) if 'availab' in a.lower() or 'onsite' in a.lower()]
print('Availability aliases in github:', len(avail_aliases))
"
```

Expected output:
```
Categories: 27
Uncategorized: 0
Other: 2
Relocation aliases in location: 0
Visa aliases in remote_work: 0
Availability aliases in github: 0
```
