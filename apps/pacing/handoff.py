"""Human handoff: the only safe continuation for protection signals."""

from __future__ import annotations

from dataclasses import dataclass

from apps.pacing.linkedin import LinkedInEvent


@dataclass(frozen=True)
class HandoffRequest:
    provider: str
    job_title: str
    company: str
    reason: str
    required_action: str = (
        "Review the browser and continue manually."
    )

    def render(self) -> str:
        return (
            "ACTION REQUIRED\n\n"
            f"Provider: {self.provider}\n"
            f"Job: {self.job_title}\n"
            f"Company: {self.company}\n\n"
            "Reason:\n"
            f"{self.reason}\n\n"
            "Automation has been paused.\n\n"
            "Required action:\n"
            f"{self.required_action}"
        )


def handoff_for_linkedin_event(
    event: LinkedInEvent,
    *,
    job_title: str = "",
    company: str = "",
) -> HandoffRequest:
    reasons = {
        LinkedInEvent.CAPTCHA: "LinkedIn presented a CAPTCHA challenge.",
        LinkedInEvent.IDENTITY_VERIFICATION: "LinkedIn requires identity verification.",
        LinkedInEvent.LOGIN_CHALLENGE: "LinkedIn presented a login challenge.",
        LinkedInEvent.RESTRICTION: "LinkedIn reports an account restriction.",
        LinkedInEvent.SUSPICIOUS_ACTIVITY: "LinkedIn flagged unusual account activity.",
        LinkedInEvent.EASY_APPLY_PAUSE: "LinkedIn paused Easy Apply for this account.",
        LinkedInEvent.RATE_LIMIT: "LinkedIn rate-limited the session.",
        LinkedInEvent.HTTP_429: "LinkedIn returned HTTP 429.",
        LinkedInEvent.AUTHENTICATION_CHALLENGE: "LinkedIn presented an authentication challenge.",
    }
    return HandoffRequest(
        provider="LinkedIn",
        job_title=job_title,
        company=company,
        reason=reasons.get(event, "LinkedIn requires manual attention."),
    )
