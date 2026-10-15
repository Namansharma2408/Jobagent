"""Profile connection-state detection and Connect action.

Principles:
- Only act on unambiguous visible UI state.
- Never click Follow/Message/Subscribe/More-subitems blindly.
- Connection requests are sent WITHOUT a note by default.
- Any ambiguity -> UNKNOWN, no action.
"""

from __future__ import annotations

import re
import random
import time
from dataclasses import dataclass
from enum import Enum
from urllib.parse import quote, unquote, urlsplit

from apps.pacing.linkedin import (
    LinkedInProtectionError,
    assert_linkedin_allowed,
)
from apps.core.logging import get_logger
from apps.outreach.people_selectors import (
    ACTION_ANCESTOR_SELECTOR,
    CONNECT_MENU_ITEM_SELECTOR,
    DIRECT_CONNECT_SELECTOR,
    MORE_ACTIONS_SELECTOR,
    SEND_BUTTON_SELECTOR,
    SEND_WITHOUT_NOTE_SELECTOR,
    VISIBLE_ACTIONS_SELECTOR,
)

logger = get_logger(__name__)


class ConnectionState(str, Enum):
    """Normalized LinkedIn relationship states (categorical, read-only).

    Only NOT_CONNECTED is potentially actionable. Every other state --
    including UNKNOWN -- is non-actionable. UNKNOWN must never be
    converted into NOT_CONNECTED.
    """

    NOT_CONNECTED = "NOT_CONNECTED"
    PENDING = "PENDING"
    CONNECTED = "CONNECTED"
    MESSAGE_ONLY = "MESSAGE_ONLY"
    FOLLOW_ONLY = "FOLLOW_ONLY"
    UNKNOWN = "UNKNOWN"

    # --- Deprecated aliases (backward compatibility only, do not use) ---
    # Existing rows/code may reference REQUEST_PENDING / FOLLOWING /
    # UNAVAILABLE. They resolve to the normalized states above so old
    # `is` checks keep working; the detector itself only returns the
    # six normalized states.
    REQUEST_PENDING = "PENDING"
    FOLLOWING = "FOLLOW_ONLY"
    UNAVAILABLE = "UNKNOWN"


@dataclass(frozen=True)
class ConnectionStateDetail:
    """Normalized state + deterministic evidence for diagnostics."""

    state: ConnectionState
    evidence: str = ""
    source: str = "profile_action_button"


def is_actionable_state(state: ConnectionState | str | None) -> bool:
    """Return True only for NOT_CONNECTED (potentially actionable)."""
    try:
        value = state.value if isinstance(state, ConnectionState) else str(state or "")
    except Exception:
        return False
    return value == ConnectionState.NOT_CONNECTED.value


@dataclass
class ConnectOutcome:
    state: ConnectionState
    action: str  # "sent", "already_connected", "pending", "blocked", "unknown", "failed", "dry_run"
    detail: str = ""


def _visible_profile_action_texts(page, profile_name: str) -> list[str]:
    """Read action labels only from the target profile's visible card."""
    target = " ".join((profile_name or "").lower().split())
    if not target:
        return []
    try:
        controls = page.locator(VISIBLE_ACTIONS_SELECTOR).all()
    except Exception:
        return []
    actions: list[str] = []
    for control in controls[:100]:
        try:
            label = " ".join((control.inner_text(timeout=700) or "").split())
            aria = " ".join((control.get_attribute("aria-label", timeout=700) or "").split())
            combined = f"{label} {aria}".strip()
            if not combined:
                continue
            # LinkedIn's target Connect link names the profile explicitly.
            if target in aria.lower() and any(
                token in aria.lower() for token in ("connect", "pending", "following")
            ):
                actions.append(combined)
                continue
            ancestor = control
            for _ in range(5):
                context = " ".join((ancestor.inner_text(timeout=700) or "").lower().split())
                if target in context:
                    actions.append(combined)
                    break
                ancestor = ancestor.locator(ACTION_ANCESTOR_SELECTOR)
        except Exception as exc:
            logger.warning("could not inspect a visible profile action: %s", exc)
            continue
    return actions


_UNAVAILABLE_PHRASES = (
    "this profile is unavailable",
    "profile not found",
    "member not found",
    "page doesn't exist",
)

_CONNECTED_RE = re.compile(r"\bconnected\b", re.IGNORECASE)
_PENDING_RE = re.compile(r"\bpending\b", re.IGNORECASE)
# Explicit "Connect" action; must not match the "Connected" relationship
# state, so callers must check _CONNECTED_RE first.
_CONNECT_ACTION_RE = re.compile(r"\bconnect\b", re.IGNORECASE)
_MESSAGE_RE = re.compile(r"^\s*message\b|\bmessage\b", re.IGNORECASE)
_FOLLOW_RE = re.compile(r"\bfollow(?:ing)?\b", re.IGNORECASE)


def _has_connected(texts: list[str]) -> bool:
    return any(bool(_CONNECTED_RE.search(t or "")) for t in texts)


def _has_pending(texts: list[str]) -> bool:
    for t in texts or []:
        lowered = (t or "").lower()
        if "pending" in lowered:
            return True
        # Explicit withdraw/invitation UI scoped to the target profile's
        # card is pending evidence; bare "withdraw" alone is not enough.
        if "withdraw" in lowered and "invit" in lowered:
            return True
        if "invit" in lowered and ("sent" in lowered or "pending" in lowered):
            return True
    return False


def _has_connect_action(texts: list[str]) -> bool:
    for t in texts or []:
        if _CONNECTED_RE.search(t or ""):
            continue  # "Connected" state is not a Connect action.
        if _CONNECT_ACTION_RE.search(t or ""):
            return True
    return False


def _has_message(texts: list[str]) -> bool:
    return any((t or "").strip().lower().startswith("message") for t in texts or [])


def _has_follow(texts: list[str]) -> bool:
    return any(bool(_FOLLOW_RE.search(t or "")) for t in texts or [])


def detect_connection_state_detail(
    page,
    *,
    expected_url: str = "",
    expected_name: str = "",
) -> ConnectionStateDetail:
    """Read-only classification of the profile's connection state.

    Precedence (deterministic):
        1. protection/challenge -> raise (existing handling)
        2. CONNECTED (explicit "Connected" state)
        3. PENDING (explicit Pending / scoped Withdraw-invitation UI)
        4. NOT_CONNECTED (explicit Connect action)
        5. MESSAGE_ONLY (Message with no Connect/stronger state)
        6. FOLLOW_ONLY (Follow/Following with no stronger state)
        7. UNKNOWN (conflicting-insufficient/unexpected DOM, unavailable,
           target mismatch, errors)

    Never clicks anything, never opens dialogs, never sends anything.
    Never infers from URL/name/title alone.
    """
    try:
        url = page.url.lower()
        text = (page.locator("body").inner_text(timeout=3_000) or "").lower()
        title = page.title()
    except Exception:
        return ConnectionStateDetail(
            ConnectionState.UNKNOWN,
            "No unambiguous connection state detected",
            "profile_action_button",
        )

    try:
        assert_linkedin_allowed(url=url, text=text)
    except LinkedInProtectionError:
        raise

    if any(phrase in text for phrase in _UNAVAILABLE_PHRASES):
        return ConnectionStateDetail(
            ConnectionState.UNKNOWN,
            "Profile unavailable or not found",
            "profile_body",
        )

    if expected_url:
        try:
            from apps.outreach.people_parser import canonical_profile_url

            if canonical_profile_url(page.url) != canonical_profile_url(expected_url):
                return ConnectionStateDetail(
                    ConnectionState.UNKNOWN,
                    "Profile URL mismatch",
                    "profile_target_check",
                )
        except Exception:
            return ConnectionStateDetail(
                ConnectionState.UNKNOWN,
                "No unambiguous connection state detected",
                "profile_action_button",
            )
    if expected_name:
        try:
            body = page.locator("body").inner_text(timeout=3_000) or ""
        except Exception:
            return ConnectionStateDetail(
                ConnectionState.UNKNOWN,
                "No unambiguous connection state detected",
                "profile_action_button",
            )
        if expected_name.split()[0] not in body:
            return ConnectionStateDetail(
                ConnectionState.UNKNOWN,
                "Profile name mismatch",
                "profile_target_check",
            )

    profile_name = re.sub(r"\s*\|\s*linkedin\s*$", "", title or "", flags=re.IGNORECASE).strip()
    try:
        texts = [t.lower() for t in _visible_profile_action_texts(page, profile_name)]
    except Exception:
        return ConnectionStateDetail(
            ConnectionState.UNKNOWN,
            "No unambiguous connection state detected",
            "profile_action_button",
        )

    if _has_connected(texts):
        return ConnectionStateDetail(
            ConnectionState.CONNECTED,
            "Connected relationship state visible",
            "profile_action_button",
        )
    if _has_pending(texts):
        return ConnectionStateDetail(
            ConnectionState.PENDING,
            "Pending relationship state visible",
            "profile_action_button",
        )
    if _has_connect_action(texts):
        # A Message control can coexist with Connect on an unconnected
        # profile. The target card's Connect action takes precedence.
        return ConnectionStateDetail(
            ConnectionState.NOT_CONNECTED,
            "Connect button visible",
            "profile_action_button",
        )
    if _has_message(texts):
        return ConnectionStateDetail(
            ConnectionState.MESSAGE_ONLY,
            "Message action visible without Connect",
            "profile_action_button",
        )
    if _has_follow(texts):
        return ConnectionStateDetail(
            ConnectionState.FOLLOW_ONLY,
            "Follow action visible without Connect",
            "profile_action_button",
        )
    return ConnectionStateDetail(
        ConnectionState.UNKNOWN,
        "No unambiguous connection state detected",
        "profile_action_button",
    )


def detect_connection_state(page, *, expected_url: str = "", expected_name: str = "") -> ConnectionState:
    """Classify the profile's connection state from the visible UI.

    Read-only: inspects visible action labels only, never clicks.
    Preserved signature (page-only calls still work); optional
    expected_url/expected_name add a target-identity guard.
    """
    return detect_connection_state_detail(
        page, expected_url=expected_url, expected_name=expected_name
    ).state


def _normalise_text(value: str | None) -> str:
    return " ".join((value or "").lower().split())


def _safe_attr(control, name: str) -> str:
    """Best-effort attribute read across Playwright and test fakes."""
    try:
        try:
            value = control.get_attribute(name, timeout=700)
        except TypeError:
            value = control.get_attribute(name)
        return str(value or "")
    except Exception:
        return ""


def _safe_inner_text(control, limit: int = 80) -> str:
    try:
        text = control.inner_text(timeout=700) or ""
    except Exception:
        return ""
    return " ".join(str(text).split())[:limit]


def collect_profile_action_diagnostics(
    page,
    profile_name: str,
    profile_url: str = "",
) -> dict:
    """Read-only target-scoped diagnostics for the profile action area.

    Never clicks, never navigates, never sends. Inspects only:
    - current/target URLs, title, normalized name
    - visible action controls (text/aria/href, capped)
    - filtered target-scoped action texts (the detector input)
    - deterministic flags derived from those texts
    - read-only detector outcome (no More-menu inspection)
    - custom-invite anchors + vanity resolution + invite URL
    - whether the target's More control exists (no click)

    Deterministic and log-safe (all strings truncated, no DOM dump).
    """
    diag: dict = {}
    target = _normalise_text(profile_name)
    diag["profile_name"] = profile_name or ""
    diag["normalized_name"] = target
    diag["target_profile_url"] = profile_url or ""
    try:
        current_url = page.url or ""
    except Exception:
        current_url = ""
    diag["current_url"] = (current_url or "")[:300]
    try:
        title = page.title() or ""
    except Exception:
        title = ""
    diag["title"] = " ".join(str(title).split())[:200]

    expected_vanity = extract_vanity_name(profile_url or current_url)
    diag["expected_vanity"] = expected_vanity

    # Visible action controls (capped, truncated; no full DOM).
    visible: list[dict] = []
    try:
        controls = page.locator(VISIBLE_ACTIONS_SELECTOR).all()
    except Exception:
        controls = []
    for control in (controls or [])[:40]:
        try:
            text = _safe_inner_text(control)
        except Exception:
            text = ""
        try:
            aria = " ".join(_safe_attr(control, "aria-label").split())[:120]
        except Exception:
            aria = ""
        try:
            href = _safe_attr(control, "href")[:200]
        except Exception:
            href = ""
        if not (text or aria or href):
            continue
        visible.append({"text": text, "aria": aria, "href": href})
        if len(visible) >= 25:
            break
    diag["n_visible_controls"] = len(visible)
    diag["visible_controls"] = visible

    def _present(keyword: str) -> bool:
        kw = keyword.lower()
        return any(
            kw in (c.get("text") or "").lower() or kw in (c.get("aria") or "").lower()
            for c in visible
        )

    diag["more_present"] = _present("more")
    diag["message_present"] = _present("message")
    diag["follow_present"] = _present("follow") or _present("following")

    # Filtered target-scoped texts (exact detector input).
    try:
        filtered = _visible_profile_action_texts(page, profile_name or "")
    except Exception:
        filtered = []
    filtered = [str(t or "")[:120] for t in (filtered or [])][:20]
    diag["filtered_texts"] = filtered
    diag["has_connected"] = _has_connected(filtered)
    diag["has_pending"] = _has_pending(filtered)
    diag["has_connect_action"] = _has_connect_action(filtered)
    diag["has_message"] = _has_message(filtered)
    diag["has_follow"] = _has_follow(filtered)

    # Read-only detector outcome (never opens More).
    try:
        readonly = detect_connection_state_detail(page)
        diag["read_only_state"] = readonly.state.value
        diag["read_only_evidence"] = str(readonly.evidence or "")[:200]
        diag["read_only_source"] = str(readonly.source or "")[:80]
    except LinkedInProtectionError:
        raise
    except Exception as exc:
        diag["read_only_state"] = ConnectionState.UNKNOWN.value
        diag["read_only_evidence"] = f"diagnostics detector error: {type(exc).__name__}"[:200]
        diag["read_only_source"] = "profile_action_diagnostics"

    # Custom-invite anchors (target-scoped cross-check, no click).
    anchors: list[dict] = []
    try:
        invite_controls = page.locator(INVITE_LINK_SELECTOR).all()
    except Exception:
        invite_controls = []
    for control in (invite_controls or [])[:20]:
        href = _safe_attr(control, "href")[:200]
        aria = " ".join(_safe_attr(control, "aria-label").split())[:120]
        vanity = extract_vanity_from_invite_href(href)
        matches = (
            _invite_link_matches_target(vanity, aria, profile_name or "", expected_vanity)
            if vanity
            else False
        )
        anchors.append(
            {"href": href, "aria": aria, "vanity": vanity, "matches_target": matches}
        )
        if len(anchors) >= 10:
            break
    diag["invite_anchors"] = anchors
    diag["invite_anchor_count"] = len(anchors)
    diag["target_invite_anchor_present"] = any(a.get("matches_target") for a in anchors)

    try:
        found_vanity = _find_target_invite_vanity(page, profile_name or "", expected_vanity)
    except Exception:
        found_vanity = ""
    diag["found_vanity"] = found_vanity or ""
    try:
        invite_url = resolve_target_invite_url(page, profile_name or "", profile_url or "")
    except Exception:
        invite_url = ""
    diag["invite_url"] = (invite_url or "")[:300]
    diag["invite_url_matches_target"] = bool(
        invite_url and expected_vanity and expected_vanity.lower() in invite_url.lower()
    )
    diag["resolved_vanity"] = found_vanity or expected_vanity

    # Target-scoped More control existence (lookup only, never clicked here).
    try:
        more = _find_target_more_actions(page, profile_name or "")
        diag["target_more_found"] = more is not None
    except Exception:
        diag["target_more_found"] = False
    # Menu contents require opening More; the send path reports that via
    # CONNECTION_REQUEST_RESULT. Read-only diagnostics never clicks.
    diag["menu_inspected"] = False
    diag["menu_has_connect"] = None
    return diag


# ---------------------------------------------------------------------------
# Target-specific custom-invite URL flow.
#
# LinkedIn exposes a target-specific invitation entry point such as:
#   href="/preload/custom-invite/?vanityName=rishabh-rastogi-0211"
#   aria-label="Invite Rishabh Rastogi to connect"
# The vanity name is the /in/<slug> from the canonical profile URL.
# Selectors below intentionally use only the href fragment, never LinkedIn's
# generated CSS classes.
# ---------------------------------------------------------------------------

INVITE_LINK_SELECTOR = "a[href*='preload/custom-invite']"

_INVITE_VANITY_RE = re.compile(r"vanityName=([^&#?]+)", re.IGNORECASE)

_INVITE_NAV_TIMEOUT_MS = 30_000


def extract_vanity_name(profile_url: str) -> str:
    """Return the /in/<slug> vanity name from a LinkedIn profile URL."""
    raw = (profile_url or "").strip()
    if not raw:
        return ""
    if raw.startswith("/"):
        raw = f"https://www.linkedin.com{raw}"
    try:
        parts = urlsplit(raw)
    except Exception:
        return ""
    host = (parts.netloc or "").lower()
    if host and host not in {"linkedin.com", "www.linkedin.com"}:
        return ""
    path = parts.path or ""
    # urlsplit with a bare slug (no scheme) still lands in path.
    match = re.search(r"/in/([^/?#]+)", path, re.IGNORECASE)
    if not match:
        return ""
    slug = (match.group(1) or "").strip().strip("/")
    if not slug:
        return ""
    try:
        slug = unquote(slug).strip().strip("/")
    except Exception:
        pass
    return slug


def extract_vanity_from_invite_href(href: str) -> str:
    """Return the vanityName query value from a custom-invite href."""
    if not href:
        return ""
    match = _INVITE_VANITY_RE.search(href or "")
    if not match:
        return ""
    value = (match.group(1) or "").strip()
    if not value:
        return ""
    try:
        value = unquote(value).strip()
    except Exception:
        pass
    return value


def build_custom_invite_url(vanity_name: str) -> str:
    """Return the target-specific preload custom-invite URL."""
    slug = (vanity_name or "").strip().strip("/")
    if not slug:
        return ""
    return f"https://www.linkedin.com/preload/custom-invite/?vanityName={quote(slug, safe='-_.')}"


def _invite_link_matches_target(
    href_vanity: str,
    aria_label: str,
    profile_name: str,
    expected_vanity: str = "",
) -> bool:
    """True only when an invite link's vanity/name belongs to the target."""
    vanity = (href_vanity or "").strip()
    if not vanity:
        return False
    if expected_vanity:
        # A rec-card invite for another profile must never match.
        if vanity.lower() != expected_vanity.strip().lower():
            return False
        target = _normalise_text(profile_name)
        if target and (aria_label or ""):
            if target not in _normalise_text(aria_label):
                return False
        return True
    target = _normalise_text(profile_name)
    if not target:
        return False
    return target in _normalise_text(aria_label)


def _find_target_invite_vanity(
    page,
    profile_name: str,
    expected_vanity: str = "",
) -> str:
    """Find the target's vanityName from its own custom-invite link.

    Scans only href-based invite anchors (no CSS-class dependency) and
    returns a vanity only when it belongs to the intended target. Links
    belonging to recommendation cards / other profiles are ignored.
    Returns "" when no target-scoped link is present.
    """
    try:
        controls = page.locator(INVITE_LINK_SELECTOR).all()
    except Exception:
        return ""
    for control in (controls or [])[:50]:
        try:
            try:
                href = control.get_attribute("href", timeout=700)
            except TypeError:
                href = control.get_attribute("href")
            vanity = extract_vanity_from_invite_href(href or "")
            if not vanity:
                continue
            try:
                aria = control.get_attribute("aria-label", timeout=700)
            except TypeError:
                try:
                    aria = control.get_attribute("aria-label")
                except Exception:
                    aria = ""
            except Exception:
                aria = ""
            if _invite_link_matches_target(vanity, aria or "", profile_name, expected_vanity):
                return vanity
        except Exception:
            continue
    return ""


def resolve_target_invite_url(
    page,
    profile_name: str,
    profile_url: str = "",
) -> str:
    """Resolve the target-specific custom-invite URL, or "" if not resolvable.

    The vanity comes from the target's canonical profile URL (explicit
    profile_url, else the current page URL). A page-level invite link is
    used only as a target-scoping cross-check: another profile's invite
    URL is never returned.
    """
    source = (profile_url or "").strip()
    if not source:
        try:
            source = (page.url or "").strip()
        except Exception:
            source = ""
    expected = extract_vanity_name(source)
    if not expected:
        return ""
    try:
        found = _find_target_invite_vanity(page, profile_name, expected)
    except Exception:
        found = ""
    vanity = found or expected
    # Final guard: never substitute another profile's vanity.
    if vanity.lower() != expected.lower():
        return ""
    return build_custom_invite_url(vanity)


def _connect_control_matches_target(control, profile_name: str) -> bool:
    """Return True only when a visible Connect control belongs to target."""

    target = _normalise_text(profile_name)
    if not target:
        return False

    try:
        if not control.is_visible():
            return False
    except Exception:
        return False

    try:
        aria = _normalise_text(
            control.get_attribute("aria-label", timeout=700)
        )
    except Exception:
        aria = ""

    # Strongest evidence:
    # LinkedIn profile Connect controls commonly expose:
    # "Invite <NAME> to connect"
    if aria:
        expected_phrases = (
            f"invite {target} to connect",
            f"{target} to connect",
        )

        if any(
            phrase in aria
            for phrase in expected_phrases
        ):
            return True

    # Secondary evidence:
    # walk upward through the control's visible card/action container and
    # require the exact candidate name to be present.
    try:
        ancestor = control

        for _ in range(6):
            context = _normalise_text(
                ancestor.inner_text(timeout=700)
            )

            if target in context:
                return True

            ancestor = ancestor.locator(
                ACTION_ANCESTOR_SELECTOR
            )

    except Exception as exc:
        logger.warning(
            "could not inspect Connect control ancestry: %s",
            exc,
        )

    return False


def _find_target_more_actions(page, profile_name: str):
    """Find the More-actions control belonging to the target profile."""

    target = _normalise_text(profile_name)
    if not target:
        return None

    try:
        controls = page.locator(
            MORE_ACTIONS_SELECTOR
        ).all()
    except Exception as exc:
        logger.warning(
            "More-actions lookup failed: %s",
            exc,
        )
        return None

    for control in controls[:50]:
        try:
            if not control.is_visible():
                continue

            ancestor = control

            for _ in range(7):
                context = _normalise_text(
                    ancestor.inner_text(timeout=700)
                )

                if target in context:
                    return control

                ancestor = ancestor.locator(
                    ACTION_ANCESTOR_SELECTOR
                )

        except Exception:
            continue

    # Fallback (still target-scoped): live evidence (Niv Yahel / Ellie S.)
    # shows the profile-header More button carries no aria-label and no
    # target name within its own 7-level ancestor chain, while sibling
    # header controls are explicitly target-labeled
    # (aria="Follow <NAME>", aria="Manage notifications about <NAME>").
    # A page-level More candidate sharing a small container with such an
    # explicitly target-labeled control belongs to the target. The
    # returned locator is always the page-level More candidate itself
    # (directly clickable); nested scoped locators are never returned
    # because they do not resolve to actionable clicks. Never accepts a
    # bare first-More; the shared-container requirement is the safety
    # bound.
    try:
        return _find_target_more_via_labeled_sibling(page, profile_name)
    except Exception:
        return None


def _find_target_more_via_labeled_sibling(page, profile_name: str):
    """Sibling-container fallback for the target's More button (no click).

    Live evidence (Niv Yahel / Ellie S.): the profile-header More button
    is a bare `More` text button with no aria-label, so the aria-based
    MORE_ACTIONS_SELECTOR never matches it. This fallback scans visible
    buttons for exact-`More` text (post "see more" expanders never match
    exactly) and returns the page-level candidate sharing a small
    container with BOTH an explicitly target-labeled control (aria-label
    containing the full normalized target name, e.g. "Follow <NAME>")
    AND another profile-action control (Message/Follow/Connect keyword).
    Returns the page-level candidate itself (directly clickable); never
    returns nested locators or a generic first-More.
    """
    target = _normalise_text(profile_name)
    if not target:
        return None
    try:
        from apps.outreach.people_selectors import VISIBLE_ACTIONS_SELECTOR as _VIS
    except Exception:
        _VIS = "button:visible, a:visible"
    try:
        candidates = page.locator(_VIS).all()
    except Exception:
        return None
    mores: list = []
    for control in (candidates or [])[:80]:
        try:
            aria = _normalise_text(_safe_attr(control, "aria-label"))
            text = _normalise_text(_safe_inner_text(control, limit=40))
        except Exception:
            continue
        if "more" in aria or text == "more":
            mores.append(control)
        if len(mores) >= 15:
            break
    for more in mores:
        try:
            if not more.is_visible():
                continue
        except Exception:
            continue
        container = more
        for _ in range(4):
            try:
                container = container.locator(ACTION_ANCESTOR_SELECTOR)
            except Exception:
                break
            try:
                siblings = container.locator(_VIS).all()
            except Exception:
                continue
            labeled = False
            action_kw = False
            for sibling in (siblings or [])[:15]:
                try:
                    s_aria = _normalise_text(_safe_attr(sibling, "aria-label"))
                    s_text = _normalise_text(_safe_inner_text(sibling, limit=60))
                except Exception:
                    continue
                if target and target in s_aria:
                    labeled = True
                combined = f"{s_aria} {s_text}"
                if any(kw in combined for kw in ("message", "follow", "connect")):
                    action_kw = True
                if labeled and action_kw:
                    break
            if labeled and action_kw:
                return more
    return None


def _find_connect_entry(page, profile_name: str):
    """
    Legacy Connect-action lookup (state discovery only, NOT the send path).

    The send path uses the target-specific preload custom-invite URL and
    must never click a Connect control. This helper is retained for
    backward compatibility / diagnostics and must not be called from
    send_connection_request.

    Never uses the first generic Connect control because profile pages can
    contain recommendation cards with their own Connect buttons.
    """

    # ------------------------------------------------------------------
    # 1. Direct Connect control
    # ------------------------------------------------------------------

    try:
        controls = page.locator(
            DIRECT_CONNECT_SELECTOR
        ).all()

        for control in controls[:100]:
            if _connect_control_matches_target(
                control,
                profile_name,
            ):
                return control

    except Exception as exc:
        logger.warning(
            "target Connect control lookup failed: %s",
            exc,
        )

    # ------------------------------------------------------------------
    # 2. Target-specific More -> Connect
    # ------------------------------------------------------------------

    try:
        more = _find_target_more_actions(
            page,
            profile_name,
        )

        if more is None:
            return None

        more.click(timeout=5_000)
        time.sleep(random.uniform(0.6, 1.2))

        menu_items = page.locator(
            CONNECT_MENU_ITEM_SELECTOR
        ).all()

        for menu_item in menu_items[:20]:
            try:
                if menu_item.is_visible():
                    return menu_item
            except Exception:
                continue

    except Exception as exc:
        logger.warning(
            "target More-actions Connect lookup failed: %s",
            exc,
        )

    return None

def _close_action_menu(page) -> None:
    """Return the More menu to a known closed state.

    Best-effort only: Escape dismisses an open menu and is a no-op when
    no menu is open. Never raises.
    """
    try:
        keyboard = getattr(page, "keyboard", None)
        if keyboard is not None:
            try:
                keyboard.press("Escape")
            except Exception:
                pass
    except Exception:
        pass


_INVITE_PROBE_SETTLE_MS = 1500

_INVITE_NOT_CONNECTABLE_MARKERS = (
    "can't be sent",
    "cannot be sent",
    "unable to send",
    "enter their email",
    "email address",
    "invitation limit",
    "invitation quota",
    "you can't send",
    "something went wrong",
    "no longer accepting invitations",
    "profile is unavailable",
)


def _probe_invite_page_for_connect(
    page, profile_name: str, diagnostics_out: dict | None = None
) -> str:
    """Read-only invite-page probe: "connectable", "not_connectable" or "unknown".

    Used ONLY by the action-scoped resolver when the profile surface shows
    Message/Follow but no direct Connect and the target More menu cannot
    be inspected via a trusted click. Opens the target-specific
    custom-invite URL derived from the CURRENT page URL (which must be a
    LinkedIn /in/ profile, else "unknown" with no navigation) and reads
    the dialog text. NEVER clicks Send or any other control.

    - "connectable": the page names the target and offers
      "Send without a note" (live evidence: Daniel Louis renders
      "Personalize your invitation to Daniel Louis" + the Send option
      despite a MESSAGE_ONLY button surface).
    - "not_connectable": explicit error/email/limit markers.
    - "unknown": anything else, navigation failure, or no profile vanity.

    Always navigates back to the source profile afterwards (best effort).
    LinkedIn protection signals propagate to the caller; everything else
    degrades to "unknown".
    """
    result = "unknown"
    detail = "invite probe not observable"
    try:
        source = (page.url or "").strip()
    except Exception:
        source = ""
    vanity = extract_vanity_name(source)
    if not vanity:
        if diagnostics_out is not None:
            diagnostics_out.update({"invite_probed": False, "invite_probe": result})
        return result
    invite_url = build_custom_invite_url(vanity)
    if not invite_url:
        if diagnostics_out is not None:
            diagnostics_out.update({"invite_probed": False, "invite_probe": result})
        return result
    try:
        page.goto(invite_url, wait_until="domcontentloaded", timeout=_INVITE_NAV_TIMEOUT_MS)
    except LinkedInProtectionError:
        raise
    except Exception as exc:
        detail = f"invite probe navigation failed: {type(exc).__name__}"
        if diagnostics_out is not None:
            diagnostics_out.update(
                {"invite_probed": True, "invite_probe": result, "invite_probe_detail": detail}
            )
        return result
    try:
        try:
            page.wait_for_timeout(_INVITE_PROBE_SETTLE_MS)
        except Exception:
            pass
        try:
            current_url = (page.url or "").lower()
        except Exception:
            current_url = ""
        try:
            body_text = (page.locator("body").inner_text(timeout=3_000) or "")
        except Exception:
            body_text = ""
        try:
            assert_linkedin_allowed(url=current_url, text=body_text.lower())
        except LinkedInProtectionError:
            raise
        except Exception:
            pass
        low = body_text.lower()
        first = (profile_name or "").split()[0].lower() if (profile_name or "").split() else ""
        if (
            first
            and first in low
            and "send without a note" in low
            and "invitation" in low
            and vanity.lower() in current_url
        ):
            result = "connectable"
            detail = "target-named invite dialog with Send option"
        elif any(marker in low for marker in _INVITE_NOT_CONNECTABLE_MARKERS):
            result = "not_connectable"
            detail = "invite page shows non-connectable marker"
    except LinkedInProtectionError:
        raise
    except Exception as exc:
        result = "unknown"
        detail = f"invite probe read failed: {type(exc).__name__}"
    finally:
        try:
            if source:
                page.goto(source, wait_until="domcontentloaded", timeout=_INVITE_NAV_TIMEOUT_MS)
        except Exception:
            pass
    try:
        logger.info(
            "invite probe: profile=%s vanity=%s result=%s detail=%s",
            profile_name,
            vanity,
            result,
            detail,
        )
    except Exception:
        pass
    if diagnostics_out is not None:
        diagnostics_out.update(
            {"invite_probed": True, "invite_probe": result, "invite_probe_detail": detail}
        )
    return result


def _resolve_connection_state_for_action(
    page, profile_name: str, diagnostics_out: dict | None = None
) -> ConnectionState:
    """Action-scoped state resolution (may click target More only).

    Read-only detector `detect_connection_state_detail` never opens the
    More menu, so `Message + Follow + More -> Connect` would be
    misclassified as MESSAGE_ONLY. This helper extends the read-only
    result for the send path only:

    1. Validate target identity (empty name -> UNKNOWN).
    2. Check visible target-profile state: CONNECTED, PENDING,
       direct CONNECT.
    3. If direct CONNECT exists -> NOT_CONNECTED.
    4. If direct CONNECT is absent and Message/Follow exists, locate
       the target profile's More button via `_find_target_more_actions`
       and click ONLY that control.
    5. Wait briefly, check the visible menu for Connect.
    6. If Connect exists -> NOT_CONNECTED, else MESSAGE_ONLY /
       FOLLOW_ONLY by existing precedence.
    7. Never use a generic `.first` Connect or More.

    The menu is always returned to a closed state (Escape) before
    returning so a later `_find_connect_entry(page, profile_name)` call
    starts from a known state.
    """
    target = _normalise_text(profile_name)
    if not target:
        if diagnostics_out is not None:
            diagnostics_out.update(
                {"target_more_found": False, "menu_inspected": False, "menu_has_connect": None}
            )
        return ConnectionState.UNKNOWN

    # Preserve protection behavior: raise on challenge, UNKNOWN on unreadable DOM.
    try:
        url = (page.url or "").lower()
    except Exception:
        return ConnectionState.UNKNOWN
    try:
        body_text = (page.locator("body").inner_text(timeout=3_000) or "").lower()
    except Exception:
        return ConnectionState.UNKNOWN
    try:
        assert_linkedin_allowed(url=url, text=body_text)
    except LinkedInProtectionError:
        raise
    except Exception:
        pass

    try:
        texts = [t.lower() for t in _visible_profile_action_texts(page, profile_name)]
    except Exception:
        return ConnectionState.UNKNOWN

    if _has_connected(texts):
        if diagnostics_out is not None:
            diagnostics_out.update(
                {"target_more_found": None, "menu_inspected": False, "menu_has_connect": None}
            )
        return ConnectionState.CONNECTED
    if _has_pending(texts):
        if diagnostics_out is not None:
            diagnostics_out.update(
                {"target_more_found": None, "menu_inspected": False, "menu_has_connect": None}
            )
        return ConnectionState.PENDING
    if _has_connect_action(texts):
        if diagnostics_out is not None:
            diagnostics_out.update(
                {"target_more_found": None, "menu_inspected": False, "menu_has_connect": None}
            )
        return ConnectionState.NOT_CONNECTED

    has_message = _has_message(texts)
    has_follow = _has_follow(texts)
    if not (has_message or has_follow):
        if diagnostics_out is not None:
            diagnostics_out.update(
                {"target_more_found": None, "menu_inspected": False, "menu_has_connect": None}
            )
        return ConnectionState.UNKNOWN

    try:
        more = _find_target_more_actions(page, profile_name)
    except Exception:
        more = None
    if more is None:
        try:
            logger.info(
                "target More menu not found: profile=%s has_message=%s has_follow=%s",
                profile_name,
                has_message,
                has_follow,
            )
        except Exception:
            pass
        if diagnostics_out is not None:
            diagnostics_out.update(
                {"target_more_found": False, "menu_inspected": False, "menu_has_connect": None}
            )
        probe = _probe_invite_page_for_connect(page, profile_name, diagnostics_out)
        if probe == "connectable":
            return ConnectionState.NOT_CONNECTED
        if has_message:
            return ConnectionState.MESSAGE_ONLY
        if has_follow:
            return ConnectionState.FOLLOW_ONLY
        return ConnectionState.UNKNOWN

    if diagnostics_out is not None:
        diagnostics_out.update({"target_more_found": True})

    try:
        try:
            scroll = getattr(more, "scroll_into_view_if_needed", None)
            if callable(scroll):
                try:
                    scroll(timeout=3_000)
                except TypeError:
                    scroll()
        except Exception:
            pass
        more.click(timeout=5_000)
    except Exception as exc:
        try:
            logger.info(
                "target More menu click failed: profile=%s error=%s",
                profile_name,
                f"{type(exc).__name__}: {str(exc)[:160]}",
            )
        except Exception:
            pass
        if diagnostics_out is not None:
            diagnostics_out.update(
                {
                    "menu_inspected": False,
                    "menu_has_connect": None,
                    "more_click_failed": True,
                    "more_click_error": f"{type(exc).__name__}: {str(exc)[:160]}",
                }
            )
        probe = _probe_invite_page_for_connect(page, profile_name, diagnostics_out)
        if probe == "connectable":
            return ConnectionState.NOT_CONNECTED
        if has_message:
            return ConnectionState.MESSAGE_ONLY
        if has_follow:
            return ConnectionState.FOLLOW_ONLY
        return ConnectionState.UNKNOWN

    try:
        time.sleep(random.uniform(0.6, 1.2))
    except Exception:
        pass

    found_connect = False
    menu_count = 0
    more_click_failed = False
    more_click_error = ""
    try:
        menu_items = page.locator(CONNECT_MENU_ITEM_SELECTOR).all()
        menu_count = len(menu_items or [])
        for menu_item in menu_items[:20]:
            try:
                if menu_item.is_visible():
                    found_connect = True
                    break
            except Exception:
                continue
    except Exception:
        found_connect = False
    finally:
        try:
            _close_action_menu(page)
        except Exception:
            pass

    try:
        logger.info(
            "target More menu inspected: profile=%s menu_items=%s menu_has_connect=%s",
            profile_name,
            menu_count,
            found_connect,
        )
    except Exception:
        pass
    if diagnostics_out is not None:
        diagnostics_out.update(
            {"menu_inspected": True, "menu_has_connect": found_connect, "menu_item_count": menu_count}
        )

    if found_connect:
        return ConnectionState.NOT_CONNECTED
    if has_message:
        return ConnectionState.MESSAGE_ONLY
    if has_follow:
        return ConnectionState.FOLLOW_ONLY
    return ConnectionState.UNKNOWN


def _send_without_note(page) -> str:
    """Handle the invitation modal: prefer 'Send without a note'."""
    try:
        no_note = page.locator(SEND_WITHOUT_NOTE_SELECTOR).first
        if no_note.count() > 0 and no_note.is_visible():
            no_note.click(timeout=5_000)
            time.sleep(random.uniform(1.0, 2.0))
            return "clicked"
    except Exception as exc:
        logger.warning("Send without a note control failed: %s", exc)

    # Fallback: if modal shows a plain 'Send' (no note required),
    # only click it when no 'Add a note' option is required first.
    try:
        send_btn = page.locator(SEND_BUTTON_SELECTOR).first
        if send_btn.count() > 0 and send_btn.is_visible():
            send_btn.click(timeout=5_000)
            time.sleep(random.uniform(1.0, 2.0))
            return "clicked"
    except Exception as exc:
        logger.warning("plain Send control failed: %s", exc)
    return "failed"


def send_connection_request(
    page,
    *,
    profile_name: str,
    profile_url: str = "",
    dry_run: bool = True,
    send_without_note: bool = True,
) -> ConnectOutcome:
    """Send a no-note connection request via the target-specific invite URL.

    Flow (safety-preserving):
    - Resolve action-scoped state; only NOT_CONNECTED is actionable.
    - Resolve the target-specific
      /preload/custom-invite/?vanityName=<target_vanity_name> from the
      target's canonical profile URL. Never use another profile's URL.
    - Verify the current page is the intended target profile before
      opening the invitation URL.
    - Open the invitation URL with page.goto() (the established browser
      navigation primitive). Opening it is NOT success.
    - Prefer "Send without a note", send, then require visible PENDING.
    - Never click a generic Connect control or a rec-card Connect.
    """
    action_diag: dict = {}
    try:
        state = _resolve_connection_state_for_action(
            page, profile_name, diagnostics_out=action_diag
        )
    except TypeError:
        # Test doubles may only accept (page, profile_name).
        action_diag = {}
        state = _resolve_connection_state_for_action(page, profile_name)
    try:
        logger.info(
            "connection state resolved: profile=%s state=%s more_found=%s menu_inspected=%s menu_has_connect=%s",
            profile_name,
            state.value,
            action_diag.get("target_more_found"),
            action_diag.get("menu_inspected"),
            action_diag.get("menu_has_connect"),
        )
    except Exception:
        pass
    if state is ConnectionState.CONNECTED:
        return ConnectOutcome(state, "already_connected")
    if state is ConnectionState.PENDING:
        return ConnectOutcome(state, "pending")
    if state is ConnectionState.FOLLOW_ONLY:
        return ConnectOutcome(state, "blocked", "following-only")
    if state is ConnectionState.MESSAGE_ONLY:
        return ConnectOutcome(state, "blocked", "message-only")
    if state is ConnectionState.UNKNOWN:
        return ConnectOutcome(state, "unknown", "no unambiguous action")

    if not send_without_note:
        return ConnectOutcome(state, "blocked", "no-note mode is disabled")

    invite_url = resolve_target_invite_url(page, profile_name, profile_url)
    if not invite_url:
        return ConnectOutcome(
            ConnectionState.UNKNOWN,
            "unknown",
            "invitation_flow_not_available: vanity name not resolvable",
        )

    if dry_run:
        try:
            logger.info(
                "resolved target-specific invitation URL: %s for %s",
                invite_url,
                profile_name,
            )
        except Exception:
            pass
        return ConnectOutcome(state, "dry_run", f"invitation URL resolved: {invite_url}")

    # Before opening the invitation URL: the current page must still be the
    # intended target profile with a matching name and NOT_CONNECTED state.
    # (_resolve above already established NOT_CONNECTED on the current page.)
    if profile_url:
        try:
            ok, target_detail = verify_profile_target(
                page,
                expected_url=profile_url,
                expected_name=profile_name,
            )
        except Exception as exc:
            return ConnectOutcome(
                ConnectionState.UNKNOWN,
                "unknown",
                f"target verification failed: {exc}",
            )
        if not ok:
            return ConnectOutcome(
                ConnectionState.UNKNOWN,
                "unknown",
                f"target verification failed: {target_detail}",
            )

    try:
        page.goto(
            invite_url,
            wait_until="domcontentloaded",
            timeout=_INVITE_NAV_TIMEOUT_MS,
        )
        time.sleep(random.uniform(1.0, 2.0))
    except LinkedInProtectionError:
        raise
    except Exception as exc:
        return ConnectOutcome(state, "failed", f"invitation_flow_not_available: {exc}")

    # Preserve protection behavior on the invitation page.
    try:
        current_url = (page.url or "").lower()
    except Exception:
        current_url = ""
    try:
        body_text = (page.locator("body").inner_text(timeout=3_000) or "").lower()
    except Exception:
        body_text = ""
    try:
        assert_linkedin_allowed(url=current_url, text=body_text)
    except LinkedInProtectionError:
        raise
    except Exception:
        pass

    try:
        result = _send_without_note(page)
    except Exception as exc:
        return ConnectOutcome(state, "failed", f"send_failed: {exc}")
    if result != "clicked":
        return ConnectOutcome(state, "failed", "send_control_not_available")
    # Opening the preload URL / clicking Send is not evidence of success.
    # Only persist a sent result after PENDING is visibly confirmed.
    # NOTE: the invite page itself is not a profile page, so the first
    # check is intentionally unguarded. The return-to-profile re-check
    # below IS target-guarded (expected_url/expected_name) so another
    # profile's state can never confirm this target's send.
    try:
        observed = detect_connection_state(page)
    except LinkedInProtectionError:
        raise
    except Exception:
        observed = ConnectionState.UNKNOWN
    if observed is ConnectionState.PENDING:
        return ConnectOutcome(observed, "sent", "PENDING observed after send")
    if observed is ConnectionState.UNKNOWN:
        # The invite page itself rarely exposes profile relationship state.
        # Return to the target profile once and re-verify before failing.
        source = (profile_url or "").strip()
        if source:
            try:
                page.goto(
                    source,
                    wait_until="domcontentloaded",
                    timeout=_INVITE_NAV_TIMEOUT_MS,
                )
                time.sleep(random.uniform(0.6, 1.2))
                observed = detect_connection_state(
                    page, expected_url=source, expected_name=profile_name
                )
            except LinkedInProtectionError:
                raise
            except Exception:
                pass
            if observed is ConnectionState.PENDING:
                return ConnectOutcome(observed, "sent", "PENDING observed after send")
        if observed is ConnectionState.UNKNOWN:
            return ConnectOutcome(
                observed, "unknown", "pending_verification_failed: send outcome not observable"
            )
        return ConnectOutcome(
            observed,
            "failed",
            f"pending_verification_failed: expected pending state, observed {observed.value}",
        )
    return ConnectOutcome(
        observed, "failed", f"pending_verification_failed: expected pending state, observed {observed.value}"
    )


def verify_profile_target(
    page,
    *,
    expected_url: str,
    expected_name: str = "",
) -> tuple[bool, str]:
    """True when the open profile matches the intended target."""
    try:
        url = page.url
    except Exception:
        return False, "no url"
    from apps.outreach.people_parser import canonical_profile_url

    if canonical_profile_url(url) != canonical_profile_url(expected_url):
        return False, f"url mismatch: {url}"
    if expected_name:
        try:
            text = page.locator("body").inner_text(timeout=3_000) or ""
        except Exception:
            return False, "no body text"
        if expected_name.split()[0] not in text:
            return False, "name mismatch"
    return True, "ok"
