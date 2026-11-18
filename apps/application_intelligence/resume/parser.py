"""Application Intelligence — Resume Parser.

Parses master resume (PDF/text) into structured MasterResume object.
Preserves original as immutable source.
"""

from __future__ import annotations

import re
from datetime import datetime

from apps.application_intelligence.resume.schemas import MasterResume, ResumeSection


class ResumeParser:
    """Parses resume into structured MasterResume."""

    def __init__(self):
        self.section_patterns = {
            ResumeSection.HEADER: [r"^(?:name|contact|email|phone|linkedin|github)", r"^[A-Z][a-z]+ [A-Z][a-z]+$"],
            ResumeSection.SUMMARY: [r"summary", r"profile", r"objective", r"about me"],
            ResumeSection.EXPERIENCE: [r"experience", r"employment", r"work history", r"professional experience", r"career"],
            ResumeSection.PROJECTS: [r"projects?", r"personal projects", r"key projects", r"notable projects"],
            ResumeSection.EDUCATION: [r"education", r"academic", r"qualification", r"degree"],
            ResumeSection.SKILLS: [r"skills?", r"technologies", r"tech stack", r"tools", r"expertise", r"competencies"],
            ResumeSection.ACHIEVEMENTS: [r"achievements?", r"awards?", r"honors?", r"accomplishments"],
            ResumeSection.CERTIFICATIONS: [r"certifications?", r"certificates?", r"licenses?"],
        }

    def parse(self, resume_text: str, source_file: str = "") -> MasterResume:
        """Parse resume text into MasterResume."""

        # Split into sections
        sections = self._split_sections(resume_text)

        # Extract structured data
        employment = self._extract_employment(sections.get(ResumeSection.EXPERIENCE, ""))
        projects = self._extract_projects(sections.get(ResumeSection.PROJECTS, ""))
        education = self._extract_education(sections.get(ResumeSection.EDUCATION, ""))
        skills = self._extract_skills(sections.get(ResumeSection.SKILLS, ""))
        achievements = self._extract_achievements(sections.get(ResumeSection.ACHIEVEMENTS, ""))

        return MasterResume(
            resume_id=f"master_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
            full_text=resume_text,
            sections=sections,
            source_file=source_file,
            employment=employment,
            projects=projects,
            education=education,
            skills=skills,
            achievements=achievements,
        )

    def _split_sections(self, text: str) -> dict[ResumeSection, str]:
        """Split resume into sections based on headings."""
        sections = {}
        lines = text.split('\n')

        current_section = ResumeSection.HEADER
        current_content = []

        for line in lines:
            line_stripped = line.strip()
            if not line_stripped:
                current_content.append(line)
                continue

            # Check if line is a section header
            detected_section = self._detect_section_header(line_stripped)
            if detected_section and detected_section != current_section:
                # Save previous section
                if current_content:
                    sections[current_section] = '\n'.join(current_content).strip()
                # Start new section
                current_section = detected_section
                current_content = [line]
            else:
                current_content.append(line)

        # Save last section
        if current_content:
            sections[current_section] = '\n'.join(current_content).strip()

        return sections

    def _detect_section_header(self, line: str) -> ResumeSection | None:
        """Detect if line is a section header."""
        line_lower = line.lower()

        # Common header patterns
        if re.match(r'^[A-Z\s]{3,}$', line) and len(line) < 50:
            for section, patterns in self.section_patterns.items():
                for pattern in patterns:
                    if re.search(pattern, line_lower):
                        return section

        # Numbered sections
        if re.match(r'^\d+\.?\s+[A-Z]', line):
            for section, patterns in self.section_patterns.items():
                for pattern in patterns:
                    if re.search(pattern, line_lower):
                        return section

        return None

    def _extract_employment(self, text: str) -> list[dict]:
        """Extract employment records from experience section."""
        employment = []

        # Pattern: Company — Role — Dates
        # Pattern: Role at Company (Dates)
        # Pattern: Company | Role | Dates

        # Split by double newlines or clear separators
        entries = re.split(r'\n\s*\n', text)

        for entry in entries:
            entry = entry.strip()
            if not entry or len(entry) < 20:
                continue

            emp = self._parse_employment_entry(entry)
            if emp:
                employment.append(emp)

        return employment

    def _parse_employment_entry(self, text: str) -> dict | None:
        """Parse a single employment entry."""
        lines = [l.strip() for l in text.split('\n') if l.strip()]
        if not lines:
            return None

        # Try to extract company, role, dates from first line
        first_line = lines[0]

        # Common patterns
        patterns = [
            r'^(.+?)\s*[—|–-]\s*(.+?)\s*[—|–-]\s*(.+)$',  # Company — Role — Dates
            r'^(.+?)\s*\|\s*(.+?)\s*\|\s*(.+)$',  # Company | Role | Dates
            r'^(.+?)\s+at\s+(.+?)\s*[\(\[](.+?)[\)\]]$',  # Role at Company (Dates)
            r'^(.+?)\s*[\(\[](.+?)[\)\]]\s*[—|–-]\s*(.+)$',  # Company (Dates) — Role
        ]

        company = ""
        role = ""
        dates = ""

        for pattern in patterns:
            match = re.match(pattern, first_line)
            if match:
                groups = match.groups()
                if len(groups) >= 3:
                    # Determine which is company vs role
                    if 'at' in pattern:
                        role, company, dates = groups[0], groups[1], groups[2]
                    else:
                        company, role, dates = groups[0], groups[1], groups[2]
                    break

        if not company:
            # Fallback: first line is company, second is role
            company = first_line
            if len(lines) > 1:
                role = lines[1]

        # Extract bullets
        bullets = []
        for line in lines[1:]:
            if line.startswith(('•', '-', '*', '·', '►')):
                bullets.append(re.sub(r'^[•\-\*\·►]\s*', '', line))
            elif re.match(r'^\d+\.', line):
                bullets.append(re.sub(r'^\d+\.\s*', '', line))

        return {
            "company": company.strip(),
            "role": role.strip(),
            "dates": dates.strip(),
            "bullets": bullets,
            "raw_text": text,
        }

    def _extract_projects(self, text: str) -> list[dict]:
        """Extract project records."""
        projects = []
        entries = re.split(r'\n\s*\n', text)

        for entry in entries:
            entry = entry.strip()
            if not entry or len(entry) < 15:
                continue

            lines = [l.strip() for l in entry.split('\n') if l.strip()]
            if not lines:
                continue

            name = lines[0]
            description = ""
            technologies = []
            bullets = []

            for line in lines[1:]:
                if line.lower().startswith(('tech:', 'technologies:', 'stack:', 'tools:')):
                    tech_text = re.sub(r'^(?:tech|technologies|stack|tools):\s*', '', line, flags=re.IGNORECASE)
                    technologies = [t.strip() for t in re.split(r'[,\|;]', tech_text)]
                elif line.startswith(('•', '-', '*', '·')):
                    bullets.append(re.sub(r'^[•\-\*\·]\s*', '', line))
                else:
                    description += line + " "

            projects.append({
                "name": name,
                "description": description.strip(),
                "technologies": technologies,
                "bullets": bullets,
                "raw_text": entry,
            })

        return projects

    def _extract_education(self, text: str) -> list[dict]:
        """Extract education records."""
        education = []
        entries = re.split(r'\n\s*\n', text)

        for entry in entries:
            entry = entry.strip()
            if not entry or len(entry) < 10:
                continue

            lines = [l.strip() for l in entry.split('\n') if l.strip()]
            if not lines:
                continue

            education.append({
                "institution": lines[0],
                "degree": lines[1] if len(lines) > 1 else "",
                "details": '\n'.join(lines[2:]) if len(lines) > 2 else "",
                "raw_text": entry,
            })

        return education

    def _extract_skills(self, text: str) -> list[str]:
        """Extract skills list."""
        skills = []

        # Split by common delimiters
        for line in text.split('\n'):
            line = line.strip()
            if not line or line.lower().startswith(('skills', 'technologies', 'tech stack', 'tools')):
                continue

            # Split line by delimiters
            for skill in re.split(r'[,\|;•\-\*]', line):
                skill = skill.strip()
                if skill and len(skill) > 1 and len(skill) < 50:
                    skills.append(skill)

        # Deduplicate
        seen = set()
        unique = []
        for s in skills:
            s_lower = s.lower()
            if s_lower not in seen:
                seen.add(s_lower)
                unique.append(s)

        return unique

    def _extract_achievements(self, text: str) -> list[str]:
        """Extract achievements."""
        achievements = []

        for line in text.split('\n'):
            line = line.strip()
            if not line or line.lower().startswith(('achievements', 'awards', 'honors', 'accomplishments')):
                continue
            if line.startswith(('•', '-', '*', '·')):
                achievements.append(re.sub(r'^[•\-\*\·]\s*', '', line))

        return achievements
