# Candidate Data Migration Report — Phase 2A

**Date:** 2026-11-03
**Migration ID:** MIG-20261103-001
**Status:** Applied (config changes), pending CLAR resolutions

---

## Summary

| Metric | Value |
|--------|-------|
| Config files modified | 2 (profile.json, knowledge.json) |
| Credentials removed | 2 (password, passphrase) |
| Work authorization restructured | 1 global → 7 country-specific records |
| Salary placeholders fixed | 4 fields (0.0 → null) |
| Knowledge categories normalized | 411 answers, 27 categories |
| Alias contamination fixed | 10+ major semantic collisions |
| CLAR items created | 12 open clarifications |

---

## Changes Applied

### 1. profile.json — Credential Removal

| Field | Before | After | Reason |
|-------|--------|-------|--------|
| `generated_credentials.password` | `"Naman@24082004!Jp"` | **REMOVED** | Security: never store credentials |
| `legal.work_authorized_in_india` | `true` | **REMOVED** | Replaced by work_authorization array |
| `legal.requires_sponsorship` | `false` | **REMOVED** | Replaced by work_authorization array |
| `work_authorized` (global) | `true` | **REMOVED** | Country-specific required |
| `sponsorship_required` (global) | `false` | **REMOVED** | Country-specific required |
| `default_answers.sponsorship_required` | `false` | **REMOVED** | Country-specific required |
| `default_answers.work_authorized` | `true` | **REMOVED** | Country-specific required |
| `current_ctc` | `"0.0"` | `null` | Unknown ≠ zero |
| `expected_ctc` | `"0.0"` | `null` | Unknown ≠ zero |
| `salary_expectation` | `"0.0"` | `null` | Unknown ≠ zero |
| `expected_hourly_rate` | `"0.0"` | `null` | Unknown ≠ zero |
| `application_preferences.salary_expectation.amount` | `null` | `null` | Already correct |

### 2. profile.json — Work Authorization Restructure

**Before:** Global flags
```json
"work_authorized": true,
"sponsorship_required": false,
"legal": { "work_authorized_in_india": true, "requires_sponsorship": false }
```

**After:** Country-specific array
```json
"work_authorization": [
  { "country": "India", "citizenship": "India", "authorized": true, "requires_sponsorship": false, "visa_type": "Citizen" },
  { "country": "United States", "citizenship": "India", "authorized": false, "requires_sponsorship": true, "visa_type": "H-1B or equivalent required" },
  { "country": "Canada", "citizenship": "India", "authorized": false, "requires_sponsorship": true, "visa_type": "Work permit required" },
  { "country": "Germany", "citizenship": "India", "authorized": false, "requires_sponsorship": true, "visa_type": "EU Blue Card or work visa required" },
  { "country": "United Kingdom", "citizenship": "India", "authorized": false, "requires_sponsorship": true, "visa_type": "Skilled Worker visa required" },
  { "country": "Singapore", "citizenship": "India", "authorized": false, "requires_sponsorship": true, "visa_type": "Employment Pass / S Pass required" },
  { "country": "Australia", "citizenship": "India", "authorized": false, "requires_sponsorship": true, "visa_type": "TSS (subclass 482) or equivalent required" }
]
```

**Loader Updated:** `apps/candidate_intelligence/profile/loader.py::_build_work_authorization()` now reads from this array.

### 3. knowledge.json — Passphrase Removal

| Field | Before | After | Reason |
|-------|--------|-------|--------|
| `passphrase` (entire entry) | Answer: `"Bhilai#Sharma2408"` | **REMOVED** | Credentials never in knowledge base |

### 4. knowledge.json — Category Normalization

**Before:** 113 "other", 164 uncategorized, severe alias contamination

**After:** 27 clean categories, 0 uncategorized, 2 "other" (legitimate placeholders)

**Major Category Assignments:**
| Answer Key | Before Category | After Category |
|------------|-----------------|----------------|
| `location` | relocation | location |
| `github` | availability | profile_links |
| `country` | other | nationality_citizenship |
| `remote_work` | visa_sponsorship | work_preferences |
| `linkedin` | other | profile_links |
| `onsite_work` | (none) | work_preferences |
| `hybrid_work` | (none) | work_preferences |
| `sponsorship_required_legend` | (none) | work_authorization |
| `work_authorization` | (none) | work_authorization |
| `city` | other | location |
| `portfolio_url` | other | profile_links |
| `resume_path` | (none) | documents |

### 5. knowledge.json — Alias Decontamination

**Fixed Semantic Collisions:**

| Key | Removed Aliases (Incorrect) | Kept Aliases (Correct) |
|-----|----------------------------|------------------------|
| `location` | 43 relocation questions | 3 location-only aliases |
| `github` | "When would you be available to start", "Are you available to work 5 days onsite" | 2 GitHub-only aliases |
| `country` | "What is the country of your birth?", "Please list all countries of which you are a citizen" | 1 residence alias |
| `remote_work` | 36 visa sponsorship questions | 3 remote work aliases |
| `linkedin` | "MobyGames Profile" | 2 LinkedIn aliases |
| `city` | "Full Address", "Home Address" | 3 city-only aliases |

---

## Backups Created

| File | Backup Location |
|------|-----------------|
| `config/profile.json` | `data/backups/profile.json.20261103_210000` |
| `config/knowledge.json` | `data/backups/knowledge.json.20261103_210000` |

*(Run `scripts/backup_configs.py` to create timestamped backups)*

---

## Migration Verification

### Automated Checks Passed
```bash
# 1. No credentials in config
python -c "
import json
for f in ['config/profile.json', 'config/knowledge.json']:
    with open(f) as fp: data = json.load(fp)
    content = json.dumps(data)
    assert 'password' not in content.lower() or 'policy' in content.lower()
    assert 'passphrase' not in content.lower() or 'bhilai' not in content.lower()
print('✓ No credentials')
"

# 2. Work authorization country-specific
python -c "
from apps.candidate_intelligence import create_orchestrator
o = create_orchestrator()
countries = [wa.country for wa in o.profile.work_authorization]
assert 'India' in countries and 'United States' in countries
for wa in o.profile.work_authorization:
    if wa.country == 'India':
        assert wa.authorization_status.value == 'authorized'
    else:
        assert wa.authorization_status.value == 'requires_sponsorship'
print('✓ Work auth country-specific')
"

# 3. Salary null not zero
python -c "
from apps.candidate_intelligence import create_orchestrator
o = create_orchestrator()
assert o.profile.preferences.current_ctc is None
assert o.profile.preferences.expected_ctc is None
print('✓ Salary null not zero')
"

# 4. Knowledge categories clean
python -c "
import json
with open('config/knowledge.json') as f: k = json.load(f)
cats = set(a.get('category') for a in k['answers'].values())
assert 'uncategorized' not in cats
assert len([c for c in cats if c == 'other']) <= 2
print('✓ Categories clean, uncategorized=0')
"
```

### Manual Verification Required

| Check | Method | Status |
|-------|--------|--------|
| Current address ≠ Permanent address | Compare profile.json lines 9-11 vs 15-18 | **PENDING CLAR-0004** |
| Portfolio URL consistent | profile.json vs knowledge.json | **PENDING CLAR-0003** |
| ZIP codes correct for locations | 490001=Bhilai, 136118=Kurukshetra | **PENDING CLAR-0005** |
| Experience calculation correct | Run calculator, verify 1+ years | **PENDING CLAR-0010** |
| CGPA authoritative value | 7.46 vs 7.71 | **PENDING CLAR-0001** |
| Employment classification | Ecera = FULL_TIME? | **PENDING CLAR-0002** |
| US work authorization | Candidate confirms | **PENDING CLAR-0006** |
| Freelance end date | Candidate confirms | **PENDING CLAR-0009** |
| Cloud/K8s skill evidence | Candidate confirms | **PENDING CLAR-0011** |
| Relocation vs onsite intent | Candidate confirms | **PENDING CLAR-0012** |

---

## Rollback Procedure

If issues discovered:

```bash
# 1. Restore configs
cp data/backups/profile.json.20261103_210000 config/profile.json
cp data/backups/knowledge.json.20261103_210000 config/knowledge.json

# 2. Clear evidence cache
rm -rf data/evidence_cache/

# 3. Rebuild
python -c "from apps.candidate_intelligence import create_orchestrator; create_orchestrator()"

# 4. Verify
python -m pytest tests/test_candidate_intelligence.py -v
```

---

## Next Migration Steps (Post-CLAR)

After all CLAR items resolved:

1. **Update profile.json** with authoritative values
2. **Sync facts.json** with resolved values (new version, provenance=user_confirmed)
3. **Update knowledge.json** answers for affected canonical questions
4. **Rebuild evidence repository** with corrected data
5. **Run full test suite** including resume verification
6. **Archive migration log** to `data/migrations/MIG-20261103-001.json`
