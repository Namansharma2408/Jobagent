"""Candidate Intelligence — Experience Calculation Engine.

Deterministic experience calculations with proper handling of overlapping periods,
experience type distinctions, and skill-specific experience tracking.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Literal, Optional
from collections import defaultdict

from apps.candidate_intelligence.profile.schemas import (
    CandidateProfile,
    EmploymentRecord,
    ExperienceCalculation,
    ExperienceType,
)


# ============================================================
# Date Utilities
# ============================================================

def parse_date(date_value: Any) -> Optional[date]:
    """Parse various date formats to date object."""
    if date_value is None:
        return None
    if isinstance(date_value, date):
        return date_value
    if isinstance(date_value, datetime):
        return date_value.date()
    if isinstance(date_value, str):
        # Try common formats
        for fmt in ("%Y-%m-%d", "%B %Y", "%b %Y", "%Y-%m", "%Y", "%m/%Y", "%m/%d/%Y"):
            try:
                return datetime.strptime(date_value.strip(), fmt).date()
            except ValueError:
                continue
    return None


def months_between(start: date, end: date) -> int:
    """Calculate months between two dates (inclusive of start month)."""
    return (end.year - start.year) * 12 + (end.month - start.month) + 1


def get_date_range(emp: EmploymentRecord) -> tuple[Optional[date], Optional[date]]:
    """Get effective start/end dates for an employment record."""
    start = parse_date(emp.start_date)
    end = parse_date(emp.end_date) if not emp.is_current else date.today()
    return start, end


# ============================================================
# Overlap Detection
# ============================================================

@dataclass
class OverlapPeriod:
    """Represents an overlapping period between employments."""
    employment_a_id: str
    employment_b_id: str
    start: date
    end: date
    months: int
    type_a: ExperienceType
    type_b: ExperienceType

    def __str__(self):
        return f"{self.employment_a_id} ∩ {self.employment_b_id}: {self.start}–{self.end} ({self.months}mo)"


def find_overlaps(employments: list[EmploymentRecord]) -> list[OverlapPeriod]:
    """Detect all overlapping periods between employment records."""
    overlaps = []
    parsed = []

    for emp in employments:
        start, end = get_date_range(emp)
        if start and end:
            parsed.append((emp, start, end))

    for i, (emp_a, start_a, end_a) in enumerate(parsed):
        for emp_b, start_b, end_b in parsed[i+1:]:
            # Check overlap
            overlap_start = max(start_a, start_b)
            overlap_end = min(end_a, end_b)

            if overlap_start <= overlap_end:
                months = months_between(overlap_start, overlap_end)
                if months > 0:
                    overlaps.append(OverlapPeriod(
                        employment_a_id=emp_a.experience_id or f"emp_{i}",
                        employment_b_id=emp_b.experience_id or f"emp_{i+1}",
                        start=overlap_start,
                        end=overlap_end,
                        months=months,
                        type_a=emp_a.experience_type,
                        type_b=emp_b.experience_type,
                    ))

    return overlaps


def resolve_overlaps(overlaps: list[OverlapPeriod]) -> dict[str, int]:
    """
    Resolve overlapping months by priority.
    Priority: FULL_TIME > CONTRACT > PART_TIME > INTERNSHIP > FREELANCE > ACADEMIC > PERSONAL_PROJECT
    Returns dict of employment_id -> months_to_deduct
    """
    priority = {
        ExperienceType.FULL_TIME: 7,
        ExperienceType.CONTRACT: 6,
        ExperienceType.PART_TIME: 5,
        ExperienceType.INTERNSHIP: 4,
        ExperienceType.FREELANCE: 3,
        ExperienceType.ACADEMIC: 2,
        ExperienceType.PERSONAL_PROJECT: 1,
        ExperienceType.UNKNOWN: 0,
    }

    deductions = defaultdict(int)

    for overlap in overlaps:
        priority_a = priority.get(overlap.type_a, 0)
        priority_b = priority.get(overlap.type_b, 0)

        if priority_a >= priority_b:
            # B loses the overlap months
            deductions[overlap.employment_b_id] += overlap.months
        else:
            deductions[overlap.employment_a_id] += overlap.months

    return dict(deductions)


# ============================================================
# Main Calculation
# ============================================================

def calculate_experience(profile: CandidateProfile) -> ExperienceCalculation:
    """
    Calculate comprehensive experience breakdown from profile.

    Handles:
    - Overlapping employment periods
    - Different experience types (full-time, internship, freelance, etc.)
    - Skill-specific experience
    - Career gaps
    - Uncertainty estimation
    """
    calc = ExperienceCalculation()

    # Track months by type
    type_months = defaultdict(int)
    emp_months = {}  # employment_id -> months

    # Calculate raw months per employment
    for emp in profile.employment:
        start, end = get_date_range(emp)
        if not start or not end:
            calc.unknown_periods.append(f"{emp.experience_id or emp.company}: missing dates")
            calc.estimated = True
            continue

        months = months_between(start, end)
        emp_id = emp.experience_id or f"emp_{emp.company}_{emp.role}".replace(" ", "_")
        emp_months[emp_id] = months
        type_months[emp.experience_type] += months

    # Find and resolve overlaps
    overlaps = find_overlaps(profile.employment)
    calc.overlapping_periods = [
        {
            "employment_a": o.employment_a_id,
            "employment_b": o.employment_b_id,
            "start": o.start.isoformat(),
            "end": o.end.isoformat(),
            "months": o.months,
            "type_a": o.type_a.value,
            "type_b": o.type_b.value,
        }
        for o in overlaps
    ]

    deductions = resolve_overlaps(overlaps)

    # Apply deductions
    adjusted_months = {}
    for emp_id, months in emp_months.items():
        adjusted = max(0, months - deductions.get(emp_id, 0))
        adjusted_months[emp_id] = adjusted

    # Sum by type (adjusted)
    for emp in profile.employment:
        emp_id = emp.experience_id or f"emp_{emp.company}_{emp.role}".replace(" ", "_")
        months = adjusted_months.get(emp_id, 0)

        if emp.experience_type == ExperienceType.FULL_TIME:
            calc.full_time_months += months
        elif emp.experience_type == ExperienceType.PART_TIME:
            calc.part_time_months += months
        elif emp.experience_type == ExperienceType.CONTRACT:
            calc.contract_months += months
        elif emp.experience_type == ExperienceType.INTERNSHIP:
            calc.internship_months += months
        elif emp.experience_type == ExperienceType.FREELANCE:
            calc.freelance_months += months
        elif emp.experience_type == ExperienceType.ACADEMIC:
            calc.academic_months += months
        elif emp.experience_type == ExperienceType.PERSONAL_PROJECT:
            calc.personal_project_months += months

    # Totals
    calc.total_calendar_months = sum(emp_months.values())
    calc.total_calendar_years = round(calc.total_calendar_months / 12, 1)

    # Professional equivalent (full-time + contract + 0.5*part-time + internship)
    calc.professional_equivalent_months = (
        calc.full_time_months +
        calc.contract_months +
        (calc.part_time_months // 2) +
        calc.internship_months
    )
    calc.professional_equivalent_years = round(calc.professional_equivalent_months / 12, 1)

    # Skill-specific experience
    calc.skill_experience = calculate_skill_experience(profile, adjusted_months)

    # Career gaps
    calc.career_gaps = detect_career_gaps(profile)

    # Confidence
    calc.confidence = calculate_confidence(profile, calc)

    # Details
    calc.calculation_details = generate_calculation_details(calc, overlaps, deductions)
    calc.calculated_at = datetime.utcnow()

    return calc


def calculate_skill_experience(profile: CandidateProfile, adjusted_emp_months: dict[str, int]) -> dict[str, dict]:
    """Calculate skill-specific experience from employment and projects."""
    skill_exp = defaultdict(lambda: {
        "professional_months": 0,
        "project_months": 0,
        "academic_months": 0,
        "total_months": 0,
        "evidence_ids": [],
        "last_used": None,
        "proficiency": "unknown",
    })

    # From employment
    for emp in profile.employment:
        emp_id = emp.experience_id or f"emp_{emp.company}_{emp.role}".replace(" ", "_")
        months = adjusted_emp_months.get(emp_id, 0)

        if months <= 0:
            continue

        for tech in emp.technologies:
            tech_lower = tech.lower()
            if emp.experience_type in (ExperienceType.FULL_TIME, ExperienceType.CONTRACT, ExperienceType.PART_TIME):
                skill_exp[tech_lower]["professional_months"] += months
            elif emp.experience_type == ExperienceType.INTERNSHIP:
                skill_exp[tech_lower]["professional_months"] += months  # Internship counts as professional
            elif emp.experience_type == ExperienceType.FREELANCE:
                skill_exp[tech_lower]["project_months"] += months
            elif emp.experience_type in (ExperienceType.ACADEMIC, ExperienceType.PERSONAL_PROJECT):
                skill_exp[tech_lower]["academic_months"] += months

            skill_exp[tech_lower]["total_months"] += months
            skill_exp[tech_lower]["evidence_ids"].append(emp_id)

            # Track last used
            if emp.end_date:
                end = parse_date(emp.end_date)
                if end:
                    last_used = skill_exp[tech_lower]["last_used"]
                    if last_used is None:
                        skill_exp[tech_lower]["last_used"] = end
                    elif isinstance(last_used, date) and end > last_used:
                        skill_exp[tech_lower]["last_used"] = end
                    elif isinstance(last_used, str):
                        # If stored as string, keep the new date
                        skill_exp[tech_lower]["last_used"] = end
            elif emp.is_current:
                skill_exp[tech_lower]["last_used"] = date.today()

    # From projects
    for proj in profile.projects:
        if proj.start_date and (proj.end_date or proj.is_ongoing):
            start = parse_date(proj.start_date)
            end = parse_date(proj.end_date) if proj.end_date else date.today()
            if start and end:
                months = months_between(start, end)
                for tech in proj.technologies:
                    tech_lower = tech.lower()
                    skill_exp[tech_lower]["project_months"] += months
                    skill_exp[tech_lower]["total_months"] += months
                    skill_exp[tech_lower]["evidence_ids"].append(proj.project_id)

    # From skill records (explicit years)
    for skill in profile.skills:
        tech_lower = skill.name.lower()
        if skill.professional_years:
            skill_exp[tech_lower]["professional_months"] = max(
                skill_exp[tech_lower]["professional_months"],
                int(skill.professional_years * 12)
            )
        if skill.project_years:
            skill_exp[tech_lower]["project_months"] = max(
                skill_exp[tech_lower]["project_months"],
                int(skill.project_years * 12)
            )
        if skill.academic_years:
            skill_exp[tech_lower]["academic_months"] = max(
                skill_exp[tech_lower]["academic_months"],
                int(skill.academic_years * 12)
            )
        if skill.proficiency != "unknown":
            skill_exp[tech_lower]["proficiency"] = skill.proficiency

    # Convert to years and clean up
    result = {}
    for tech, data in skill_exp.items():
        if data["total_months"] > 0:
            result[tech] = {
                "professional_years": round(data["professional_months"] / 12, 1),
                "project_years": round(data["project_months"] / 12, 1),
                "academic_years": round(data["academic_months"] / 12, 1),
                "total_years": round(data["total_months"] / 12, 1),
                "evidence_ids": list(set(data["evidence_ids"])),
                "last_used": data["last_used"],
                "proficiency": data["proficiency"],
            }

    return result


def detect_career_gaps(profile: CandidateProfile) -> list[dict]:
    """Detect unexplained gaps in employment timeline."""
    gaps = []

    # Get all dated employments sorted by start
    dated_emps = []
    for emp in profile.employment:
        start, end = get_date_range(emp)
        if start:
            dated_emps.append((start, end, emp))

    dated_emps.sort(key=lambda x: x[0])

    for i in range(len(dated_emps) - 1):
        _, end_a, emp_a = dated_emps[i]
        start_b, _, emp_b = dated_emps[i + 1]

        if end_a and start_b and end_a < start_b:
            gap_months = months_between(end_a, start_b) - 1  # Exclusive
            if gap_months >= 2:  # Only report gaps >= 2 months
                gaps.append({
                    "after_employment": emp_a.experience_id or emp_a.company,
                    "before_employment": emp_b.experience_id or emp_b.company,
                    "gap_start": end_a.isoformat(),
                    "gap_end": start_b.isoformat(),
                    "gap_months": gap_months,
                    "gap_years": round(gap_months / 12, 1),
                })

    return gaps


def calculate_confidence(profile: CandidateProfile, calc: ExperienceCalculation) -> float:
    """Calculate confidence score for the experience calculation."""
    confidence = 1.0

    # Reduce for unknown dates
    if calc.unknown_periods:
        confidence -= min(0.3, len(calc.unknown_periods) * 0.1)

    # Reduce for many overlaps
    if calc.overlapping_periods:
        confidence -= min(0.2, len(calc.overlapping_periods) * 0.05)

    # Reduce for gaps
    if calc.career_gaps:
        confidence -= min(0.1, len(calc.career_gaps) * 0.02)

    # Reduce if estimated
    if calc.estimated:
        confidence -= 0.15

    return max(0.0, confidence)


def generate_calculation_details(
    calc: ExperienceCalculation,
    overlaps: list,
    deductions: dict
) -> str:
    """Generate human-readable calculation explanation."""
    lines = [
        "EXPERIENCE CALCULATION DETAILS",
        "=" * 40,
        f"Total Calendar Months: {calc.total_calendar_months} ({calc.total_calendar_years} years)",
        f"Professional Equivalent: {calc.professional_equivalent_months} months ({calc.professional_equivalent_years} years)",
        "",
        "By Type (adjusted for overlaps):",
        f"  Full-time:      {calc.full_time_months:>3} months",
        f"  Contract:       {calc.contract_months:>3} months",
        f"  Part-time:      {calc.part_time_months:>3} months (50% weight)",
        f"  Internship:     {calc.internship_months:>3} months",
        f"  Freelance:      {calc.freelance_months:>3} months",
        f"  Academic:       {calc.academic_months:>3} months",
        f"  Personal Proj:  {calc.personal_project_months:>3} months",
        "",
    ]

    if overlaps:
        lines.append("Overlaps Detected:")
        for o in overlaps:
            lines.append(f"  {o}")
        lines.append("")

    if deductions:
        lines.append("Overlap Deductions Applied:")
        for emp_id, months in deductions.items():
            lines.append(f"  {emp_id}: -{months} months")
        lines.append("")

    if calc.career_gaps:
        lines.append("Career Gaps (≥2 months):")
        for g in calc.career_gaps:
            lines.append(f"  {g['gap_years']} years between {g['after_employment']} and {g['before_employment']}")
        lines.append("")

    if calc.unknown_periods:
        lines.append("Unknown Periods (reduce confidence):")
        for u in calc.unknown_periods:
            lines.append(f"  {u}")
        lines.append("")

    lines.append(f"Confidence: {calc.confidence:.0%}")
    lines.append(f"Estimated: {'Yes' if calc.estimated else 'No'}")

    return "\n".join(lines)


# ============================================================
# Skill-Specific Calculation
# ============================================================

def calculate_skill_experience_years(
    profile: CandidateProfile,
    skill_name: str,
    include_project: bool = True,
    include_academic: bool = False,
) -> dict[str, Any]:
    """
    Calculate experience for a specific skill with clear breakdown.

    Args:
        profile: Candidate profile
        skill_name: Skill to calculate (e.g., "Python", "React")
        include_project: Include project/freelance experience
        include_academic: Include academic/coursework experience

    Returns:
        Dict with breakdown and total
    """
    calc = calculate_experience(profile)
    skill_data = calc.skill_experience.get(skill_name.lower(), {})

    if not skill_data:
        return {
            "skill": skill_name,
            "found": False,
            "professional_years": 0.0,
            "project_years": 0.0,
            "academic_years": 0.0,
            "total_years": 0.0,
            "evidence_ids": [],
            "note": "Skill not found in profile",
        }

    professional = skill_data.get("professional_years", 0.0)
    project = skill_data.get("project_years", 0.0) if include_project else 0.0
    academic = skill_data.get("academic_years", 0.0) if include_academic else 0.0

    total = professional + project + academic

    return {
        "skill": skill_name,
        "found": True,
        "professional_years": professional,
        "project_years": project,
        "academic_years": academic,
        "total_years": round(total, 1),
        "evidence_ids": skill_data.get("evidence_ids", []),
        "last_used": skill_data.get("last_used"),
        "proficiency": skill_data.get("proficiency", "unknown"),
        "note": f"Professional: {professional}y, Project: {project}y, Academic: {academic}y" if (project or academic) else f"Professional: {professional}y",
    }


# ============================================================
# Formatting for Answers
# ============================================================

def format_experience_for_answer(
    profile: CandidateProfile,
    style: Literal["short", "detailed", "bullet"] = "detailed",
    include_breakdown: bool = False,
) -> str:
    """Format experience calculation for use in generated answers."""
    calc = calculate_experience(profile)

    if style == "short":
        if calc.professional_equivalent_years >= 1:
            return f"{calc.professional_equivalent_years:.1f} years of professional experience"
        else:
            return f"{calc.professional_equivalent_months} months of professional experience"

    elif style == "bullet":
        lines = [
            f"• {calc.professional_equivalent_years:.1f} years professional experience",
        ]
        if calc.full_time_months:
            lines.append(f"• {calc.full_time_months//12}y {calc.full_time_months%12}m full-time")
        if calc.internship_months:
            lines.append(f"• {calc.internship_months//12}y {calc.internship_months%12}m internship")
        if calc.contract_months:
            lines.append(f"• {calc.contract_months//12}y {calc.contract_months%12}m contract")
        return "\n".join(lines)

    else:  # detailed
        parts = []
        if calc.professional_equivalent_years >= 1:
            parts.append(f"{calc.professional_equivalent_years:.1f} years of professional experience")
        else:
            parts.append(f"{calc.professional_equivalent_months} months of professional experience")

        if include_breakdown:
            breakdown = []
            if calc.full_time_months:
                breakdown.append(f"{calc.full_time_months//12}y {calc.full_time_months%12}m full-time")
            if calc.contract_months:
                breakdown.append(f"{calc.contract_months//12}y {calc.contract_months%12}m contract")
            if calc.internship_months:
                breakdown.append(f"{calc.internship_months//12}y {calc.internship_months%12}m internship")
            if calc.freelance_months:
                breakdown.append(f"{calc.freelance_months//12}y {calc.freelance_months%12}m freelance")
            if breakdown:
                parts.append(f"({', '.join(breakdown)})")

        return " ".join(parts)
