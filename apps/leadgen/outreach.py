"""Outreach preparation: message drafts and the manual review workflow.

This module **prepares** outreach; it never sends anything.  There is no
bulk-messaging path, no connection automation and no credential use -
the operator reviews each draft and contacts the person themselves
through an authorized channel.

Two rules are enforced in code:

* a message never claims a job opening, a shared interest, a personal
  connection or an achievement that is not verified - missing facts
  become explicit placeholders;
* a contact who opted out or is flagged do-not-contact can never be
  moved into an outreach state and never receives a draft.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from apps.leadgen.models import (
    OUTREACH_CONTACTED,
    OUTREACH_DRAFTED,
    OUTREACH_FOLLOW_UP,
    OUTREACH_NOT_RELEVANT,
    OUTREACH_NOT_REVIEWED,
    OUTREACH_OPTED_OUT,
    OUTREACH_READY,
    OUTREACH_REPLIED,
    Contact,
)


#: Allowed workflow transitions.
OUTREACH_TRANSITIONS: dict[str, set[str]] = {
    OUTREACH_NOT_REVIEWED: {
        OUTREACH_READY,
        OUTREACH_DRAFTED,
        OUTREACH_NOT_RELEVANT,
        OUTREACH_OPTED_OUT,
    },
    OUTREACH_READY: {
        OUTREACH_DRAFTED,
        OUTREACH_CONTACTED,
        OUTREACH_NOT_RELEVANT,
        OUTREACH_OPTED_OUT,
        OUTREACH_FOLLOW_UP,
    },
    OUTREACH_DRAFTED: {
        OUTREACH_CONTACTED,
        OUTREACH_NOT_RELEVANT,
        OUTREACH_OPTED_OUT,
        OUTREACH_FOLLOW_UP,
    },
    OUTREACH_CONTACTED: {OUTREACH_REPLIED, OUTREACH_FOLLOW_UP, OUTREACH_NOT_RELEVANT},
    OUTREACH_REPLIED: {OUTREACH_FOLLOW_UP, OUTREACH_NOT_RELEVANT},
    OUTREACH_FOLLOW_UP: {OUTREACH_CONTACTED, OUTREACH_NOT_RELEVANT},
    OUTREACH_NOT_RELEVANT: {OUTREACH_NOT_REVIEWED, OUTREACH_READY},
    OUTREACH_OPTED_OUT: set(),
}

#: States in which a message may be drafted.
DRAFTABLE_STATES = {OUTREACH_NOT_REVIEWED, OUTREACH_READY, OUTREACH_DRAFTED}


class OutreachError(Exception):
    """Invalid outreach transition or a suppressed contact."""


@dataclass
class ApplicantContext:
    """The applicant's own facts (never invented)."""

    name: str = ""
    headline: str = ""
    skills: list[str] = field(default_factory=list)
    projects: list[str] = field(default_factory=list)
    summary: str = ""
    source_files: list[str] = field(default_factory=list)

    @classmethod
    def load(
        cls,
        *,
        profile_path: str | Path = "config/profile.json",
        facts_path: str | Path = "config/facts.json",
    ) -> "ApplicantContext":
        """Load the applicant context from the operator's own files.

        Missing files or missing fields are not an error - the draft
        then uses a placeholder instead of an invented fact.
        """
        context = cls()
        profile_file = Path(profile_path)
        if profile_file.exists():
            try:
                data = json.loads(profile_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                data = {}
            context.source_files.append(str(profile_file))
            context.name = str(data.get("name") or data.get("full_name") or "")
            context.headline = str(
                data.get("headline")
                or data.get("title")
                or data.get("current_role")
                or data.get("role")
                or ""
            )
            context.summary = str(data.get("summary") or data.get("about") or "")
            skills = data.get("skills") or data.get("technologies") or []
            if isinstance(skills, str):
                skills = [skills]
            if isinstance(skills, dict):
                skills = list(skills.keys())
            context.skills = [str(skill) for skill in skills if str(skill).strip()][:6]
            projects = data.get("projects") or []
            if isinstance(projects, str):
                projects = [projects]
            if isinstance(projects, dict):
                # A mapping of project -> a fact about it; keep both.
                projects = [
                    f"{name} ({value})" if value not in (None, "") else str(name)
                    for name, value in projects.items()
                ]
            context.projects = [str(p) for p in projects if str(p).strip()][:3]

        facts_file = Path(facts_path)
        if facts_file.exists() and not context.skills:
            try:
                facts = json.loads(facts_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                facts = {}
            context.source_files.append(str(facts_file))
            nested = facts.get("facts") if isinstance(facts.get("facts"), dict) else facts
            skills = nested.get("skills") or nested.get("core_skills") or []
            if isinstance(skills, str):
                skills = [skills]
            context.skills = [str(skill) for skill in skills if str(skill).strip()][:6]
        return context


@dataclass
class MessageDraft:
    """A prepared (never sent) message."""

    contact_id: str
    subject: str
    body: str
    placeholders: list[str] = field(default_factory=list)
    evidence: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "contact_id": self.contact_id,
            "subject": self.subject,
            "body": self.body,
            "placeholders": list(self.placeholders),
            "evidence": dict(self.evidence),
        }


def _first_name(contact: Contact) -> str:
    if contact.first_name:
        return contact.first_name
    return "[CONTACT FIRST NAME]"


def build_message_draft(
    contact: Contact,
    *,
    applicant: ApplicantContext | None = None,
) -> MessageDraft:
    """Build an individualized draft for one contact.

    Everything that is not verified becomes a visible placeholder.
    """
    applicant = applicant or ApplicantContext()
    placeholders: list[str] = []

    role = contact.current_job_title or "[RECIPIENT ROLE]"
    if not contact.current_job_title:
        placeholders.append("[RECIPIENT ROLE]")
    company = contact.current_company_name or "[COMPANY]"
    if not contact.current_company_name:
        placeholders.append("[COMPANY]")

    evidence = contact.technical_hiring_evidence or {}
    open_position = ""
    if evidence.get("claims_active_hiring") and contact.active_job_postings_url:
        job_families = contact.relevant_job_families or []
        open_position = job_families[0] if job_families else "[OPEN POSITION - VERIFY TITLE]"
        if job_families:
            placeholders.append("[OPEN POSITION - VERIFY TITLE]")

    hiring_sentence = (
        f"your open {open_position} role"
        if open_position
        else "your engineering hiring"
    )

    applicant_name = applicant.name or "[APPLICANT NAME]"
    if not applicant.name:
        placeholders.append("[APPLICANT NAME]")
    applicant_role = applicant.headline or "[APPLICANT ROLE]"
    if not applicant.headline:
        placeholders.append("[APPLICANT ROLE]")

    skill_text = ", ".join(applicant.skills) if applicant.skills else "[YOUR SKILLS]"
    if not applicant.skills:
        placeholders.append("[YOUR SKILLS]")

    location = contact.contact_city or contact.contact_country or ""
    location_clause = f" I am based in {location}." if location else ""

    subject = f"{role} at {company} - a quick question"

    body_lines = [
        f"Hi {_first_name(contact)},",
        "",
        f"I'm {applicant_name}, {applicant_role}.{location_clause} "
        f"I work with {skill_text}.",
    ]
    if applicant.projects:
        body_lines.append(
            "Recent work: " + "; ".join(applicant.projects) + "."
        )
    if evidence.get("claims_active_hiring"):
        intro = f"I saw {hiring_sentence} at {company}."
    else:
        intro = f"I'm interested in how {company} builds its engineering team."
    body_lines.extend(
        [
            "",
            f"{intro} "
            f"I'd like to ask whether {company} is hiring for a "
            f"{applicant_role.split(',')[0] if applicant_role else '[YOUR ROLE]'} profile.",
            "",
            "Would you be open to a short conversation about what the team needs? "
            "If you are not the right person, I would be grateful if you could point "
            "me to whoever leads hiring for that team.",
            "",
            "Thanks for your time,",
            applicant_name,
        ]
    )
    if contact.linkedin_profile_url:
        body_lines.insert(0, f"(profile: {contact.linkedin_profile_url})")

    return MessageDraft(
        contact_id=str(contact.contact_id),
        subject=subject,
        body="\n".join(body_lines),
        placeholders=sorted(set(placeholders)),
        evidence={
            "persona": contact.persona_category,
            "verification_status": contact.verification_status,
            "lead_score": contact.lead_score,
            "job_postings_url": contact.active_job_postings_url,
            "hiring_evidence_method": evidence.get("method", "none"),
        },
    )


def can_draft(contact: Contact) -> bool:
    """Whether a draft may be produced for this contact."""
    if contact.opt_out or contact.do_not_contact:
        return False
    return contact.outreach_status in DRAFTABLE_STATES


def set_outreach_status(
    contact: Contact,
    new_status: str,
    *,
    now: datetime | None = None,
    save: bool = True,
) -> Contact:
    """Move a contact through the outreach workflow.

    Opt-out / do-not-contact are terminal: no state other than
    ``opted_out`` may be reached, and no draft may be produced.
    """
    current = contact.outreach_status
    if current == new_status:
        return contact
    allowed = OUTREACH_TRANSITIONS.get(current, set())
    if new_status not in allowed:
        raise OutreachError(
            f"invalid outreach transition '{current}' -> '{new_status}'"
        )
    if contact.opt_out or contact.do_not_contact:
        if new_status != OUTREACH_OPTED_OUT:
            raise OutreachError(
                "contact is flagged opt-out / do-not-contact: outreach is refused"
            )

    contact.outreach_status = new_status
    reference = now or datetime.now(timezone.utc)
    if new_status == OUTREACH_CONTACTED:
        contact.last_contacted_at = reference
        contact.next_follow_up_at = reference + timedelta(days=5)
    elif new_status == OUTREACH_FOLLOW_UP:
        contact.next_follow_up_at = reference + timedelta(days=5)
    elif new_status == OUTREACH_REPLIED:
        contact.next_follow_up_at = None
    elif new_status == OUTREACH_OPTED_OUT:
        contact.opt_out = True
        contact.do_not_contact = True
        contact.next_follow_up_at = None
    if save:
        contact.save(
            update_fields=[
                "outreach_status",
                "last_contacted_at",
                "next_follow_up_at",
                "opt_out",
                "do_not_contact",
                "updated_at",
            ]
        )
    return contact


def draft_outreach_batch(
    contacts: list[Contact],
    *,
    applicant: ApplicantContext | None = None,
    limit: int | None = None,
    save: bool = True,
) -> list[MessageDraft]:
    """Draft messages for the contacts that may be contacted.

    Suppressed contacts are skipped, never drafted.
    """
    applicant = applicant or ApplicantContext.load()
    drafts: list[MessageDraft] = []
    for contact in contacts:
        if limit is not None and len(drafts) >= limit:
            break
        if not can_draft(contact):
            continue
        drafts.append(build_message_draft(contact, applicant=applicant))
        if save:
            set_outreach_status(contact, OUTREACH_DRAFTED)
    return drafts
