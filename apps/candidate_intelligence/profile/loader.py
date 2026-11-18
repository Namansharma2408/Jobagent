"""Candidate Intelligence — Profile Loader.

Loads and consolidates candidate data from existing sources:
- config/profile.json
- config/facts.json
- config/knowledge.json
- Django ApplicantFact models
- PDF/DOCX/TXT resume ingestion
"""

from __future__ import annotations

import json
import os
from datetime import date, datetime
from pathlib import Path
from typing import Any, Optional, Tuple

import pdfplumber
from apps.candidate_intelligence.experience.calculator import months_between

from apps.candidate_intelligence.profile.schemas import (
    CandidateProfile,
    IdentityInfo,
    ContactInfo,
    LocationInfo,
    EducationRecord,
    EmploymentRecord,
    ProjectRecord,
    SkillRecord,
    AchievementRecord,
    WorkAuthorizationRecord,
    PreferencesRecord,
    ApplicationPreferencesRecord,
    ExperienceType,
    EmploymentStatus,
    WorkModePreference,
    WorkAuthorizationStatus,
    EvidenceSource,
    VerificationStatus,
    SkillProficiency,
    ProfileVersion,
)
from apps.application_intelligence.resume.schemas import ResumeSection


# ============================================================
# Loader
# ============================================================

class ProfileLoader:
    """Loads candidate profile from multiple sources with conflict resolution."""

    def __init__(self, base_path: str | None = None):
        # Resolve paths from the repository, never from a developer-specific home directory.
        self.base_path = str(Path(base_path).expanduser().resolve()) if base_path else str(Path(__file__).resolve().parents[3])
        self.profile_json_path = os.path.join(self.base_path, "config/profile.json")
        self.facts_json_path = os.path.join(self.base_path, "config/facts.json")
        self.knowledge_json_path = os.path.join(self.base_path, "config/knowledge.json")

    def load_profile(self) -> CandidateProfile:
        """Load and merge all sources into canonical CandidateProfile."""

        # Load raw sources
        profile_data = self._load_json(self.profile_json_path)
        facts_data = self._load_json(self.facts_json_path)
        knowledge_data = self._load_json(self.knowledge_json_path)

        # Build profile sections
        identity = self._build_identity(profile_data, facts_data)
        contact = self._build_contact(profile_data, facts_data)
        location = self._build_location(profile_data, facts_data)
        education = self._build_education(profile_data, facts_data, knowledge_data)
        employment = self._build_employment(profile_data, facts_data, knowledge_data)
        projects = self._build_projects(profile_data, facts_data, knowledge_data)
        skills = self._build_skills(profile_data, facts_data, knowledge_data)
        achievements = self._build_achievements(profile_data, facts_data, knowledge_data)
        work_auth = self._build_work_authorization(profile_data, facts_data, knowledge_data)
        preferences = self._build_preferences(profile_data, facts_data, knowledge_data)
        app_prefs = self._build_application_preferences(profile_data, facts_data, knowledge_data)

        # Detect conflicts
        conflicts = self._detect_conflicts(profile_data, facts_data, knowledge_data)

        return CandidateProfile(
            identity=identity,
            contact=contact,
            location=location,
            education=education,
            employment=employment,
            projects=projects,
            skills=skills,
            achievements=achievements,
            work_authorization=work_auth,
            preferences=preferences,
            application_preferences=app_prefs,
            known_conflicts=conflicts,
        )

    def _load_json(self, path: str) -> dict:
        if not os.path.exists(path):
            return {}
        with open(path, 'r') as f:
            return json.load(f)

    # ============================================================
    # Section Builders
    # ============================================================

    def _build_identity(self, profile: dict, facts: dict) -> IdentityInfo:
        return IdentityInfo(
            first_name=profile.get("first_name", ""),
            last_name=profile.get("last_name", ""),
            full_name=profile.get("name", profile.get("full_name", "")),
            preferred_name=profile.get("preferred_name", profile.get("first_name", "")),
            date_of_birth=self._parse_date(profile.get("date_of_birth") or profile.get("dob")),
            nationality=profile.get("nationality", ""),
            citizenship=profile.get("citizenship", ""),
        )

    def _build_contact(self, profile: dict, facts: dict) -> ContactInfo:
        return ContactInfo(
            email=profile.get("email", ""),
            phone=profile.get("phone", ""),
            phone_country_code=profile.get("phone_country_code", ""),
            linkedin=profile.get("linkedin", ""),
            github=profile.get("github", ""),
            portfolio=profile.get("portfolio", ""),
            personal_website=profile.get("personal_website", ""),
            resume_path=profile.get("resume_path", ""),
            resume_link=profile.get("resume_link", ""),
        )

    def _build_location(self, profile: dict, facts: dict) -> LocationInfo:
        return LocationInfo(
            current_city=profile.get("current_city", ""),
            current_state=profile.get("current_state", ""),
            current_country=profile.get("current_country", ""),
            current_postal_code=profile.get("zipcode", ""),
            timezone=profile.get("timezone", ""),
            permanent_city=profile.get("permanent_city", ""),
            permanent_state=profile.get("permanent_state", ""),
            permanent_country=profile.get("permanent_country", ""),
            permanent_postal_code=profile.get("pin_code", ""),
            permanent_address_line=profile.get("permanent_address", ""),
            college_city=profile.get("college_city", ""),
            college_state=profile.get("college_state", ""),
            college_country=profile.get("college_country", ""),
            birth_city=profile.get("birth_city", ""),
            birth_state=profile.get("birth_state", ""),
            birth_country=profile.get("birth_country", ""),
            willing_to_relocate=profile.get("willing_to_relocate", True),
            remote_preference=(WorkModePreference.REMOTE if profile.get("remote_work") is True else WorkModePreference.ONSITE if profile.get("remote_work") is False else WorkModePreference.NO_PREFERENCE),
        )

    def _build_education(self, profile: dict, facts: dict, knowledge: dict) -> list[EducationRecord]:
        records = []

        # Main degree
        degree = profile.get("degree") or profile.get("education")
        institution = profile.get("university")
        # Do not manufacture an education record from the candidate's historical defaults.
        if degree and institution:
            start_raw = profile.get("degree_start")
            expected_raw = profile.get("expected_graduation") or profile.get("graduation_date")
            records.append(EducationRecord(
                education_id="edu_primary_001",
                qualification=profile.get("highest_qualification") or "",
                degree=str(degree),
                field_of_study=profile.get("field_of_study") or "",
                institution=str(institution),
                institution_short=profile.get("university_short") or "",
                institution_location=profile.get("university_location") or "",
                start_date=self._parse_date(start_raw) if start_raw else None,
                expected_graduation_date=self._parse_date(expected_raw) if expected_raw else None,
                graduation_year=profile.get("graduation_year"),
                currently_enrolled=bool(profile.get("currently_enrolled", False)),
                cgpa=profile.get("cgpa"),
                cgpa_scale=profile.get("cgpa_scale"),
                completion_status=("completed" if profile.get("degree_completed") is True else "in_progress" if profile.get("currently_enrolled") is True else "unknown"),
                source=EvidenceSource.PROFILE_JSON,
                verification_status=VerificationStatus.UNVERIFIED,
                source_reference="config/profile.json",
                tenth_board=knowledge.get("answers", {}).get("tenth_board", {}).get("answer", ""),
                tenth_percentage=self._parse_percentage(knowledge.get("answers", {}).get("tenth_percentage", {}).get("answer", "")),
                tenth_school=knowledge.get("answers", {}).get("tenth_school", {}).get("answer", ""),
                twelfth_board=knowledge.get("answers", {}).get("twelfth_board", {}).get("answer", ""),
                twelfth_percentage=self._parse_percentage(knowledge.get("answers", {}).get("twelfth_percentage", {}).get("answer", "")),
                twelfth_school=knowledge.get("answers", {}).get("twelfth_school", {}).get("answer", ""),
                gap_years=None,
                gap_reason="",
            ))

        return records

    def _build_employment(self, profile: dict, facts: dict, knowledge: dict) -> list[EmploymentRecord]:
        records = []

        # Current role - Ecera Systems
        if profile.get("current_company") == "Ecera Systems":
            start = self._parse_date(profile.get("current_role_start", "July 2026"))
            end = date.today()
            duration = months_between(start, end) if start else None

            records.append(EmploymentRecord(
                experience_id="emp_ecera_sde",
                company="Ecera Systems",
                role=profile.get("current_role", "Software Developer"),
                experience_type=ExperienceType.FULL_TIME,
                employment_status=EmploymentStatus.CURRENT,
                start_date=start,
                is_current=True,
                location="Remote",
                work_mode=WorkModePreference.REMOTE,
                responsibilities=[
                    "Architecting and delivering a production-ready Learning Management System (LMS)",
                    "Building job-seeking platform serving real-world users",
                    "Engineering scalable application features and REST APIs",
                    "Robust backend workflows focused on high availability, security, and low latency",
                ],
                technologies=["Python", "Django", "FastAPI", "PostgreSQL", "React", "TypeScript", "Docker", "Git", "CI/CD"],
                achievements=[
                    "Production LMS serving real users",
                    "Job automation platform with multi-board discovery",
                ],
                verified_metrics={},
                source=EvidenceSource.CV_PARSE,
                verification_status=VerificationStatus.CV_SUPPORTED,
                source_reference="cv §2",
                duration_months=duration,
            ))

        # Internship - IIT Bhilai
        if profile.get("software_development_intern_experience"):
            intern_company = knowledge.get("answers", {}).get("intern_company", {}).get("answer", "IIT Bhilai")
            intern_dates = knowledge.get("answers", {}).get("intern_dates", {}).get("answer", "June 2025 to October 2025")
            intern_focus = knowledge.get("answers", {}).get("intern_focus", {}).get("answer", "")

            start = self._parse_date("May 2025")
            end = self._parse_date("October 2025")
            duration = months_between(start, end) if start and end else None

            records.append(EmploymentRecord(
                experience_id="intern_iit_bhilai",
                company=intern_company,
                role="Software Development Intern",
                experience_type=ExperienceType.INTERNSHIP,
                employment_status=EmploymentStatus.ENDED,
                start_date=start,
                end_date=end,
                is_current=False,
                location="Bhilai, Chhattisgarh, India",
                work_mode=WorkModePreference.ONSITE,
                responsibilities=[
                    "Built microservices-based campus platform",
                    "Automated attendance, mess operations, payments, assignments",
                    "2000+ internal users",
                    "React.js, Tailwind CSS, FastAPI, PostgreSQL",
                ],
                technologies=["React", "TypeScript", "Tailwind CSS", "FastAPI", "PostgreSQL", "Microservices"],
                achievements=[
                    "Platform serving 2000+ users",
                    "Full-stack microservices architecture",
                ],
                verified_metrics={"users_served": 2000},
                source=EvidenceSource.CV_PARSE,
                verification_status=VerificationStatus.CV_SUPPORTED,
                source_reference="cv §2",
                duration_months=duration,
            ))

        # Freelance
        if profile.get("freelance_experience"):
            freelance_start = knowledge.get("answers", {}).get("freelance_start", {}).get("answer", "August 2025")
            freelance_status = knowledge.get("answers", {}).get("freelance_status", {}).get("answer", "Not doing now")

            start = self._parse_date(freelance_start)
            end = date.today() if "not doing" not in freelance_status.lower() else self._parse_date("August 2026")
            duration = months_between(start, end) if start and end else None

            records.append(EmploymentRecord(
                experience_id="freelance_fullstack",
                company="Self-Employed",
                role="Freelance Full-Stack Developer",
                experience_type=ExperienceType.FREELANCE,
                employment_status=EmploymentStatus.PAUSED if "not doing" in freelance_status.lower() else EmploymentStatus.CURRENT,
                start_date=start,
                end_date=end if "not doing" in freelance_status.lower() else None,
                is_current="not doing" not in freelance_status.lower(),
                location="Remote",
                work_mode=WorkModePreference.REMOTE,
                responsibilities=[
                    "Engineered and deployed high-performance responsive production web applications",
                    "Next.js and Tailwind CSS for modern frontend",
                    "Full-stack delivery for multiple clients",
                ],
                technologies=["Next.js", "React", "TypeScript", "Tailwind CSS", "Django", "PostgreSQL", "Docker"],
                achievements=[
                    "Live deployments: rngsolutions.ca, ganapathygroup.org, floorvana-flooring, swami-vivekanand-lib, Garg Optics",
                    "End-to-end project delivery for multiple clients",
                ],
                verified_metrics={"live_deployments": 5},
                source=EvidenceSource.CV_PARSE,
                verification_status=VerificationStatus.CV_SUPPORTED,
                source_reference="cv §2",
                duration_months=duration,
            ))

        return records

    def _build_projects(self, profile: dict, facts: dict, knowledge: dict) -> list[ProjectRecord]:
        records = []
        answers = knowledge.get("answers", {})

        # Causal AI Project
        if "causal_ai_project" in answers:
            records.append(ProjectRecord(
                project_id="proj_causal_ai",
                name="Causal AI Multi-Agent RAG System",
                description=answers.get("causal_ai_project", {}).get("answer", ""),
                project_type=ExperienceType.PERSONAL_PROJECT,
                domain="ai_ml",
                start_date=None,
                end_date=None,
                is_ongoing=True,
                problem_statement="Evidence-grounded retrieval and multi-step verification for AI agents",
                architecture="Multi-agent RAG with hybrid retrieval (BM25 + vector embeddings), causal graph verification",
                technologies=answers.get("causal_ai_stack", {}).get("answer", "").split(", "),
                my_contribution="Sole architect and developer of the multi-agent RAG system with causal verification",
                team_size=1,
                my_role="Solo developer",
                outcomes=[
                    "Built evidence-grounded retrieval pipeline",
                    "Implemented multi-step verification with causal graphs",
                    "Hybrid retrieval combining BM25 and vector embeddings",
                ],
                verified_metrics={},
                github_url="",
                source=EvidenceSource.KNOWLEDGE_BASE,
                verification_status=VerificationStatus.UNVERIFIED,
                approval_status="approved",
            ))

        # Brom Project
        if "brom_project" in answers:
            records.append(ProjectRecord(
                project_id="proj_brom",
                name="Brom - Personal Management Mobile App",
                description=answers.get("brom_project", {}).get("answer", ""),
                project_type=ExperienceType.PERSONAL_PROJECT,
                domain="mobile_development",
                start_date=None,
                end_date=None,
                is_ongoing=True,
                problem_statement="Mobile application for tasks, expenses, financial statements, notes and personal management",
                architecture="Expo React Native frontend, Django REST Framework backend, PostgreSQL, SQLite",
                technologies=answers.get("brom_stack", {}).get("answer", "").split(", "),
                my_contribution="Full-stack development: mobile app, backend API, database design",
                team_size=1,
                my_role="Solo developer",
                outcomes=[
                    "Cross-platform mobile app (iOS/Android)",
                    "Expense tracking and financial statements",
                    "Offline-first with SQLite sync",
                ],
                verified_metrics={},
                github_url="",
                source=EvidenceSource.KNOWLEDGE_BASE,
                verification_status=VerificationStatus.UNVERIFIED,
                approval_status="approved",
            ))

        # Internship Project (College Management System)
        records.append(ProjectRecord(
            project_id="proj_iit_campus",
            name="IIT Bhilai Campus Management Platform",
            description="Microservices-based campus platform: attendance, mess operations, payments, assignments; 2000+ internal users",
            project_type=ExperienceType.ACADEMIC,
            domain="full_stack",
            start_date=self._parse_date("May 2025"),
            end_date=self._parse_date("October 2025"),
            is_ongoing=False,
            problem_statement="Automate campus operations for 2000+ students and faculty",
            architecture="Microservices with React.js/Tailwind frontend, FastAPI/PostgreSQL backend",
            technologies=["React", "TypeScript", "Tailwind CSS", "FastAPI", "PostgreSQL", "Microservices"],
            my_contribution="Full-stack development of attendance, mess, payments, and assignments modules",
            team_size=4,
            my_role="Full-stack developer",
            outcomes=[
                "2000+ daily active users",
                "Automated manual campus processes",
                "Reduced administrative overhead",
            ],
            verified_metrics={"users_served": 2000, "modules": 4},
            source=EvidenceSource.CV_PARSE,
            verification_status=VerificationStatus.CV_SUPPORTED,
            approval_status="approved",
            employment_id="intern_iit_bhilai",
        ))

        return records

    def _build_skills(self, profile: dict, facts: dict, knowledge: dict) -> list[SkillRecord]:
        records = []

        skill_years = profile.get("skill_experience_years", {})
        programming_langs = profile.get("programming_languages", [])

        # Build skill records from profile
        for skill_name, years_str in skill_years.items():
            try:
                years = float(years_str) if years_str else 0.0
            except (ValueError, TypeError):
                years = 0.0

            # Determine category
            category = "other"
            skill_lower = skill_name.lower()
            if skill_lower in ["python", "typescript", "javascript", "c++", "sql"]:
                category = "programming_language"
            elif skill_lower in ["react", "next.js", "django", "fastapi", "node.js", "express", "graphql"]:
                category = "framework"
            elif skill_lower in ["postgresql", "mongodb", "redis", "neo4j", "sqlite"]:
                category = "database"
            elif skill_lower in ["docker", "kubernetes", "linux", "aws", "gcp", "azure"]:
                category = "infrastructure"
            elif skill_lower in ["rag", "langchain", "ollama", "multi-agent systems", "applied machine learning"]:
                category = "ai_ml"

            records.append(SkillRecord(
                skill_id=f"skill_{skill_lower.replace(' ', '_').replace('.', '_').replace('+', 'plus')}",
                name=skill_name,
                category=category,
                years_experience=years,
                proficiency=self._years_to_proficiency(years),
                professional_years=years if category in ["programming_language", "framework", "database"] else None,
                project_years=years if category in ["ai_ml", "framework"] else None,
                source=EvidenceSource.PROFILE_JSON,
                verification_status=VerificationStatus.UNVERIFIED,
            ))

        # Ensure programming languages are included
        for lang in programming_langs:
            if not any(s.name.lower() == lang.lower() for s in records):
                records.append(SkillRecord(
                    skill_id=f"skill_{lang.lower()}",
                    name=lang,
                    category="programming_language",
                    years_experience=skill_years.get(lang, 0.0),
                    proficiency=SkillProficiency.PROFICIENT,
                    professional_years=skill_years.get(lang, 0.0),
                    source=EvidenceSource.PROFILE_JSON,
                    verification_status=VerificationStatus.UNVERIFIED,
                ))

        return records

    def _build_achievements(self, profile: dict, facts: dict, knowledge: dict) -> list[AchievementRecord]:
        records = []
        answers = knowledge.get("answers", {})

        # Cryptography achievement
        if "cryptography_achievement" in answers:
            records.append(AchievementRecord(
                achievement_id="ach_crypto_bronze",
                title="Trustathon Cryptography Hackathon Bronze Medal",
                description=answers.get("cryptography_achievement", {}).get("answer", ""),
                category="award",
                issuer="IIT Bhilai",
                source=EvidenceSource.KNOWLEDGE_BASE,
                verification_status=VerificationStatus.UNVERIFIED,
            ))

        # Inter IIT Representation
        if "inter_iit_representation" in answers:
            records.append(AchievementRecord(
                achievement_id="ach_inter_iit_math",
                title="Inter IIT Tech Meet - Mathematics Representation",
                description=answers.get("inter_iit_representation", {}).get("answer", ""),
                category="competition",
                issuer="IIT Bhilai",
                source=EvidenceSource.KNOWLEDGE_BASE,
                verification_status=VerificationStatus.UNVERIFIED,
            ))

        # Leadership roles
        if "leadership_roles" in answers:
            records.append(AchievementRecord(
                achievement_id="ach_leadership",
                title="Student Leadership Roles",
                description=answers.get("leadership_roles", {}).get("answer", ""),
                category="leadership",
                issuer="IIT Bhilai",
                source=EvidenceSource.KNOWLEDGE_BASE,
                verification_status=VerificationStatus.UNVERIFIED,
            ))

        # Algorithmic problems
        problems_solved = profile.get("algorithmic_problems_solved", 600)
        records.append(AchievementRecord(
            achievement_id="ach_dsa_600",
            title="600+ Algorithmic Problems Solved",
            description=f"Solved {problems_solved}+ algorithmic problems on LeetCode/Codeforces",
            category="technical_achievement",
            issuer="LeetCode/Codeforces",
            source=EvidenceSource.PROFILE_JSON,
            verification_status=VerificationStatus.UNVERIFIED,
        ))

        return records

    def _build_work_authorization(self, profile: dict, facts: dict, knowledge: dict) -> list[WorkAuthorizationRecord]:
        records = []

        # Read from new work_authorization array in profile.json
        work_auth_list = profile.get("work_authorization", [])

        if work_auth_list:
            for wa in work_auth_list:
                country = wa.get("country", "")
                citizenship = wa.get("citizenship", "India")
                authorized = wa.get("authorized", False)
                requires_sponsorship = wa.get("requires_sponsorship", True)
                visa_type = wa.get("visa_type", "")
                notes = wa.get("notes", "")

                if authorized:
                    auth_status = WorkAuthorizationStatus.AUTHORIZED
                    verification = VerificationStatus.VERIFIED
                elif requires_sponsorship:
                    auth_status = WorkAuthorizationStatus.REQUIRES_SPONSORSHIP
                    verification = VerificationStatus.UNVERIFIED
                else:
                    auth_status = WorkAuthorizationStatus.UNKNOWN
                    verification = VerificationStatus.UNKNOWN

                records.append(WorkAuthorizationRecord(
                    country=country,
                    citizenship=citizenship,
                    authorization_status=auth_status,
                    current_visa_type=visa_type,
                    sponsorship_required=requires_sponsorship,
                    sponsorship_details=notes,
                    permanent_residency=(country == "India"),
                    source=EvidenceSource.PROFILE_JSON,
                    verification_status=verification,
                    last_verified=datetime.utcnow() if authorized else None,
                ))
        else:
            # Fallback: India only (legacy)
            records.append(WorkAuthorizationRecord(
                country="India",
                citizenship="India",
                authorization_status=WorkAuthorizationStatus.AUTHORIZED,
                sponsorship_required=False,
                permanent_residency=True,
                source=EvidenceSource.PROFILE_JSON,
                verification_status=VerificationStatus.VERIFIED,
                last_verified=datetime.utcnow(),
            ))

            for country in ["United States", "Canada", "Germany", "United Kingdom", "Singapore", "Australia"]:
                records.append(WorkAuthorizationRecord(
                    country=country,
                    citizenship="India",
                    authorization_status=WorkAuthorizationStatus.UNKNOWN,
                    sponsorship_required=True,
                    source=EvidenceSource.PROFILE_JSON,
                    verification_status=VerificationStatus.UNKNOWN,
                ))

        return records

    def _build_preferences(self, profile: dict, facts: dict, knowledge: dict) -> PreferencesRecord:
        wp = profile.get("work_preferences", {})

        return PreferencesRecord(
            remote_preference=(WorkModePreference.REMOTE if profile.get("remote_work") is True else WorkModePreference.ONSITE if profile.get("remote_work") is False else WorkModePreference.NO_PREFERENCE),
            hybrid_preference=WorkModePreference.HYBRID if profile.get("hybrid_work") else WorkModePreference.NO_PREFERENCE,
            onsite_preference=WorkModePreference.ONSITE if profile.get("onsite_work") else WorkModePreference.NO_PREFERENCE,
            willing_to_relocate=profile.get("willing_to_relocate", True),
            willing_to_travel=profile.get("willing_to_travel", True),
            preferred_locations=[],
            timezone_flexible=profile.get("timezone_flexible", True),
            preferred_timezone=profile.get("preferred_timezone", "Asia/Kolkata"),
            preferred_job_types=[],
            employment_types=[k for k, v in profile.get("employment_preferences", {}).items() if v],
            desired_job_titles=[profile.get("preferred_job_titles", "Software Developer")],
            preferred_industries=["IT", "Software"],
            company_size_preference=profile.get("company_size_preference", "any"),
            preferred_team_department=profile.get("preferred_team_department", "Software Engineering"),
            current_ctc=self._parse_float(profile.get("current_ctc")),
            expected_ctc=self._parse_float(profile.get("expected_ctc")),
            expected_hourly_rate=self._parse_float(profile.get("expected_hourly_rate")),
            currency="INR",
            salary_negotiable=profile.get("salary_negotiable", True),
            notice_period_days=profile.get("notice_period_days", 0),
            serving_notice_period=profile.get("serving_notice_period", "No").lower() == "yes",
            available_immediately=profile.get("availability", {}).get("available_immediately", True),
            actively_looking=profile.get("job_search", {}).get("actively_looking", True),
            open_to_opportunities=profile.get("job_search", {}).get("open_to_new_opportunities", True),
            job_search_reason=profile.get("job_search", {}).get("reason", ""),
        )

    def _build_application_preferences(self, profile: dict, facts: dict, knowledge: dict) -> ApplicationPreferencesRecord:
        ap = profile.get("application_preferences", {})

        return ApplicationPreferencesRecord(
            work_authorization_country=ap.get("work_authorization_country", "India"),
            requires_sponsorship=ap.get("requires_sponsorship", False),
            willing_to_relocate=ap.get("willing_to_relocate", True),
            salary_expectation=ap.get("salary_expectation", {}),
            confirm_information_accuracy=ap.get("confirm_information_accuracy", True),
            marketing_communications=ap.get("marketing_communications", False),
            job_source=ap.get("job_source", "LinkedIn"),
            employee_referral=ap.get("employee_referral", False),
            interest_level=ap.get("interest_level", 4),
            interview_duration_minutes=ap.get("interview_duration_minutes", 45),
            decline_demographic_questions=ap.get("decline_demographic_questions", False),
        )

    # ============================================================
    # Conflict Detection
    # ============================================================

    def _detect_conflicts(self, profile: dict, facts: dict, knowledge: dict) -> list[dict]:
        conflicts = []

        # Currently employed conflict
        profile_employed = profile.get("currently_employed", True)
        knowledge_employed = knowledge.get("answers", {}).get("currently_employed", {}).get("answer", "No")
        if str(profile_employed).lower() != str(knowledge_employed).lower():
            conflicts.append({
                "field": "currently_employed",
                "profile_value": profile_employed,
                "knowledge_value": knowledge_employed,
                "severity": "high",
                "resolution": "Profile says True (Ecera Systems since Jul 2026), Knowledge base says No (stale). Use Profile.",
            })

        # Experience years vs Python years
        total_exp = profile.get("experience_years", 1)
        python_years = profile.get("skill_experience_years", {}).get("Python", "0")
        try:
            if float(python_years) > total_exp:
                conflicts.append({
                    "field": "python_experience_vs_total",
                    "profile_value": f"Total: {total_exp}y, Python: {python_years}y",
                    "knowledge_value": "",
                    "severity": "high",
                    "resolution": "Python experience includes academic/project years. Total professional experience is 1 year. Distinguish in answers.",
                })
        except ValueError:
            pass

        # Current role start missing in knowledge
        if not knowledge.get("answers", {}).get("current_role_start", {}).get("answer") or \
           knowledge.get("answers", {}).get("current_role_start", {}).get("answer") == "None":
            conflicts.append({
                "field": "current_role_start",
                "profile_value": profile.get("current_role_start", "July 2026"),
                "knowledge_value": "None (unanswered)",
                "severity": "medium",
                "resolution": "Knowledge base missing this fact. Add to knowledge base.",
            })

        return conflicts

    # ============================================================
    # Helpers
    # ============================================================

    def _parse_date(self, value: Any) -> Optional[date]:
        if not value:
            return None
        if isinstance(value, date):
            return value
        if isinstance(value, str):
            for fmt in ("%Y-%m-%d", "%B %Y", "%b %Y", "%Y-%m", "%Y", "%m/%Y"):
                try:
                    return datetime.strptime(value.strip(), fmt).date()
                except ValueError:
                    continue
        return None

    def _parse_percentage(self, value: str) -> Optional[float]:
        if not value:
            return None
        try:
            return float(value.replace("%", "").strip())
        except ValueError:
            return None

    def _parse_float(self, value: Any) -> Optional[float]:
        if value is None or value == "":
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None

    def _years_to_proficiency(self, years: float) -> SkillProficiency:
        if years >= 5:
            return SkillProficiency.EXPERT
        elif years >= 2:
            return SkillProficiency.PROFICIENT
        elif years >= 1:
            return SkillProficiency.FAMILIAR
        elif years > 0:
            return SkillProficiency.BEGINNER
        return SkillProficiency.UNKNOWN


# ============================================================
    # Profile Ingestion from External Files
    # ============================================================

    def ingest_resume_file(self, file_path: str) -> Tuple[CandidateProfile, list[dict]]:
        """Ingest a resume from PDF, DOCX, or TXT file.

        Returns the extracted candidate profile and any detected conflicts.
        Merges extracted data with existing profile from config sources.
        """
        conflicts = []
        file_ext = os.path.splitext(file_path)[1].lower()

        # Load base profile from config
        base_profile = self.load_profile()

        # Parse the resume file
        if file_ext == '.pdf':
            parsed_profile, file_conflicts = self._parse_resume_file(file_path)
        elif file_ext == '.docx':
            parsed_profile, file_conflicts = self._parse_resume_file(file_path)
        elif file_ext == '.txt':
            parsed_profile, file_conflicts = self._parse_resume_file(file_path)
        else:
            raise ValueError(f"Unsupported resume file format: {file_ext}")

        conflicts.extend(file_conflicts)

        # Merge parsed data into base profile
        merged_profile = self._merge_profiles(base_profile, parsed_profile)

        # Build version and add to profile
        version_id = f"v{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        new_version = ProfileVersion(
            version_id=version_id,
            profile=merged_profile,
            generator="resume_ingestion",
            description=f"Resume ingestion from {file_path}",
        )

        # Add as new version
        merged_profile.add_version(new_version)

        return merged_profile, conflicts

    def _parse_resume_file(self, file_path: str) -> Tuple[CandidateProfile, list[dict]]:
        """Parse resume file and return CandidateProfile with extracted data."""
        conflicts = []
        file_ext = os.path.splitext(file_path)[1].lower()

        try:
            if file_ext == '.pdf':
                full_text = self._extract_pdf_text(file_path)
            elif file_ext == '.docx':
                import docx
                doc = docx.Document(file_path)
                full_text = "\n".join([para.text for para in doc.paragraphs])
            elif file_ext == '.txt':
                with open(file_path, 'r', encoding='utf-8') as f:
                    full_text = f.read()
            else:
                raise ValueError(f"Unsupported file format: {file_ext}")

            if not full_text.strip():
                conflicts.append({
                    "field": "text_extraction",
                    "severity": "high",
                    "resolution": f"Could not extract text from {file_ext} file.",
                })
                # Return minimal profile
                return CandidateProfile(
                    profile_id="ingested",
                    schema_version="1.0",
                    identity=IdentityInfo(full_name=""),
                    contact=ContactInfo(email=None),
                    location=LocationInfo(),
                ), conflicts

            # Parse the extracted text into structured profile
            parsed_profile = self._parse_text_into_profile(full_text)

        except Exception as e:
            conflicts.append({
                "field": f"{file_ext[1:]}_ingestion_error",
                "severity": "high",
                "resolution": f"Error extracting {file_ext}: {str(e)}. Using config profile as base.",
            })
            return self.load_profile(), conflicts

        return parsed_profile, conflicts

    def _extract_pdf_text(self, file_path: str) -> str:
        """Extract text from PDF file."""
        full_text = ""
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    full_text += page_text + "\n"
        return full_text

    def _merge_profiles(self, base: CandidateProfile, parsed: CandidateProfile) -> CandidateProfile:
        """Merge parsed profile data into base profile, keeping base as priority."""

        # Create a copy of the base profile to modify
        merged = base.model_copy(deep=True)

        # Update identity if parsed has better data
        if parsed.identity.full_name and not merged.identity.full_name:
            merged.identity.full_name = parsed.identity.full_name
        if parsed.identity.first_name and not merged.identity.first_name:
            merged.identity.first_name = parsed.identity.first_name
        if parsed.identity.last_name and not merged.identity.last_name:
            merged.identity.last_name = parsed.identity.last_name

        # Update contact info (only fill missing fields)
        if parsed.contact.email and not merged.contact.email:
            merged.contact.email = parsed.contact.email
        if parsed.contact.phone and not merged.contact.phone:
            merged.contact.phone = parsed.contact.phone
        if parsed.contact.linkedin and not merged.contact.linkedin:
            merged.contact.linkedin = parsed.contact.linkedin
        if parsed.contact.github and not merged.contact.github:
            merged.contact.github = parsed.contact.github
        if parsed.contact.portfolio and not merged.contact.portfolio:
            merged.contact.portfolio = parsed.contact.portfolio

        # Merge education (add new entries if not duplicates)
        for edu in parsed.education:
            if not any(e.institution.lower() == edu.institution.lower() and e.degree.lower() == edu.degree.lower() for e in merged.education):
                merged.education.append(edu)

        # Merge employment (add new entries if not duplicates)
        for emp in parsed.employment:
            if not any(e.company.lower() == emp.company.lower() and e.role.lower() == emp.role.lower() for e in merged.employment):
                merged.employment.append(emp)

        # Merge projects (add new entries if not duplicates)
        for proj in parsed.projects:
            if not any(p.name.lower() == proj.name.lower() for p in merged.projects):
                merged.projects.append(proj)

        # Merge skills (add new skills if not duplicates)
        for skill in parsed.skills:
            if isinstance(skill, str):
                if not any(s.name.lower() == skill.lower() for s in merged.skills):
                    merged.skills.append(SkillRecord(
                        skill_id=f"skill_{skill.lower().replace(' ', '_')}",
                        name=skill,
                        category="other",
                        source=EvidenceSource.PROFILE_JSON,
                        verification_status=VerificationStatus.UNVERIFIED,
                    ))
            elif hasattr(skill, 'name'):
                if not any(s.name.lower() == skill.name.lower() for s in merged.skills):
                    merged.skills.append(skill)

        # Merge achievements (add new entries if not duplicates)
        for ach in parsed.achievements:
            if isinstance(ach, str):
                if not any(a.title.lower() == ach.lower() for a in merged.achievements):
                    merged.achievements.append(AchievementRecord(
                        achievement_id=f"ach_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
                        title=ach,
                        description="",
                        category="other",
                        source=EvidenceSource.PROFILE_JSON,
                        verification_status=VerificationStatus.UNVERIFIED,
                    ))
            elif hasattr(ach, 'title'):
                if not any(a.title.lower() == ach.title.lower() for a in merged.achievements):
                    merged.achievements.append(ach)

        # Update work authorization (add new countries)
        for wa in parsed.work_authorization:
            if not any(w.country.lower() == wa.country.lower() for w in merged.work_authorization):
                merged.work_authorization.append(wa)

        return merged

    def _parse_text_into_profile(self, text: str) -> CandidateProfile:
        """Parse raw resume text into structured CandidateProfile using the existing parser."""
        from apps.application_intelligence.resume.parser import ResumeParser

        parser = ResumeParser()
        master_resume = parser.parse(text)

        # Extract contact info from master resume sections
        sections = master_resume.sections

        contact_data = {}
        if ResumeSection.HEADER.value in sections:
            header_text = sections[ResumeSection.HEADER.value]
            lines = [l.strip() for l in header_text.split('\n') if l.strip()]
            for line in lines:
                if '@' in line and ('.' in line or ' ' in line):
                    contact_data['email'] = line
                elif 'linkedin.com' in line.lower():
                    contact_data['linkedin'] = line
                elif 'github.com' in line.lower():
                    contact_data['github'] = line

        contact = ContactInfo(
            email=contact_data.get('email') or None,
            phone='',
            linkedin=contact_data.get('linkedin') or '',
            github=contact_data.get('github') or '',
            portfolio='',
            personal_website='',
            resume_path='',
            resume_link='',
        )

        # Build location from available data
        location = LocationInfo()

        # Extract education
        education = []
        for edu in master_resume.education:
            edu_record = EducationRecord(
                education_id=edu.get('education_id', f"edu_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"),
                qualification=edu.get('qualification', ''),
                degree=edu.get('degree', ''),
                field_of_study=edu.get('field_of_study', ''),
                institution=edu.get('institution', ''),
                institution_short='',
                institution_location='',
                start_date=edu.get('start_date'),
                expected_graduation_date=edu.get('expected_graduation_date'),
                graduation_year=edu.get('graduation_year'),
                currently_enrolled=edu.get('currently_enrolled', False),
                cgpa=edu.get('cgpa'),
                cgpa_scale=edu.get('cgpa_scale'),
                completion_status=edu.get('completion_status', ''),
                source=EvidenceSource.PROFILE_JSON,
                verification_status=VerificationStatus.UNVERIFIED,
                source_reference='ingested_resume',
            )
            education.append(edu_record)

        # Extract employment
        employment = []
        for emp in master_resume.employment:
            emp_record = EmploymentRecord(
                experience_id=emp.get('company', '').replace(' ', '_') + '_' + emp.get('role', '').replace(' ', '_'),
                company=emp.get('company', ''),
                role=emp.get('role', ''),
                experience_type=ExperienceType.FULL_TIME,
                employment_status=EmploymentStatus.CURRENT if emp.get('is_current') else EmploymentStatus.ENDED,
                start_date=emp.get('start_date'),
                end_date=emp.get('end_date'),
                is_current=emp.get('is_current', False),
                location=emp.get('location', ''),
                work_mode=WorkModePreference.REMOTE,
                responsibilities=emp.get('bullets', []),
                technologies=emp.get('technologies', []),
                achievements=[],
                verified_metrics={},
                source=EvidenceSource.PROFILE_JSON,
                verification_status=VerificationStatus.UNVERIFIED,
                source_reference='ingested_resume',
                duration_months=emp.get('duration_months'),
            )
            employment.append(emp_record)

        # Extract projects
        projects = []
        for proj in master_resume.projects:
            proj_record = ProjectRecord(
                project_id=proj.get('project_id', f"proj_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"),
                name=proj.get('name', ''),
                description=proj.get('description', ''),
                project_type=ExperienceType.PERSONAL_PROJECT,
                domain=proj.get('domain', ''),
                start_date=proj.get('start_date'),
                end_date=proj.get('end_date'),
                is_ongoing=proj.get('is_ongoing', False),
                problem_statement=proj.get('problem_statement', ''),
                architecture=proj.get('architecture', ''),
                technologies=proj.get('technologies', []),
                my_contribution=proj.get('my_contribution', ''),
                team_size=proj.get('team_size'),
                my_role=proj.get('my_role', ''),
                outcomes=proj.get('outcomes', []),
                verified_metrics=proj.get('verified_metrics', {}),
                github_url=proj.get('github_url', ''),
                live_url=proj.get('live_url', ''),
                source=EvidenceSource.PROFILE_JSON,
                verification_status=VerificationStatus.UNVERIFIED,
                approval_status='approved',
                employment_id='',
            )
            projects.append(proj_record)

        # Extract skills
        skills = master_resume.skills if hasattr(master_resume, 'skills') else []

        # Extract achievements
        achievements = master_resume.achievements if hasattr(master_resume, 'achievements') else []

        # Build preferences
        preferences = PreferencesRecord(
            remote_preference=WorkModePreference.REMOTE,
            hybrid_preference=WorkModePreference.NO_PREFERENCE,
            onsite_preference=WorkModePreference.ONSITE,
            willing_to_relocate=True,
            willing_to_travel=True,
            preferred_locations=[],
            timezone_flexible=True,
            preferred_timezone='Asia/Kolkata',
            preferred_job_types=[],
            employment_types=[],
            desired_job_titles=[master_resume.sections.get(ResumeSection.SUMMARY.value, '')[:50] if master_resume.sections.get(ResumeSection.SUMMARY.value) else ''],
            preferred_industries=['IT', 'Software'],
            company_size_preference='any',
            preferred_team_department='Software Engineering',
            current_ctc=None,
            expected_ctc=None,
            expected_hourly_rate=None,
            currency='INR',
            salary_negotiable=True,
            notice_period_days=0,
            serving_notice_period=False,
            available_immediately=True,
            actively_looking=True,
            open_to_opportunities=True,
            job_search_reason='',
        )

        # Build application preferences
        application_preferences = ApplicationPreferencesRecord()

        # Build the full profile
        profile = CandidateProfile(
            profile_id="ingested",
            schema_version="1.0",
            identity=IdentityInfo(full_name=""),
            contact=contact,
            location=location,
            education=education,
            employment=employment,
            projects=projects,
            skills=skills,
            achievements=achievements,
            work_authorization=[],
            preferences=preferences,
            application_preferences=application_preferences,
            known_conflicts=[],
        )

        return profile

# ============================================================
# Load Profile (Enhanced)
# ============================================================

    def load_profile(self, base_path: str = "/home/naman/CodeFiles/Jobagent") -> CandidateProfile:
        """Load and merge all sources into canonical CandidateProfile with versioning."""

        # Load raw sources
        profile_data = self._load_json(self.profile_json_path)
        facts_data = self._load_json(self.facts_json_path)
        knowledge_data = self._load_json(self.knowledge_json_path)

        # Build profile sections (existing logic)
        identity = self._build_identity(profile_data, facts_data)
        contact = self._build_contact(profile_data, facts_data)
        location = self._build_location(profile_data, facts_data)
        education = self._build_education(profile_data, facts_data, knowledge_data)
        employment = self._build_employment(profile_data, facts_data, knowledge_data)
        projects = self._build_projects(profile_data, facts_data, knowledge_data)
        skills = self._build_skills(profile_data, facts_data, knowledge_data)
        achievements = self._build_achievements(profile_data, facts_data, knowledge_data)
        work_auth = self._build_work_authorization(profile_data, facts_data, knowledge_data)
        preferences = self._build_preferences(profile_data, facts_data, knowledge_data)
        app_prefs = self._build_application_preferences(profile_data, facts_data, knowledge_data)

        # Detect conflicts
        conflicts = self._detect_conflicts(profile_data, facts_data, knowledge_data)

        # Build profile
        profile = CandidateProfile(
            identity=identity,
            contact=contact,
            location=location,
            education=education,
            employment=employment,
            projects=projects,
            skills=skills,
            achievements=achievements,
            work_authorization=work_auth,
            preferences=preferences,
            application_preferences=app_prefs,
            known_conflicts=conflicts,
        )

        # Add version snapshot
        version_id = f"v{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        new_version = ProfileVersion(
            version_id=version_id,
            profile=profile,
            generator="profile_loader",
            description="Initial profile load from config sources",
        )
        profile.add_version(new_version)

        return profile

    def _load_json(self, path: str) -> dict:
        if not os.path.exists(path):
            return {}
        with open(path, 'r') as f:
            return json.load(f)


# ============================================================
# Convenience Function
# ============================================================

def load_candidate_profile(base_path: str | None = None) -> CandidateProfile:
    """Load the canonical candidate profile."""
    loader = ProfileLoader(base_path)
    return loader.load_profile()
