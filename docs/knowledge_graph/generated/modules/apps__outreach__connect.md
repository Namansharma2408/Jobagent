---
kind: source-module
source_path: apps/outreach/connect.py
generated: true
status: indexed
evidence_type: static_analysis
subsystem: outreach
language: python
extraction: exact
sha256: 40188ee8b71b8bf58b71795accf301baa56a903059b96b2e101ae02345aa4224
---

# apps/outreach/connect.py

> Profile connection-state detection and Connect action. Principles: - Only act on unambiguous visible UI state. - Never click Follow/Message/Subscribe/More-subitems blindly. - Connection requests are sent WITHOUT a note by default. - Any ambiguity -> UNKNOWN, no action.

Generated structural note. Source file is authoritative: `apps/outreach/connect.py` (sha256 `40188ee8b71b8bf5…`).

## Metadata

| Property | Value |
| --- | --- |
| Repository path | `apps/outreach/connect.py` |
| Subsystem | `outreach` |
| Language | `python` |
| Extraction | `exact` |
| Role | `module` |
| Source size | 51288 bytes |
| Source sha256 | `40188ee8b71b8bf58b71795accf301baa56a903059b96b2e101ae02345aa4224` |

## Entry points

- `ConnectionState` (public_class, line 37)
- `ConnectionStateDetail` (public_class, line 63) — via `dataclass(frozen=True)`
- `is_actionable_state` (public_function, line 71)
- `ConnectOutcome` (public_class, line 81) — via `dataclass`
- `detect_connection_state_detail` (public_function, line 174)
- `detect_connection_state` (public_function, line 299)
- `collect_profile_action_diagnostics` (public_function, line 335)
- `extract_vanity_name` (public_function, line 506)
- `extract_vanity_from_invite_href` (public_function, line 535)
- `build_custom_invite_url` (public_function, line 552)
- `resolve_target_invite_url` (public_function, line 626)
- `send_connection_request` (public_function, line 1288)
- `verify_profile_target` (public_function, line 1469)

## Classes

- `ConnectionState` (line 37) — inherits str, Enum — Normalized LinkedIn relationship states (categorical, read-only). Only NOT_CONNECTED is potentially actionable. Every other state -- including UNKNOWN -- is non-actionable. UNKNOWN must never be conv…
- `ConnectionStateDetail` (line 63) — Normalized state + deterministic evidence for diagnostics.
- `ConnectOutcome` (line 81)

## Functions

- `is_actionable_state(state: ConnectionState | str | None)` (line 71) — Return True only for NOT_CONNECTED (potentially actionable).
- `_visible_profile_action_texts(page, profile_name: str)` (line 87) — Read action labels only from the target profile's visible card.
- `_has_connected(texts: list[str])` (line 139)
- `_has_pending(texts: list[str])` (line 143)
- `_has_connect_action(texts: list[str])` (line 157)
- `_has_message(texts: list[str])` (line 166)
- `_has_follow(texts: list[str])` (line 170)
- `detect_connection_state_detail(page, *, expected_url: str='', expected_name: str='')` (line 174) — Read-only classification of the profile's connection state. Precedence (deterministic): 1. protection/challenge -> raise (existing handling) 2. CONNECTED (explicit "Connected" state) 3. PENDING (expl…
- `detect_connection_state(page, *, expected_url: str='', expected_name: str='')` (line 299) — Classify the profile's connection state from the visible UI. Read-only: inspects visible action labels only, never clicks. Preserved signature (page-only calls still work); optional expected_url/expe…
- `_normalise_text(value: str | None)` (line 311)
- `_safe_attr(control, name: str)` (line 315) — Best-effort attribute read across Playwright and test fakes.
- `_safe_inner_text(control, limit: int=80)` (line 327)
- `collect_profile_action_diagnostics(page, profile_name: str, profile_url: str='')` (line 335) — Read-only target-scoped diagnostics for the profile action area. Never clicks, never navigates, never sends. Inspects only: - current/target URLs, title, normalized name - visible action controls (te…
- `extract_vanity_name(profile_url: str)` (line 506) — Return the /in/<slug> vanity name from a LinkedIn profile URL.
- `extract_vanity_from_invite_href(href: str)` (line 535) — Return the vanityName query value from a custom-invite href.
- `build_custom_invite_url(vanity_name: str)` (line 552) — Return the target-specific preload custom-invite URL.
- `_invite_link_matches_target(href_vanity: str, aria_label: str, profile_name: str, expected_vanity: str='')` (line 560) — True only when an invite link's vanity/name belongs to the target.
- `_find_target_invite_vanity(page, profile_name: str, expected_vanity: str='')` (line 585) — Find the target's vanityName from its own custom-invite link. Scans only href-based invite anchors (no CSS-class dependency) and returns a vanity only when it belongs to the intended target. Links be…
- `resolve_target_invite_url(page, profile_name: str, profile_url: str='')` (line 626) — Resolve the target-specific custom-invite URL, or "" if not resolvable. The vanity comes from the target's canonical profile URL (explicit profile_url, else the current page URL). A page-level invite…
- `_connect_control_matches_target(control, profile_name: str)` (line 658) — Return True only when a visible Connect control belongs to target.
- `_find_target_more_actions(page, profile_name: str)` (line 720) — Find the More-actions control belonging to the target profile.
- `_find_target_more_via_labeled_sibling(page, profile_name: str)` (line 778) — Sibling-container fallback for the target's More button (no click). Live evidence (Niv Yahel / Ellie S.): the profile-header More button is a bare `More` text button with no aria-label, so the aria-b…
- `_find_connect_entry(page, profile_name: str)` (line 850) — Legacy Connect-action lookup (state discovery only, NOT the send path). The send path uses the target-specific preload custom-invite URL and must never click a Connect control. This helper is retaine…
- `_close_action_menu(page)` (line 920) — Return the More menu to a known closed state. Best-effort only: Escape dismisses an open menu and is a no-op when no menu is open. Never raises.
- `_probe_invite_page_for_connect(page, profile_name: str, diagnostics_out: dict | None=None)` (line 954) — Read-only invite-page probe: "connectable", "not_connectable" or "unknown". Used ONLY by the action-scoped resolver when the profile surface shows Message/Follow but no direct Connect and the target…
- `_resolve_connection_state_for_action(page, profile_name: str, diagnostics_out: dict | None=None)` (line 1065) — Action-scoped state resolution (may click target More only). Read-only detector `detect_connection_state_detail` never opens the More menu, so `Message + Follow + More -> Connect` would be misclassif…
- `_send_without_note(page)` (line 1264) — Handle the invitation modal: prefer 'Send without a note'.
- `send_connection_request(page, *, profile_name: str, profile_url: str='', dry_run: bool=True, send_without_note: bool=True)` (line 1288) — Send a no-note connection request via the target-specific invite URL. Flow (safety-preserving): - Resolve action-scoped state; only NOT_CONNECTED is actionable. - Resolve the target-specific /preload…
- `verify_profile_target(page, *, expected_url: str, expected_name: str='')` (line 1469) — True when the open profile matches the intended target.

## Imports (first-party)

- [[apps__core__logging|apps/core/logging.py]] — evidence: `static_import`
- [[apps__outreach__people_parser|apps/outreach/people_parser.py]] — evidence: `static_import`
- [[apps__outreach__people_selectors|apps/outreach/people_selectors.py]] — evidence: `static_import`
- [[apps__pacing__linkedin|apps/pacing/linkedin.py]] — evidence: `static_import`

## Dependents

- [[apps__outreach__people_workflow|apps/outreach/people_workflow.py]] — evidence: `static_import`
- [[tests__test_people_connect_invite_url|tests/test_people_connect_invite_url.py]] — evidence: `static_import`
- [[tests__test_people_connect_more_menu|tests/test_people_connect_more_menu.py]] — evidence: `static_import`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `static_import`
- [[tests__test_people_connection_diagnostics|tests/test_people_connection_diagnostics.py]] — evidence: `static_import`

## Related tests

- [[tests__test_people_connect_invite_url|tests/test_people_connect_invite_url.py]] — evidence: `test_reference`
- [[tests__test_people_connect_more_menu|tests/test_people_connect_more_menu.py]] — evidence: `test_reference`
- [[tests__test_people_connect_safety|tests/test_people_connect_safety.py]] — evidence: `test_reference`
- [[tests__test_people_connection_diagnostics|tests/test_people_connection_diagnostics.py]] — evidence: `test_reference`

## Configuration referenced

- None detected statically.

## Architecture notes

- Subsystem: [[docs/knowledge_graph/systems/Applications]]
- [[docs/knowledge_graph/SYSTEM_MAP]]
- [[docs/knowledge_graph/ARCHITECTURE]]

## Extraction limitations

Static analysis only. Import edges prove a module reference, not that a symbol is executed at runtime. Decorated, injected and dynamically dispatched call sites are not resolved.

