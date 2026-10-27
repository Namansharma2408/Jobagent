"""Permitted public encyclopedic facts: Wikipedia and Wikidata pages.

Two *permitted* public sources are used here:

``en.wikipedia.org``
    Article pages and **category pages**.  ``robots.txt`` allows
    ``/wiki/`` (it only disallows ``/w/``, ``/api/`` and the
    ``/wiki/Special:`` namespace), so an article or a category listing
    may be retrieved.  The article carries the employer's website, its
    headquarters and, often, its employee count; a category listing
    enumerates the companies of an industry and a country.

``www.wikidata.org``
    Item pages (``/wiki/Q123``).  The same ``robots.txt`` rules apply:
    the item page is a normal ``/wiki/`` path and is permitted, while
    the ``/wiki/Special:`` namespace (which holds the JSON entity
    endpoints) is **not** and is never fetched.

Everything in this module is a pure function over an HTML document: it
reads what the page states and nothing else.  A property that the page
does not state stays empty - it is never inferred.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable
from urllib.parse import unquote, urljoin

from apps.leadgen.sources.web_toolkit import utcnow


#: The Wikidata property that states the number of employees.
PROPERTY_EMPLOYEES = "P1128"

#: The Wikidata property that states the official website.
PROPERTY_WEBSITE = "P856"

#: The Wikidata property that states the country.
PROPERTY_COUNTRY = "P17"

#: The Wikidata property that states the industry.
PROPERTY_INDUSTRY = "P452"

#: The Wikidata property that states the point in time of a statement.
PROPERTY_POINT_IN_TIME = "P585"

#: The Wikidata property that states the inception date.
PROPERTY_INCEPTION = "P571"

#: The regex that finds the Wikidata item of an article.
_WIKIDATA_ITEM_RE = re.compile(
    r"wikidata\.org/wiki/(?:Special:EntityPage/)?(Q\d+)", re.IGNORECASE
)


@dataclass
class WikidataFacts:
    """What a Wikidata item page states about an organisation."""

    item_id: str = ""
    employees: int | None = None
    employees_observed_at: str = ""
    website: str = ""
    country: str = ""
    country_code: str = ""
    industry: str = ""
    inception: str = ""
    source_url: str = ""
    observed_at: datetime | None = field(default_factory=utcnow)
    raw: dict = field(default_factory=dict)

    @property
    def has_size(self) -> bool:
        return self.employees is not None


def wikidata_item_id(html: str) -> str:
    """The Wikidata item of a Wikipedia article ("" when there is none).

    The article links its own item; reading that link is not a request
    to the item host.
    """
    if not html:
        return ""
    match = _WIKIDATA_ITEM_RE.search(html)
    return match.group(1) if match else ""


def _soup(html: str):
    try:
        from bs4 import BeautifulSoup
    except ImportError:  # pragma: no cover - dependency check
        return None
    return BeautifulSoup(html, "html.parser")


def _statement_groups(html: str) -> dict[str, list]:
    """The statements of an item page, grouped by property id.

    Each property maps to a list of statements; a statement is a dict
    with the value, the link and the qualifiers.
    """
    soup = _soup(html)
    if soup is None:
        return {}
    groups: dict[str, list] = {}
    for group in soup.select("div.wikibase-statementgroupview[data-property-id]"):
        property_id = (group.get("data-property-id") or "").strip()
        if not property_id:
            continue
        statements = []
        for statement in group.select("div.wikibase-statementview"):
            main = statement.select_one("div.wikibase-statementview-mainsnak")
            if main is None:
                continue
            value_node = main.select_one("div.wikibase-snakview-value")
            value = " ".join(value_node.get_text(" ", strip=True).split()) if value_node else ""
            link_node = main.select_one("a[href]")
            href = link_node.get("href") if link_node else ""
            qualifiers: dict[str, str] = {}
            qualifier_box = statement.select_one(
                "div.wikibase-statementview-qualifiers"
            )
            if qualifier_box is not None:
                for qualifier in qualifier_box.select("div.wikibase-snakview"):
                    label_node = qualifier.select_one(
                        "div.wikibase-snakview-property a"
                    )
                    qualifier_value = qualifier.select_one(
                        "div.wikibase-snakview-value"
                    )
                    if label_node is None or qualifier_value is None:
                        continue
                    qualifiers[label_node.get_text(" ", strip=True)] = " ".join(
                        qualifier_value.get_text(" ", strip=True).split()
                    )
            statements.append(
                {"value": value, "href": href or "", "qualifiers": qualifiers}
            )
        if statements:
            groups.setdefault(property_id, []).extend(statements)
    return groups


def _to_int(text: str) -> int | None:
    cleaned = re.sub(r"[^\d]", "", text or "")
    if not cleaned:
        return None
    try:
        return int(cleaned)
    except ValueError:  # pragma: no cover - defensive
        return None


def parse_wikidata_item(html: str, *, source_url: str = "") -> WikidataFacts:
    """Read the organisation facts a Wikidata item page states.

    Only the properties the page actually renders are read.  A company
    without an employee statement keeps an **unknown** size: the record
    then goes to the review queue instead of being treated as eligible.
    """
    facts = WikidataFacts(source_url=source_url, observed_at=utcnow())
    if not html:
        return facts
    groups = _statement_groups(html)
    facts.raw = {"properties": sorted(groups)}

    employees = groups.get(PROPERTY_EMPLOYEES) or []
    for statement in employees:
        value = _to_int(statement.get("value", ""))
        if value is None or value <= 0:
            continue
        facts.employees = value
        qualifier = statement.get("qualifiers", {}).get("point in time", "")
        facts.employees_observed_at = qualifier
        break

    websites = groups.get(PROPERTY_WEBSITE) or []
    for statement in websites:
        href = statement.get("href", "")
        if href:
            facts.website = href if "://" in href else f"https:{href}"
            break

    countries = groups.get(PROPERTY_COUNTRY) or []
    for statement in countries:
        label = statement.get("value", "")
        if label:
            facts.country = label
            facts.country_code = _country_code(statement.get("href", ""))
            break

    industries = groups.get(PROPERTY_INDUSTRY) or []
    for statement in industries:
        label = statement.get("value", "")
        if label:
            facts.industry = label
            break

    inception = groups.get(PROPERTY_INCEPTION) or []
    for statement in inception:
        label = statement.get("value", "")
        if label:
            facts.inception = label
            break
    return facts


def _country_code(href: str) -> str:
    """The ISO country code a Wikidata country link carries ("" if none)."""
    if not href:
        return ""
    match = re.search(r"/wiki/(Q\d+)", href)
    return match.group(1) if match else ""


#: The namespaces that never hold an article of the listing.
_NON_ARTICLE_NAMESPACES: frozenset[str] = frozenset(
    {
        "wikipedia",
        "portal",
        "help",
        "template",
        "file",
        "image",
        "mediawiki",
        "talk",
        "user",
        "draft",
        "module",
        "book",
        "timedtext",
        "category",
        "commons",
        "wikt",
        "wikiquote",
        "wikisource",
        "wiktionary",
        "wikinews",
        "special",
    }
)


def _category_links(html: str, base_url: str, *, subcategories: bool) -> list[tuple[str, str]]:
    """The (title, url) pairs a category page lists.

    ``subcategories`` selects the country/industry sub-listings; with
    ``False`` the direct members of the category are returned.  A link
    into another namespace (a help page, a template, a wiki article) is
    never a member.
    """
    soup = _soup(html)
    if soup is None:
        return []
    selector = "#mw-subcategories" if subcategories else "#mw-pages"
    box = soup.select_one(selector)
    if box is None:
        return []
    links: list[tuple[str, str]] = []
    seen: set[str] = set()
    for anchor in box.select("a[href]"):
        href = anchor.get("href", "")
        if not href.startswith("/wiki/"):
            continue
        title = unquote(href[len("/wiki/") :]).replace("_", " ").strip()
        if not title:
            continue
        namespace = title.split(":", 1)[0].lower() if ":" in title else ""
        if namespace and namespace in _NON_ARTICLE_NAMESPACES:
            if not (subcategories and namespace == "category"):
                continue
        if subcategories and namespace != "category":
            continue
        url = urljoin(base_url, href)
        if url in seen:
            continue
        seen.add(url)
        label = " ".join(anchor.get_text(" ", strip=True).split())
        links.append((label or title, url))
    return links


def parse_category_subcategories(html: str, *, base_url: str = "") -> list[tuple[str, str]]:
    """The sub-listings of a category page (the countries of an industry)."""
    return _category_links(html, base_url, subcategories=True)


def parse_category_members(html: str, *, base_url: str = "") -> list[tuple[str, str]]:
    """The direct members of a category page (the companies of a country)."""
    return _category_links(html, base_url, subcategories=False)


def normalize_category(name: str) -> str:
    """The canonical ``Category:<Name>`` form of a category name."""
    raw = (name or "").strip()
    if not raw:
        return ""
    if raw.startswith("Category:"):
        raw = raw[len("Category:") :]
    return "Category:" + raw.replace(" ", "_")


def category_url(base_url: str, name: str) -> str:
    """The URL of a category page.

    The colon of the ``Category:`` namespace stays in the path (it is a
    legal path character); it is never turned into a URL scheme.
    """
    root = base_url if base_url.endswith("/") else f"{base_url}/"
    return f"{root}{normalize_category(name)}"


def article_url(base_url: str, title: str) -> str:
    """The URL of an article page."""
    root = base_url if base_url.endswith("/") else f"{base_url}/"
    return f"{root}{title.replace(' ', '_')}"


def unique_pairs(pairs: Iterable[tuple[str, str]]) -> list[tuple[str, str]]:
    """De-duplicate (title, url) pairs, keeping the first occurrence."""
    seen: set[str] = set()
    result: list[tuple[str, str]] = []
    for title, url in pairs:
        if url in seen:
            continue
        seen.add(url)
        result.append((title, url))
    return result
