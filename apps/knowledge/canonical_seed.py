"""Canonical candidate truth seed per contract §§1-2.

Every fact carries: key, value, value_type, context, source,
source_reference, confidence, valid_from, valid_to, status.
"""
from __future__ import annotations

from apps.knowledge.facts.store import FactSource, FactType

# Each entry: (key, value, value_type, context, source, confidence,
#              valid_from, valid_to, status, source_reference)
CANONICAL_FACTS: list[tuple] = [
    # Identity
    ("identity.full_name", "Naman Sharma", FactType.STRING,
     "identity", FactSource.CV, 0.95, None, None, "cv_supported", "cv §2"),
    # Education
    ("education.degree", "Bachelor of Technology in Computer Science and Engineering",
     FactType.STRING, "education_btech", FactSource.CV, 0.95,
     "August 2023", None, "cv_supported", "cv §2"),
    ("education.institution", "Indian Institute of Technology (IIT), Bhilai",
     FactType.STRING, "education_btech", FactSource.CV, 0.95,
     "August 2023", None, "cv_supported", "cv §2"),
    ("education.period_start", "August 2023", FactType.STRING,
     "education_btech", FactSource.CV, 0.95,
     "August 2023", None, "cv_supported", "cv §2"),
    ("education.period_end", "Present", FactType.STRING,
     "education_btech", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    # Current professional role
    ("employment.current_role", "Software Developer", FactType.STRING,
     "employment_ecera", FactSource.CV, 0.95,
     "July 2026", None, "active", "cv §2"),
    ("employment.current_company", "Ecera Systems", FactType.STRING,
     "employment_ecera", FactSource.CV, 0.95,
     "July 2026", None, "active", "cv §2"),
    ("employment.current_location", "Remote", FactType.STRING,
     "employment_ecera", FactSource.CV, 0.95,
     "July 2026", None, "active", "cv §2"),
    ("employment.current_summary",
     "Architecting and delivering a production-ready Learning Management System "
     "and Job Seeking platform serving real-world users. Engineering scalable "
     "application features, REST APIs, and robust backend workflows focused on "
     "availability, security, and low latency.",
     FactType.STRING, "employment_ecera", FactSource.CV, 0.95,
     "July 2026", None, "active", "cv §2"),
    ("employment.currently_employed", True, FactType.BOOLEAN,
     "employment_ecera", FactSource.CV, 0.95,
     "July 2026", None, "active", "cv §2"),
    # Internship
    ("internship.role", "Software Development Intern", FactType.STRING,
     "internship_iit_bhilai", FactSource.CV, 0.95,
     "May 2025", "October 2025", "historical", "cv §2"),
    ("internship.organization", "Indian Institute of Technology Bhilai",
     FactType.STRING, "internship_iit_bhilai", FactSource.CV, 0.95,
     "May 2025", "October 2025", "historical", "cv §2"),
    ("internship.summary",
     "Microservices-based campus platform: attendance, mess operations, "
     "payments, assignments; 2000+ internal users; React.js, Tailwind CSS, "
     "FastAPI, PostgreSQL.",
     FactType.STRING, "internship_iit_bhilai", FactSource.CV, 0.95,
     "May 2025", "October 2025", "historical", "cv §2"),
    # Freelance
    ("freelance.role", "Freelance Full-Stack Developer", FactType.STRING,
     "freelance", FactSource.CV, 0.95,
     "August 2025", None, "active", "cv §2"),
    # Locations (§3) — never collapse.
    ("current_living_city", "Bhilai", FactType.STRING,
     "current_residence_for_study", FactSource.USER, 1.0,
     None, None, "active", "contract §3"),
    ("current_living_state", "Chhattisgarh", FactType.STRING,
     "current_residence_for_study", FactSource.USER, 1.0,
     None, None, "active", "contract §3"),
    ("current_living_country", "India", FactType.COUNTRY,
     "current_residence_for_study", FactSource.USER, 1.0,
     None, None, "active", "contract §3"),
    ("college_city", "Bhilai", FactType.STRING,
     "college_location", FactSource.USER, 1.0,
     None, None, "active", "contract §3"),
    ("college_state", "Chhattisgarh", FactType.STRING,
     "college_location", FactSource.USER, 1.0,
     None, None, "active", "contract §3"),
    ("college_country", "India", FactType.COUNTRY,
     "college_location", FactSource.USER, 1.0,
     None, None, "active", "contract §3"),
    ("permanent_home_city", "Kurukshetra", FactType.STRING,
     "family_home_and_birthplace", FactSource.USER, 1.0,
     None, None, "active", "contract §3"),
    ("permanent_home_state", "Haryana", FactType.STRING,
     "family_home_and_birthplace", FactSource.USER, 1.0,
     None, None, "active", "contract §3"),
    ("permanent_home_country", "India", FactType.COUNTRY,
     "family_home_and_birthplace", FactSource.USER, 1.0,
     None, None, "active", "contract §3"),
    ("birth_city", "Kurukshetra", FactType.STRING,
     "family_home_and_birthplace", FactSource.USER, 1.0,
     None, None, "active", "contract §3"),
    ("birth_state", "Haryana", FactType.STRING,
     "family_home_and_birthplace", FactSource.USER, 1.0,
     None, None, "active", "contract §3"),
    ("birth_country", "India", FactType.COUNTRY,
     "family_home_and_birthplace", FactSource.USER, 1.0,
     None, None, "active", "contract §3"),
    # Skills (supported per §8 — AWS/K8s/Go/Rust/etc deliberately absent)
    ("skill.python", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.c++", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.javascript", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.typescript", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.sql", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.next.js", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.react.js", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.fastapi", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.django", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.postgresql", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.mongodb", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.redis", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.neo4j", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.docker", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.linux", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.rag", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.multi-agent systems", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.langchain", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.ollama", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.bm25", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("skill.cuda", True, FactType.BOOLEAN, "cv_skills", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    # Explicit no-experience (§8)
    ("skill.aws", False, FactType.BOOLEAN, "cv_skills_absence", FactSource.CV, 0.95,
     None, None, "cv_supported", "contract §8: not in CV"),
    ("skill.terraform", False, FactType.BOOLEAN, "cv_skills_absence", FactSource.CV, 0.95,
     None, None, "cv_supported", "contract §8"),
    ("skill.go", False, FactType.BOOLEAN, "cv_skills_absence", FactSource.CV, 0.95,
     None, None, "cv_supported", "contract §8"),
    ("skill.rust", False, FactType.BOOLEAN, "cv_skills_absence", FactSource.CV, 0.95,
     None, None, "cv_supported", "contract §8"),
    ("skill.scala", False, FactType.BOOLEAN, "cv_skills_absence", FactSource.CV, 0.95,
     None, None, "cv_supported", "contract §8"),
    ("skill.spark", False, FactType.BOOLEAN, "cv_skills_absence", FactSource.CV, 0.95,
     None, None, "cv_supported", "contract §8"),
    ("skill.swift", False, FactType.BOOLEAN, "cv_skills_absence", FactSource.CV, 0.95,
     None, None, "cv_supported", "contract §8"),
    ("skill.spring boot", False, FactType.BOOLEAN, "cv_skills_absence", FactSource.CV, 0.95,
     None, None, "cv_supported", "contract §8"),
    ("skill.kubernetes", False, FactType.BOOLEAN, "cv_skills_absence", FactSource.CV, 0.95,
     None, None, "cv_supported", "contract §8"),
    # Projects (§9)
    ("project.causal_ai.summary",
     "Causal AI — Multi-Agent RAG System (Neo4j, MongoDB, Python, LangChain, "
     "BM25, Ollama): multi-agent conversational AI for complex context-aware "
     "queries over enterprise call transcripts and customer feedback; hybrid "
     "retrieval (vector embeddings + BM25) on Neo4j + MongoDB with evidence "
     "grounding and multi-step automated verification.",
     FactType.STRING, "project_causal_ai", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("project.brom.summary",
     "Brom (Expo React Native, Django, DRF, PostgreSQL, Zustand, SQLite): task "
     "management, organized note-taking and productivity tools with secure "
     "payment gateway integrations, automated expense settlement algorithms, "
     "real-time financial tracking and accurate group splits.",
     FactType.STRING, "project_brom", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
    ("project.brom.has_payments", True, FactType.BOOLEAN,
     "project_brom", FactSource.CV, 0.95, None, None, "cv_supported", "cv §2"),
    # Achievements (§10 — numbers must have a source)
    ("achievement.algorithmic_problems", "600+", FactType.STRING,
     "achievements", FactSource.CV, 0.95, None, None, "cv_supported", "cv §2"),
    ("achievement.leetcode_streak", "31-day LeetCode streak", FactType.STRING,
     "achievements", FactSource.CV, 0.95, None, None, "cv_supported", "cv §2"),
    ("achievement.internal_users", "2000+ internal users", FactType.STRING,
     "achievements", FactSource.CV, 0.95, None, None, "cv_supported", "cv §2"),
    # Leadership
    ("leadership.cultural_council", "Cultural Council Admin — IIT Bhilai",
     FactType.STRING, "leadership", FactSource.CV, 0.95,
     None, None, "cv_supported", "cv §2"),
]


def seed_canonical_facts(store) -> dict[str, int]:
    """Seed canonical facts into a FactStore. Returns stats."""
    stats = {"total": 0, "seeded": 0, "kept": 0}
    for (key, value, vtype, ctx, src, conf,
         vfrom, vto, status, ref) in CANONICAL_FACTS:
        stats["total"] += 1
        existing = store.get(key)
        if existing is not None and existing.status == status and str(existing.value) == str(value):
            stats["kept"] += 1
            continue
        store.set(key, value, vtype, source=src, confidence=conf,
                  context=ctx, valid_from=vfrom, valid_to=vto,
                  status=status, source_reference=ref)
        stats["seeded"] += 1
    return stats
