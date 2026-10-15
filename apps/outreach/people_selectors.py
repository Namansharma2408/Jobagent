"""Centralized LinkedIn People/profile DOM selectors.

Selectors intentionally avoid generated LinkedIn ``dj...`` classes.

The People page contains many employee/recommendation cards, so callers must
scope connection actions to the intended candidate rather than using the
first generic Connect control on the page.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# People/profile navigation
# ---------------------------------------------------------------------------

PROFILE_HREF_FRAGMENT = "/in/"

VISIBLE_ACTIONS_SELECTOR = "button:visible, a:visible, [role='button']:visible"
ACTION_ANCESTOR_SELECTOR = "xpath=.."

PERSON_ARIA_LABEL_PREFIX = "View profile for"

EMPLOYEE_PROFILE_INFO_SELECTOR = "div.org-people-profile-card__profile-info"
ENTITY_LOCKUP_TITLE_SELECTOR = "div.artdeco-entity-lockup__title"
ENTITY_LOCKUP_SUBTITLE_SELECTOR = "div.artdeco-entity-lockup__subtitle"
ENTITY_LOCKUP_CAPTION_SELECTOR = "div.artdeco-entity-lockup__caption"
ENTITY_LOCKUP_IMAGE_SELECTOR = "div.artdeco-entity-lockup__image"

PEOPLE_SEARCH_MARKER = "Search employees by title"


def company_people_link_selector(company_slug: str) -> str:
    """Return the company-specific People tab anchor selector."""
    return f"a[href*='/company/{company_slug}/people']"


# ---------------------------------------------------------------------------
# Profile connection controls
# ---------------------------------------------------------------------------

# Important:
# This selector intentionally identifies possible Connect controls only.
# connect.py MUST scope the result to the intended candidate before clicking.
# Covers both button and anchor renderings; generated classes are never used.
DIRECT_CONNECT_SELECTOR = (
    "a[aria-label*='to connect']:visible, "
    "button[aria-label*='Connect']:visible, "
    "a[aria-label*='Connect']:visible, "
    "button:has-text('Connect'):visible, "
    "a:has-text('Connect'):visible"
)

MORE_ACTIONS_SELECTOR = (
    "button[aria-label='More actions']:visible, "
    "button[aria-label*='More']:visible, "
    "[role='button'][aria-label*='More']:visible"
)

CONNECT_MENU_ITEM_SELECTOR = (
    "div[role='menuitem']:has-text('Connect'):visible, "
    "button[role='menuitem']:has-text('Connect'):visible, "
    "div[role='menuitemradio']:has-text('Connect'):visible, "
    "[role='menuitem']:has-text('Connect'):visible"
)


# ---------------------------------------------------------------------------
# Invitation modal controls
# ---------------------------------------------------------------------------

SEND_WITHOUT_NOTE_SELECTOR = (
    "button:has-text('Send without a note'):visible, "
    "button[aria-label*='Send without a note']:visible"
)

SEND_BUTTON_SELECTOR = (
    "button[aria-label*='Send']:visible, "
    "button:has-text('Send'):visible"
)


# ---------------------------------------------------------------------------
# People-card filtering
# ---------------------------------------------------------------------------

IGNORED_ANCESTOR_MARKERS = (
    "feed",
    "comment",
    "modal",
    "image-viewer",
    "nav",
    "upsell",
)

COMPANY_PEOPLE_PATH_RE = r"/company/[^/]+/people"