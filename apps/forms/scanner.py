from __future__ import annotations

import hashlib
import time
from collections import defaultdict
from typing import Iterable
from apps.core.logging import get_logger
logger = get_logger(__name__)

from playwright.sync_api import Frame, Locator, Page

# ---------------------------------------------------------------------------
# Frame classification (Phase 1: Greenhouse iframe application forms).
#
# Application forms are sometimes embedded in a same-embed-origin iframe
# (e.g. job-boards.greenhouse.io inside a customer career page) while
# CAPTCHA/challenge widgets live in their own frames. These must never be
# confused: challenge frames are recorded, never treated as form sources.
# ---------------------------------------------------------------------------

CHALLENGE_FRAME_PATTERNS = (
    "hcaptcha",
    "recaptcha",
    "arkose",
    "datadome",
    "kasada",
    "perimeterx",
    "cloudflare-challenge",
    "challenge-platform",
    "funcaptcha",
)


def classify_frame_url(url: str) -> str:
    """Classify a frame URL as 'challenge' | 'empty' | 'candidate'.

    Pure string function — trivially unit-testable without a browser.
    """
    lowered = (url or "").lower()
    if not lowered or lowered == "about:blank":
        return "empty"
    for pattern in CHALLENGE_FRAME_PATTERNS:
        if pattern in lowered:
            return "challenge"
    return "candidate"

from .models import (
    FieldKind,
    FormField,
    FormOption,
    FormSnapshot,
    LocatorSpec,
)
from .normalizer import canonicalize, clean_text, normalize
from apps.applications.timing import TimingContext, create_timing_context
from apps.applications.intelligence.adaptive_hints import ScannerHints


SKIP_INPUT_TYPES = {
    "hidden",
    "submit",
    "button",
    "reset",
    "image",
}


# ================================================================
# BULK DOM EXTRACTION (Phase 8B)
#
# Browser collects raw DOM facts in ONE page.evaluate call.
# Python performs normalization/classification/business rules.
# Never return actual field values — only presence/length.
# ================================================================

BULK_EXTRACT_JS = """(dialogRoot) => {
  const clean = (s) => (s || "").replace(/\\s+/g, " ").trim();
  const bounded = (s, n) => clean(s).slice(0, n);

  const isVisible = (el) => {
    if (el.hidden) return false;
    try {
      const style = window.getComputedStyle(el);
      if (!style) return true;
      if (style.display === "none") return false;
      if (style.visibility === "hidden") return false;
    } catch (e) { /* fall through to rect check */ }
    try {
      const rects = el.getClientRects();
      if (rects && rects.length > 0) return true;
      const rect = el.getBoundingClientRect();
      if (rect && (rect.width > 0 || rect.height > 0)) return true;
    } catch (e) { return true; }
    return false;
  };

  const labelFor = new Map();
  document.querySelectorAll("label[for]").forEach((lab) => {
    const target = lab.getAttribute("for");
    if (target && !labelFor.has(target)) {
      labelFor.set(target, clean(lab.innerText || lab.textContent || ""));
    }
  });

  const fieldsetLegend = new Map();
  document.querySelectorAll("fieldset").forEach((fs) => {
    const legend = fs.querySelector("legend");
    if (legend) {
      fieldsetLegend.set(fs, clean(legend.innerText || legend.textContent || ""));
    }
  });

  const closest = (el, sel) => {
    try { return el.closest(sel); } catch (e) { return null; }
  };

  // querySelectorAll does not cross open shadow roots. Playwright's
  // locator API does, so LinkedIn's dialog can be visible to
  // get_open_dialog() while a document-only query misses it here.
  const queryDeep = (root, selector) => {
    const found = [];
    const visited = new Set();
    const walk = (node) => {
      if (!node || visited.has(node)) return;
      visited.add(node);
      try { found.push(...node.querySelectorAll(selector)); } catch (e) {}
      let descendants = [];
      try { descendants = node.querySelectorAll("*"); } catch (e) {}
      descendants.forEach((el) => {
        if (el.shadowRoot) walk(el.shadowRoot);
      });
    };
    walk(root);
    return found;
  };

  const seen = new Set();
  const controls = [];
  const selector = "input,textarea,select,[role='combobox'],[role='spinbutton'],[role='checkbox'],[role='radio']";
  // Phase 3 item 19: scope to the active Easy Apply dialog so job-page
  // controls (search, alerts, JD inputs) are never scanned as
  // application fields. LinkedIn puts the active modal last.
  let scopeRoot = dialogRoot || document;
  let scoped = Boolean(dialogRoot);
  if (!dialogRoot) {
    try {
      const dialogs = queryDeep(document, 'dialog[open],dialog[data-testid="dialog"],[role="dialog"],[aria-modal="true"],.jobs-easy-apply-modal,.jobs-easy-apply-content');
      const visibleDialogs = dialogs.filter((d) => {
        try { return !!(d.offsetWidth || d.offsetHeight || (d.getClientRects && d.getClientRects().length)); }
        catch (e) { return false; }
      });
      if (visibleDialogs.length > 0) {
        scopeRoot = visibleDialogs[visibleDialogs.length - 1];
        scoped = true;
      }
    } catch (e) { scopeRoot = document; scoped = false; }
  }
  queryDeep(scopeRoot, selector).forEach((el) => {
    if (seen.has(el)) return;
    seen.add(el);
    controls.push(el);
  });

  const rows = controls.map((el, domIndex) => {
    const tag = (el.tagName || "").toLowerCase();
    const inputType = ((el.getAttribute("type") || (tag === "input" ? "text" : "")) || "").toLowerCase();
    const id = el.getAttribute("id") || "";
    const name = el.getAttribute("name") || "";
    const role = (el.getAttribute("role") || "").toLowerCase();
    const ariaLabel = el.getAttribute("aria-label") || "";
    const labelledbyIds = (el.getAttribute("aria-labelledby") || "").split(/\\s+/).filter(Boolean);
    const labelledbyText = labelledbyIds
      .map((ref) => {
        const node = document.getElementById(ref);
        return node ? clean(node.innerText || node.textContent || "") : "";
      })
      .filter(Boolean)
      .join(" ");
    const placeholder = el.getAttribute("placeholder") || "";
    const autocomplete = el.getAttribute("autocomplete") || "";
    const className = (el.getAttribute("class") || "").slice(0, 200);

    const labelForText = (id && labelFor.get(id)) || "";
    let ancestorLabelText = "";
    const ancestorLabel = closest(el, "label");
    if (ancestorLabel) ancestorLabelText = clean(ancestorLabel.innerText || ancestorLabel.textContent || "");
    const fieldset = closest(el, "fieldset");
    const legendText = (fieldset && fieldsetLegend.get(fieldset)) || "";
    let groupLabelledbyText = "";
    const group = closest(el, "[role='radiogroup'],[role='group']");
    if (group) {
      const gIds = (group.getAttribute("aria-labelledby") || "").split(/\\s+/).filter(Boolean);
      groupLabelledbyText = gIds
        .map((ref) => {
          const node = document.getElementById(ref);
          return node ? clean(node.innerText || node.textContent || "") : "";
        })
        .filter(Boolean)
        .join(" ");
    }

    let containerText = "";
    // Phase 3 item 20: NEVER fall back to a bare `div` ancestor — that
    // grabbed up to 700 chars of job-description text as field context,
    // which then leaked into resolution (e.g. GPA in JD -> cgpa).
    const container = closest(el, "[data-test-form-element],.fb-dash-form-element,.form-element,.field");
    if (container) containerText = bounded(container.innerText || container.textContent || "", 200);
    let fieldsetText = "";
    if (fieldset) fieldsetText = bounded(fieldset.innerText || fieldset.textContent || "", 200);

    let disabled = !!el.disabled;
    if (!disabled && fieldset && fieldset.disabled) disabled = true;
    const readonly = el.hasAttribute("readonly");

    let checked = false;
    try { checked = !!el.checked; } catch (e) { checked = false; }
    let valuePresent = false;
    let valueLength = 0;
    try {
      if (tag === "select") {
        const sel = el.selectedOptions && el.selectedOptions.length > 0
          ? el.selectedOptions[0] : el.options && el.options[el.selectedIndex];
        const v = sel ? (sel.value || sel.text || "") : "";
        valuePresent = v.trim().length > 0;
        valueLength = Math.min(v.length, 500);
      } else if (inputType === "checkbox" || inputType === "radio") {
        valuePresent = checked;
        valueLength = checked ? 1 : 0;
      } else if (inputType === "file") {
        const n = (el.files && el.files.length) || 0;
        valuePresent = n > 0;
        valueLength = n;
      } else {
        const v = "value" in el ? String(el.value ?? "") : "";
        valuePresent = v.length > 0;
        valueLength = Math.min(v.length, 500);
      }
    } catch (e) { valuePresent = false; valueLength = 0; }

    const options = [];
    if (tag === "select") {
      const opts = el.options || [];
      const currentValue = "value" in el ? String(el.value ?? "") : "";
      for (let i = 0; i < Math.min(opts.length, 300); i++) {
        const opt = opts[i];
        options.push({
          text: clean(opt.text || opt.label || ""),
          value: opt.value || "",
          disabled: !!opt.disabled,
          selected: !!opt.selected || (opt.value || "") === currentValue,
        });
      }
    }

    let radioGroupKey = "";
    if (inputType === "radio" || role === "radio") {
      if (name) {
        radioGroupKey = "name:" + name;
      } else {
        const fsId = (fieldset && fieldset.getAttribute("id")) || "";
        radioGroupKey = "group:" + (fsId || clean(legendText).toLowerCase().replace(/[^a-z0-9]+/g, "_").slice(0, 60));
      }
    }

    let radioOptionLabel = "";
    if (inputType === "radio" || role === "radio") {
      radioOptionLabel = labelForText || ancestorLabelText
        || (el.value && inputType === "radio" ? "" : "")
        || el.value || "";
    }

    return {
      dom_index: domIndex,
      tag_name: tag,
      input_type: inputType,
      // Raw type attribute ("" when absent). Locator specs must only
      // pin [type='...'] when the attribute really exists — inputs
      // without a type attribute default to text but do NOT match
      // [type='text'] in CSS.
      type_attr: (el.getAttribute && el.getAttribute("type")) || "",
      id: id,
      name: name,
      value_attr: (el.getAttribute("value") || "").slice(0, 300),
      class_name: className,
      role: role,
      aria_label: ariaLabel.slice(0, 300),
      aria_labelledby: labelledbyIds.join(" "),
      aria_labelledby_text: labelledbyText.slice(0, 500),
      placeholder: placeholder.slice(0, 300),
      required: el.required === true,
      aria_required: (el.getAttribute("aria-required") || "").toLowerCase(),
      data_required: (el.getAttribute("data-required") || "").toLowerCase(),
      disabled: disabled,
      readonly: readonly,
      visible: isVisible(el),
      enabled: !disabled,
      checked: checked,
      value_present: valuePresent,
      value_length: valueLength,
      autocomplete: autocomplete.slice(0, 100),
      accept: (el.getAttribute && el.getAttribute("accept")) || "",
      label_for_text: labelForText.slice(0, 500),
      ancestor_label_text: ancestorLabelText.slice(0, 500),
      legend_text: legendText.slice(0, 500),
      group_labelledby_text: groupLabelledbyText.slice(0, 500),
      container_text: containerText,
      fieldset_text: fieldsetText,
      options: options,
      radio_group_key: radioGroupKey,
      radio_option_label: String(radioOptionLabel || "").slice(0, 300),
      group_required: !!(group && (
        group.required === true
        || (group.getAttribute("aria-required") || "").toLowerCase() === "true"
        || (group.getAttribute("data-required") || "").toLowerCase() === "true"
      )),
      container_required: !!(container && (
        container.required === true
        || (container.getAttribute("aria-required") || "").toLowerCase() === "true"
        || (container.getAttribute("data-required") || "").toLowerCase() === "true"
      )),
      in_dialog: scoped,
    };
  });
  return { scoped: scoped, controls: rows };
}"""

LIGHTWEIGHT_SIGNATURE_JS = """(dialogRoot) => {
  const queryDeep = (root, selector) => {
    const found = [];
    const visited = new Set();
    const walk = (node) => {
      if (!node || visited.has(node)) return;
      visited.add(node);
      try { found.push(...node.querySelectorAll(selector)); } catch (e) {}
      let descendants = [];
      try { descendants = node.querySelectorAll("*"); } catch (e) {}
      descendants.forEach((el) => { if (el.shadowRoot) walk(el.shadowRoot); });
    };
    walk(root);
    return found;
  };
  const parts = [];
  const seen = new Set();
  let scopeRoot = dialogRoot || document;
  if (!dialogRoot) try {
    const dialogs = queryDeep(document, 'dialog[open],dialog[data-testid="dialog"],[role="dialog"],[aria-modal="true"],.jobs-easy-apply-modal,.jobs-easy-apply-content');
    const visibleDialogs = dialogs.filter((d) => {
      try { return !!(d.offsetWidth || d.offsetHeight || (d.getClientRects && d.getClientRects().length)); }
      catch (e) { return false; }
    });
    if (visibleDialogs.length > 0) scopeRoot = visibleDialogs[visibleDialogs.length - 1];
  } catch (e) { scopeRoot = document; }
  queryDeep(scopeRoot, "input,textarea,select,[role='combobox'],[role='spinbutton'],[role='checkbox'],[role='radio']").forEach((el) => {
    if (seen.has(el)) return;
    seen.add(el);
    const tag = (el.tagName || "").toLowerCase();
    const type = ((el.getAttribute("type") || "") || "").toLowerCase();
    const name = el.getAttribute("name") || "";
    const id = el.getAttribute("id") || "";
    const role = (el.getAttribute("role") || "").toLowerCase();
    const req = (el.required ? "1" : "0")
      + ((el.getAttribute("aria-required") || "").toLowerCase() === "true" ? "1" : "0");
    let vis = "1";
    try {
      const style = window.getComputedStyle(el);
      if (el.hidden || (style && (style.display === "none" || style.visibility === "hidden"))) vis = "0";
      else if (el.getClientRects && el.getClientRects().length === 0) {
        const r = el.getBoundingClientRect();
        if (r && r.width === 0 && r.height === 0) vis = "0";
      }
    } catch (e) { vis = "1"; }
    const dis = el.disabled ? "1" : "0";
    let chk = "0";
    try { chk = el.checked ? "1" : "0"; } catch (e) { chk = "0"; }
    let optCount = "0";
    try { optCount = String((el.options && el.options.length) || 0); } catch (e) { optCount = "0"; }
    parts.push([tag, type, name, id, role, req, vis, dis, chk, optCount].join("|"));
  });
  const joined = parts.join("||");
  let hash = 5381;
  for (let i = 0; i < joined.length; i++) {
    hash = ((hash << 5) + hash + joined.charCodeAt(i)) | 0;
  }
  return parts.length + ":" + (hash >>> 0).toString(16);
}"""


def _safe_attr(locator: Locator, name: str) -> str:
    try:
        return clean_text(
            locator.get_attribute(name) or ""
        )
    except Exception:
        return ""


def _is_visible(locator: Locator) -> bool:
    try:
        return locator.is_visible()
    except Exception:
        return False


def _is_enabled(locator: Locator) -> bool:
    try:
        return locator.is_enabled()
    except Exception:
        return False


def _input_type(locator: Locator) -> str:
    return _safe_attr(locator, "type").lower()


def _tag_name(locator: Locator) -> str:
    try:
        return str(
            locator.evaluate(
                "el => el.tagName.toLowerCase()"
            )
        )
    except Exception:
        return ""


def _effective_value(locator: Locator, kind: FieldKind) -> str:
    try:
        if kind == FieldKind.CHECKBOX:
            return "yes" if locator.is_checked() else ""

        if kind == FieldKind.RADIO:
            return (
                _safe_attr(locator, "value")
                if locator.is_checked()
                else ""
            )

        if kind == FieldKind.FILE:
            files = locator.evaluate(
                """
                el => Array.from(el.files || [])
                    .map(file => file.name)
                    .join(', ')
                """
            )
            return clean_text(files or "")

        return clean_text(
            locator.input_value()
        )
    except Exception:
        return ""


def _outer_html(locator: Locator) -> str:
    try:
        return locator.evaluate(
            "el => el.outerHTML"
        )
    except Exception:
        return ""


def _question_from_locator(
    page: Page,
    locator: Locator,
) -> str:
    """Resolve the semantic question for a live control."""

    # 1. Explicit ARIA label.
    aria = _safe_attr(
        locator,
        "aria-label",
    )
    if aria:
        return clean_text(aria)

    # 2. aria-labelledby.
    labelled_by = _safe_attr(
        locator,
        "aria-labelledby",
    )
    if labelled_by:
        parts: list[str] = []
        for ref in labelled_by.split():
            try:
                node = page.locator(
                    f"#{ref}"
                ).first
                if _is_visible(node):
                    try:
                        parts.append(
                            clean_text(
                                node.inner_text()
                            )
                        )
                    except Exception:
                        pass
            except Exception:
                continue
        value = clean_text(
            " ".join(parts)
        )
        if value:
            return value

    # 3. Associated <label for=...>.
    element_id = _safe_attr(
        locator,
        "id",
    )
    if element_id:
        try:
            label = page.locator(
                f"label[for='{element_id}']"
            ).first
            if label.count():
                text = clean_text(
                    label.inner_text()
                )
                if text:
                    return text
        except Exception:
            pass

    # 4. Fieldset legend. This is critical for radio groups.
    try:
        fieldset = locator.locator(
            "xpath=ancestor::fieldset[1]"
        ).first
        if fieldset.count():
            legend = fieldset.locator(
                "legend"
            ).first
            if legend.count():
                text = clean_text(
                    legend.inner_text()
                )
                if text:
                    return text
    except Exception:
        pass

    # 5. Nearest label wrapper.
    try:
        label = locator.locator(
            "xpath=ancestor::label[1]"
        ).first
        if label.count():
            text = clean_text(
                label.inner_text()
            )
            if text:
                return text
    except Exception:
        pass

    # 6. ARIA group / radiogroup.
    try:
        group = locator.locator(
            "xpath=ancestor::*[@role='radiogroup' or @role='group'][1]"
        ).first
        if group.count():
            labelled_by = _safe_attr(
                group,
                "aria-labelledby",
            )
            if labelled_by:
                parts = []
                for ref in labelled_by.split():
                    node = page.locator(
                        f"#{ref}"
                    ).first
                    if node.count():
                        try:
                            parts.append(
                                clean_text(
                                    node.inner_text()
                                )
                            )
                        except Exception:
                            pass
                value = clean_text(
                    " ".join(parts)
                )
                if value:
                    return value
    except Exception:
        pass

    # 7. Placeholder is a useful fallback.
    placeholder = _safe_attr(
        locator,
        "placeholder",
    )
    if placeholder:
        return placeholder

    # 8. Finally use name.
    return _safe_attr(
        locator,
        "name",
    )


def _question_context(
    page: Page,
    locator: Locator,
) -> str:
    # Phase 3 item 20: tight containers only, capped at 200 chars.
    # The old bare-div fallback + 700-char cap bled job-description
    # prose into resolution context.
    try:
        container = locator.locator(
            "xpath=ancestor::*[@data-test-form-element or contains(@class,'field')][1]"
        ).first
        if container.count():
            return clean_text(
                container.inner_text()
            )[:200]
    except Exception:
        pass

    try:
        fieldset = locator.locator(
            "xpath=ancestor::fieldset[1]"
        ).first
        if fieldset.count():
            return clean_text(
                fieldset.inner_text()
            )[:200]
    except Exception:
        pass

    return ""


def _required(
    page: Page,
    locator: Locator,
    question: str,
    context: str,
) -> bool:
    # Direct HTML attributes
    if _safe_attr(locator, "required") != "":
        return True

    if _safe_attr(locator, "aria-required").lower() == "true":
        return True

    if _safe_attr(locator, "data-required").lower() in {
        "true",
        "1",
        "yes",
    }:
        return True

    # Inspect nearby semantic DOM.
    pieces: list[str] = [
        question,
        context,
        _outer_html(locator),
    ]

    try:
        label = locator.locator(
            "xpath=ancestor::label[1]"
        ).first

        if label.count():
            pieces.append(
                clean_text(label.inner_text())
            )
    except Exception:
        pass

    try:
        field_container = locator.locator(
            """
            xpath=ancestor::*[
                @data-test-form-element
                or contains(@class, 'fb-dash-form-element')
                or contains(@class, 'form-element')
                or contains(@class, 'field')
            ][1]
            """
        ).first

        if field_container.count():
            pieces.append(
                clean_text(
                    field_container.inner_text()
                )
            )
            pieces.append(
                _outer_html(field_container)
            )
    except Exception:
        pass

    # Check for asterisk in the question/direct label/tight field
    # container BEFORE normalization (normalize() removes trailing
    # asterisks). Phase 3 item 23: never the outer HTML, where stray
    # asterisks (CSS, SVG paths) forced false required.
    try:
        direct_label = ""
        _label = locator.locator("xpath=ancestor::label[1]").first
        if _label.count():
            direct_label = clean_text(_label.inner_text())
    except Exception:
        direct_label = ""
    try:
        tight_container = ""
        _fc = locator.locator(
            "xpath=ancestor::*[@data-test-form-element"
            " or contains(@class,'fb-dash-form-element')"
            " or contains(@class,'form-element')"
            " or contains(@class,'field')][1]"
        ).first
        if _fc.count():
            tight_container = clean_text(_fc.inner_text())[:200]
    except Exception:
        tight_container = ""
    if "*" in " ".join([question, direct_label, tight_container]):
        return True

    text = normalize(" ".join(pieces))

    if "required" in text:
        return True

    return False


def _kind(locator: Locator) -> FieldKind:
    role = _safe_attr(
        locator,
        "role",
    ).lower()
    input_type = _input_type(locator)
    tag = _tag_name(locator)

    if role == "combobox":
        return FieldKind.COMBOBOX
    if role == "spinbutton":
        return FieldKind.NUMBER
    if role == "radio" or input_type == "radio":
        return FieldKind.RADIO
    if role == "checkbox" or input_type == "checkbox":
        return FieldKind.CHECKBOX
    if tag == "textarea":
        return FieldKind.TEXTAREA
    if tag == "select":
        return FieldKind.SELECT
    if input_type == "email":
        return FieldKind.EMAIL
    if input_type == "tel":
        return FieldKind.PHONE
    if input_type == "number":
        return FieldKind.NUMBER
    # LinkedIn numeric screening inputs are type="text" with an id ending
    # in "numeric". As text they accepted "4.5 LPA" / "2 years", which
    # LinkedIn rejects inline, so the step never advanced.
    if input_type in {"text", ""} and _safe_attr(locator, "id").lower().endswith("numeric"):
        return FieldKind.NUMBER
    if input_type == "date":
        return FieldKind.DATE
    if input_type == "url":
        return FieldKind.URL
    if input_type == "file":
        return FieldKind.FILE
    if input_type in {
        "text",
        "search",
        "password",
        "",
    }:
        return FieldKind.TEXT
    return FieldKind.UNKNOWN


def _css_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("'", "\\'")


def _locator_spec(
    locator: Locator,
    kind: FieldKind,
) -> LocatorSpec | None:
    element_id = _safe_attr(
        locator,
        "id",
    )
    name = _safe_attr(
        locator,
        "name",
    )
    aria = _safe_attr(
        locator,
        "aria-label",
    )
    tag = _tag_name(locator)
    input_type = _input_type(locator)

    # Phase 3 item 22: volatile #ids go stale between scan and fill.
    if element_id and not _volatile_id_pattern().match(element_id):
        return LocatorSpec(
            "css",
            f"#{_css_escape(element_id)}",
        )

    if (
        name
        and kind == FieldKind.RADIO
    ):
        return LocatorSpec(
            "css",
            f"{tag}[name='{_css_escape(name)}']",
        )

    if name:
        if input_type:
            return LocatorSpec(
                "css",
                f"{tag}[name='{_css_escape(name)}'][type='{_css_escape(input_type)}']",
            )
        return LocatorSpec(
            "css",
            f"{tag}[name='{_css_escape(name)}']",
        )

    if aria:
        return LocatorSpec(
            "css",
            f"{tag}[aria-label='{_css_escape(aria)}']",
        )

    return None


def _options_for_select(
    locator: Locator,
) -> list[FormOption]:
    result: list[FormOption] = []

    try:
        options = locator.locator(
            "option"
        )
        for index in range(
            options.count()
        ):
            option = options.nth(index)
            label = clean_text(
                option.inner_text()
            )
            if not label:
                continue
            result.append(
                FormOption(
                    value=_safe_attr(
                        option,
                        "value",
                    ),
                    label=label,
                    selected=(
                        _safe_attr(
                            option,
                            "value",
                        )
                        == _safe_attr(
                            locator,
                            "value",
                        )
                    ),
                )
            )
    except Exception:
        pass

    return result


def _has_page_evaluate(page: Page) -> bool:
    return callable(getattr(page, "evaluate", None))


def _document_scope_extract(page: Page) -> object:
    """Run the bulk extractor over the whole document explicitly.

    Passing ``document.documentElement`` as the scope root disables the
    in-JS "last visible dialog" auto-scope. This is the shared
    document-scope fallback (Phase 2: Lever dialog blindness) used by both
    the production scanner and exploration — one algorithm, not two.
    """
    return page.evaluate(f"({BULK_EXTRACT_JS})(document.documentElement)")


def _parse_bulk_raw(raw: object) -> tuple[list[dict], bool | None]:
    """Split a bulk-extract payload into (items, scoped flag)."""
    scoped: bool | None = None
    if isinstance(raw, dict):
        scoped = bool(raw.get("scoped", False))
        raw = raw.get("controls", [])
    if not isinstance(raw, list):
        return [], scoped
    return [item for item in raw if isinstance(item, dict)], scoped


def _bulk_extract(
    page: Page,
    timing_ctx: TimingContext | None = None,
) -> list[dict] | None:
    """Single browser round-trip returning raw metadata for all controls.

    Returns None when the page does not support evaluate (e.g. test
    fakes) so callers fall back to the legacy per-field path.

    Scope policy (Phase 2): prefer the open application dialog; when the
    dialog-scoped extraction yields zero controls while the dialog exists
    (dialog-blind pages such as Lever modals, where the locator resolves
    to a nested/empty subtree), fall back to an explicit document-scope
    extraction instead of reporting an empty form.
    """
    ctx = timing_ctx
    try:
        import time as _time

        start = _time.monotonic()
        raw = None
        used_document_fallback = False
        try:
            from apps.applications.easy_apply import get_open_dialog

            dialog = get_open_dialog(page)
        except Exception:
            dialog = None
        if dialog is not None:
            try:
                raw = dialog.evaluate(BULK_EXTRACT_JS)
            except Exception:
                # Retain the document-level fallback for nonstandard pages
                # and test doubles that cannot evaluate a Locator.
                raw = None
            items, _scoped = _parse_bulk_raw(raw) if raw is not None else ([], None)
            if not items:
                # Dialog scope is blind (nested/wrong dialog subtree, or a
                # dialog the in-JS heuristics cannot see into). Fall back
                # to the full document rather than an empty form.
                try:
                    raw = _document_scope_extract(page)
                    used_document_fallback = True
                except Exception:
                    pass
        else:
            raw = page.evaluate(BULK_EXTRACT_JS)
        elapsed_ms = int((_time.monotonic() - start) * 1000)
    except Exception:
        return None
    # Phase 3 item 19: BULK_EXTRACT_JS returns {scoped, controls}.
    # Accept a bare list for back-compat (test fakes / old payloads).
    items, scoped = _parse_bulk_raw(raw)
    if raw is not None and not isinstance(raw, (dict, list)):
        return None
    if dialog is not None:
        _bulk_extract.last_scope = (
            "dialog_fallback" if used_document_fallback else "dialog")
    else:
        _bulk_extract.last_scope = "document" if scoped is False else "auto"
    if used_document_fallback:
        try:
            logger.warning(
                "SCANNER_DIALOG_BLIND_FALLBACK "
                "CODE=SCANNER_DIALOG_BLIND_FALLBACK "
                f"controls={len(items)} action='dialog scope empty; "
                "rescanned full document'"
            )
        except Exception:
            pass
        if ctx is not None:
            try:
                ctx.count("scanner.dialog_blind_fallback", 1)
            except Exception:
                pass
    if scoped is False:
    # (scoped/items already parsed above via _parse_bulk_raw.)
        # No dialog found — the scan covered the whole document and
        # may include job-page controls. Log loudly; downstream
        # treats it as low-trust.
        try:
            logger.warning(
                "SCANNER_NO_DIALOG CODE=SCANNER_NO_DIALOG "
                f"controls={len(items)} action='scan fell back to document; "
                "results may include outside-form elements'"
            )
        except Exception:
            pass
    if ctx is not None:
        try:
            ctx.record("scanner.bulk_dom_extract", elapsed_ms)
            ctx.count("bulk_dom_evaluation_count")
            ctx.count("scanner.field_count_total", len(items))
        except Exception:
            pass
    return items


_bulk_extract.last_scope = "unknown"


_FRAME_CONTROL_COUNT_JS = """() => {
  try {
    return document.querySelectorAll(
      "input,textarea,select,[role='combobox'],[role='spinbutton'],"
      + "[role='checkbox'],[role='radio']").length;
  } catch (e) { return -1; }
}"""


def count_frame_controls(frame: Frame) -> int:
    """Bounded control count for one frame (-1 when inaccessible)."""
    try:
        value = frame.evaluate(_FRAME_CONTROL_COUNT_JS)
        return int(value) if isinstance(value, (int, float)) else -1
    except Exception:
        return -1


def frame_provenance(frame: Frame) -> dict[str, str]:
    """Origin/host/name provenance for diagnostics (no content)."""
    try:
        url = frame.url or ""
    except Exception:
        url = ""
    try:
        name = frame.name or ""
    except Exception:
        name = ""
    host = ""
    try:
        from urllib.parse import urlparse as _urlparse
        host = _urlparse(url).hostname or ""
    except Exception:
        host = ""
    return {"url": url[:500], "host": host[:200], "name": name[:120]}


def find_application_frame(page: Page) -> Frame | None:
    """Return the richest non-challenge frame, or None.

    Challenge/CAPTCHA frames (hcaptcha/recaptcha/...) are excluded by
    URL classification and can never be selected. Main-page forms are
    NOT handled here — this is only for iframe-hosted application forms
    (Phase 1: Greenhouse ``job-boards.greenhouse.io`` embeds).
    """
    try:
        frames = page.frames
    except Exception:
        return None
    best: Frame | None = None
    best_count = 0
    for frame in frames:
        try:
            if frame == page.main_frame:
                continue
        except Exception:
            pass
        try:
            url = frame.url or ""
        except Exception:
            continue
        if classify_frame_url(url) != "candidate":
            continue
        count = count_frame_controls(frame)
        if count > best_count:
            best, best_count = frame, count
    return best


def scan_frame(
    frame: Frame,
    timing_ctx: TimingContext | None = None,
) -> FormSnapshot:
    """Scan an iframe-hosted application form (Phase 1).

    Uses the shared bulk extractor + normalizer so frame fields get the
    same label/required/kind/question treatment as main-page fields.
    Frame provenance (url/host/name) is stored on every field's metadata.
    Never call this with a challenge/CAPTCHA frame — use
    :func:`find_application_frame` for selection.
    """
    import time as _time

    ctx = timing_ctx or create_timing_context()
    provenance = frame_provenance(frame)
    try:
        raw = frame.evaluate(f"({BULK_EXTRACT_JS})(null)")
    except Exception:
        return FormSnapshot(fields=[], signature="", timestamp=_time.time())
    items, _scoped = _parse_bulk_raw(raw)
    with ctx.stage("scanner.frame_field_object_creation"):
        fields = _fields_from_bulk_metadata(items, timing_ctx=ctx)
    for field in fields:
        try:
            field.metadata["frame_url"] = provenance["url"]
            field.metadata["frame_host"] = provenance["host"]
            field.metadata["frame_name"] = provenance["name"]
        except Exception:
            pass
    snap = FormSnapshot(
        fields=fields,
        signature=_signature(fields),
        timestamp=_time.time(),
    )
    snap.scope = "frame"  # type: ignore[attr-defined]
    snap.frame = provenance  # type: ignore[attr-defined]
    return snap


def _lightweight_signature(page: Page) -> str | None:
    try:
        from apps.applications.easy_apply import get_open_dialog

        dialog = get_open_dialog(page)
    except Exception:
        dialog = None
    try:
        result = (
            dialog.evaluate(LIGHTWEIGHT_SIGNATURE_JS)
            if dialog is not None
            else page.evaluate(LIGHTWEIGHT_SIGNATURE_JS)
        )
    except Exception:
        return None
    return result if isinstance(result, str) else None


def _kind_from_meta(meta: dict) -> FieldKind:
    role = str(meta.get("role") or "").lower()
    input_type = str(meta.get("input_type") or "").lower()
    tag = str(meta.get("tag_name") or "").lower()

    if role == "combobox":
        return FieldKind.COMBOBOX
    if role == "spinbutton":
        return FieldKind.NUMBER
    if role == "radio" or input_type == "radio":
        return FieldKind.RADIO
    if role == "checkbox" or input_type == "checkbox":
        return FieldKind.CHECKBOX
    if tag == "textarea":
        return FieldKind.TEXTAREA
    if tag == "select":
        return FieldKind.SELECT
    if input_type == "email":
        return FieldKind.EMAIL
    if input_type == "tel":
        return FieldKind.PHONE
    if input_type == "number":
        return FieldKind.NUMBER
    if input_type in {"text", ""} and str(meta.get("id") or "").lower().endswith("numeric"):
        return FieldKind.NUMBER
    if input_type == "date":
        return FieldKind.DATE
    if input_type == "url":
        return FieldKind.URL
    if input_type == "file":
        return FieldKind.FILE
    if input_type in {"text", "search", "password", ""}:
        return FieldKind.TEXT
    return FieldKind.UNKNOWN


def _question_from_meta(meta: dict) -> str:
    # Preserve legacy precedence: aria-label, aria-labelledby,
    # label[for], fieldset legend, ancestor label, group, placeholder, name.
    if clean_text(str(meta.get("aria_label") or "")):
        return clean_text(str(meta.get("aria_label") or ""))
    if clean_text(str(meta.get("aria_labelledby_text") or "")):
        return clean_text(str(meta.get("aria_labelledby_text") or ""))
    if clean_text(str(meta.get("label_for_text") or "")):
        return clean_text(str(meta.get("label_for_text") or ""))
    if clean_text(str(meta.get("legend_text") or "")):
        return clean_text(str(meta.get("legend_text") or ""))
    if clean_text(str(meta.get("ancestor_label_text") or "")):
        return clean_text(str(meta.get("ancestor_label_text") or ""))
    if clean_text(str(meta.get("group_labelledby_text") or "")):
        return clean_text(str(meta.get("group_labelledby_text") or ""))
    if clean_text(str(meta.get("placeholder") or "")):
        return clean_text(str(meta.get("placeholder") or ""))
    return clean_text(str(meta.get("name") or ""))


def _context_from_meta(meta: dict) -> str:
    # Phase 3 item 20: cap context at 200 chars and prefer the
    # semantically tight fieldset/legend over the loose container blob,
    # which historically carried job-description prose into the
    # resolver. Empty container text contributes nothing.
    for key in ("fieldset_text", "ancestor_label_text", "container_text"):
        text = clean_text(str(meta.get(key) or ""))
        if text:
            return text[:200]
    return ""


def _required_from_meta(meta: dict, question: str, context: str) -> bool:
    if bool(meta.get("required")):
        return True
    if str(meta.get("aria_required") or "").lower() == "true":
        return True
    if str(meta.get("data_required") or "").lower() in {"true", "1", "yes"}:
        return True
    if bool(meta.get("group_required")) or bool(meta.get("container_required")):
        return True
    # Phase 3 item 23: scope the `*` marker to the question/label
    # and the TIGHT field container (capped 200 chars, scoped to
    # form-element selectors in JS). A stray asterisk in loose page
    # text or outer HTML must not force required — but `Nickname *`
    # inside its own field container is a legitimate marker.
    label_text = " ".join(
        [
            question,
            str(meta.get("label_for_text") or ""),
            str(meta.get("ancestor_label_text") or ""),
            str(meta.get("legend_text") or ""),
            str(meta.get("container_text") or ""),
            str(meta.get("fieldset_text") or ""),
        ]
    )
    if "*" in label_text:
        return True
    raw_text = " ".join([label_text, context])
    return "required" in normalize(raw_text)


def _locator_spec_from_meta(meta: dict, kind: FieldKind) -> LocatorSpec | None:
    element_id = clean_text(str(meta.get("id") or ""))
    name = clean_text(str(meta.get("name") or ""))
    aria = clean_text(str(meta.get("aria_label") or ""))
    tag = str(meta.get("tag_name") or "").lower() or "input"
    str(meta.get("input_type") or "").lower()

    # Phase 3 item 22: never anchor on volatile framework IDs — they
    # go stale between scan and fill (stale locators, wrong element).
    if element_id and not _volatile_id_pattern().match(element_id):
        return LocatorSpec("css", f"#{_css_escape(element_id)}")
    if name and kind == FieldKind.RADIO:
        return LocatorSpec("css", f"{tag}[name='{_css_escape(name)}']")
    if name:
        # Only pin [type='...'] when the attribute exists in the DOM;
        # typeless <input> elements are text by default but never match
        # an explicit [type='text'] selector.
        type_attr = clean_text(str(meta.get("type_attr") or ""))
        if type_attr:
            return LocatorSpec(
                "css",
                f"{tag}[name='{_css_escape(name)}'][type='{_css_escape(type_attr)}']",
            )
        return LocatorSpec("css", f"{tag}[name='{_css_escape(name)}']")
    if aria:
        return LocatorSpec("css", f"{tag}[aria-label='{_css_escape(aria)}']")
    return None


def _options_from_meta(meta: dict) -> list[FormOption]:
    result: list[FormOption] = []
    for option in meta.get("options") or []:
        if not isinstance(option, dict):
            continue
        label = clean_text(str(option.get("text") or ""))
        if not label:
            continue
        result.append(
            FormOption(
                value=str(option.get("value") or ""),
                label=label,
                selected=bool(option.get("selected")),
            )
        )
    return result


def _field_from_meta(meta: dict, group_id: str = "") -> FormField | None:
    visible = bool(meta.get("visible", True))
    if not visible:
        return None
    enabled = bool(meta.get("enabled", True))
    if not enabled:
        return None
    input_type = str(meta.get("input_type") or "").lower()
    if input_type in SKIP_INPUT_TYPES:
        return None

    kind = _kind_from_meta(meta)
    question = clean_text(_question_from_meta(meta))
    if not question:
        return None
    context = _context_from_meta(meta)
    required = _required_from_meta(meta, question, context)

    name = clean_text(str(meta.get("name") or ""))
    element_id = clean_text(str(meta.get("id") or ""))

    if kind in {FieldKind.RADIO, FieldKind.CHECKBOX}:
        checked = bool(meta.get("checked", False))
    else:
        checked = False

    if kind == FieldKind.SELECT:
        options = _options_from_meta(meta)
    else:
        options = []

    if kind == FieldKind.FILE:
        value = ""  # never reconstruct filenames from metadata
    elif kind in {FieldKind.RADIO, FieldKind.CHECKBOX}:
        value = ""
    elif bool(meta.get("value_present")):
        # Placeholder length marker only — real value is read at fill time
        # from the live DOM by the executor. Never log actual values.
        value = ""
    else:
        value = ""

    return FormField(
        field_id=_field_id(kind, question, name, element_id, group_id),
        question=clean_text(question).rstrip("* ").strip(),
        canonical=canonicalize(question),
        kind=kind,
        required=required,
        value=value,
        checked=checked,
        options=options,
        locator=_locator_spec_from_meta(meta, kind),
        group_id=group_id,
        placeholder=clean_text(str(meta.get("placeholder") or "")),
        aria_label=clean_text(str(meta.get("aria_label") or "")),
        name=name,
        element_id=element_id,
        context=context,
        visible=visible,
        enabled=enabled,
        metadata={
            "dom_index": int(meta.get("dom_index", 10**9)),
            "visible": visible,
            "enabled": enabled,
            # Preserve presence only; raw applicant-entered values never
            # leave the browser through the bulk scanner.
            "value_present": bool(meta.get("value_present", False)),
            "value_length": int(meta.get("value_length", 0) or 0),
            "accept": clean_text(str(meta.get("accept") or ""))[:200],
        },
    )


def _fields_from_bulk_metadata(
    items: list[dict],
    timing_ctx: TimingContext | None = None,
) -> list[FormField]:
    import time as _time

    start = _time.monotonic()
    fields: list[FormField] = []
    radio_groups: dict[str, list[dict]] = defaultdict(list)

    for meta in items:
        kind = _kind_from_meta(meta)
        if kind == FieldKind.RADIO and str(meta.get("radio_group_key") or ""):
            radio_groups[str(meta["radio_group_key"])].append(meta)
            continue
        field = _field_from_meta(meta)
        if field is not None:
            fields.append(field)

    for group_key, members in radio_groups.items():
        members.sort(key=lambda m: int(m.get("dom_index", 10**9)))
        representative = members[0]
        question = clean_text(_question_from_meta(representative))
        options: list[FormOption] = []
        selected_value = ""
        selected = False
        labels: list[str] = []
        for member in members:
            label_text = clean_text(
                str(member.get("label_for_text") or "")
                or str(member.get("ancestor_label_text") or "")
                or str(member.get("radio_option_label") or "")
                or str(member.get("value_attr") or "")
            )
            raw_value = str(member.get("value_attr") or "") or clean_text(
                str(member.get("radio_option_label") or "")
            )
            option_value = raw_value
            labels.append(label_text or raw_value)
            is_selected = bool(member.get("checked", False))
            options.append(
                FormOption(
                    value=option_value,
                    label=label_text or raw_value,
                    selected=is_selected,
                )
            )
            if is_selected:
                selected = True
                selected_value = option_value
        if not question:
            question = labels[0] if labels else group_key
        field = _field_from_meta(representative, group_id=group_key)
        if field is None:
            continue
        field.value = selected_value
        field.checked = selected
        field.options = options
        # Requiredness may be attached to any option input or its group
        # wrapper; use the strongest signal across the whole radio group.
        field.required = any(
            _required_from_meta(
                member,
                question,
                _context_from_meta(member),
            )
            for member in members
        )
        # Recompute stable id with group identity.
        field.field_id = _field_id(
            field.kind, question, field.name, field.element_id, group_key
        )
        field.question = clean_text(question).rstrip("* ").strip()
        field.canonical = canonicalize(question)
        fields.append(field)

    fields.sort(key=lambda f: int((f.metadata or {}).get("dom_index", 10**9)))

    deduped: list[FormField] = []
    seen_ids: set[str] = set()
    for field in fields:
        if field.field_id in seen_ids:
            # Phase 3 item 21: same stable ID at a different DOM
            # position = genuinely repeated question (e.g. two phone
            # fields). Keep both with a positional suffix instead of
            # silently dropping one (missed field).
            suffix = 2
            candidate = f"{field.field_id}-{suffix}"
            while candidate in seen_ids:
                suffix += 1
                candidate = f"{field.field_id}-{suffix}"
            try:
                logger.warning(
                    "SCANNER_AMBIGUOUS_FIELD CODE=SCANNER_AMBIGUOUS_FIELD "
                    f"question={field.question!r} kind={field.kind.value!r} "
                    f"action='kept with suffixed id {candidate}'"
                )
            except Exception:
                pass
            field.field_id = candidate
        seen_ids.add(field.field_id)
        deduped.append(field)

    if timing_ctx is not None:
        try:
            timing_ctx.record(
                "scanner.python_metadata_processing",
                int((_time.monotonic() - start) * 1000),
            )
            timing_ctx.count("scanner.field_count_total", len(deduped))
        except Exception:
            pass
    return deduped


_VOLATILE_ID_RE = None


def _volatile_id_pattern():
    global _VOLATILE_ID_RE
    if _VOLATILE_ID_RE is None:
        import re as _re

        # LinkedIn Ember IDs, React auto-IDs, Vfairs-style generated names.
        _VOLATILE_ID_RE = _re.compile(
            r"^(ember\d+|:r\d+:|radix-|react-|mui-|auto-generated|"
            r"field\d+|input\d+|text-input-\d+).*$",
            _re.IGNORECASE,
        )
    return _VOLATILE_ID_RE


def _stable_name(name: str, element_id: str) -> str:
    """Strip volatile framework IDs so field identity survives rerenders.

    Keeps the full stable name otherwise — including numeric suffixes
    (`phone2`), which distinguish genuinely repeated fields. Only
    framework-generated IDs (ember-*, :r*:, ...) are dropped.
    """
    for candidate in (name or "", element_id or ""):
        text = (candidate or "").strip()
        if not text:
            continue
        if _volatile_id_pattern().match(text):
            continue
        return text.lower()
    return ""


def _field_id(
    kind: FieldKind,
    question: str,
    name: str,
    element_id: str,
    group_id: str = "",
) -> str:
    # Phase 3 item 21: exclude volatile framework IDs (ember-*, :r*:)
    # from the hash — they change every React rerender and made
    # filled_field_ids miss, causing repeated fills. Stable inputs:
    # kind + canonical question + stable name + stable group.
    stable = _stable_name(name, element_id)
    norm_group = (group_id or "").strip()
    if norm_group and _volatile_id_pattern().match(norm_group.split(":", 1)[-1]):
        norm_group = ""
    raw = "|".join(
        [
            kind.value,
            canonicalize(question),
            stable,
            norm_group,
        ]
    )
    digest = hashlib.sha1(
        raw.encode("utf-8")
    ).hexdigest()[:20]
    if not stable and not norm_group:
        # No stable anchor besides the question text — flag it so the
        # runner treats repeats cautiously.
        try:
            logger.debug(
                "SCANNER_UNSTABLE_FIELD_ID CODE=SCANNER_UNSTABLE_FIELD_ID "
                f"question={question!r} kind={kind.value!r} id={digest}"
            )
        except Exception:
            pass
    return digest


def _live_field(
    page: Page,
    locator: Locator,
    *,
    question: str | None = None,
    group_id: str = "",
    options: list[FormOption] | None = None,
    checked: bool | None = None,
) -> FormField | None:
    if not _is_visible(locator):
        return None

    if not _is_enabled(locator):
        return None

    input_type = _input_type(locator)

    if input_type in SKIP_INPUT_TYPES:
        return None

    kind = _kind(locator)

    resolved_question = clean_text(
        question
        or _question_from_locator(
            page,
            locator,
        )
    )

    if not resolved_question:
        return None

    context = _question_context(
        page,
        locator,
    )

    required = _required(
        page,
        locator,
        resolved_question,
        context,
    )

    name = _safe_attr(
        locator,
        "name",
    )

    element_id = _safe_attr(
        locator,
        "id",
    )

    # ------------------------------------------------------------
    # Determine checked state BEFORE using it anywhere.
    # ------------------------------------------------------------

    if checked is None:
        try:
            if kind in {
                FieldKind.RADIO,
                FieldKind.CHECKBOX,
            }:
                checked = locator.is_checked()
            else:
                checked = False
        except Exception:
            checked = False

    # ------------------------------------------------------------
    # Determine the LIVE value BEFORE logging it.
    # ------------------------------------------------------------

    value = _effective_value(
        locator,
        kind,
    )

    # ------------------------------------------------------------
    # SELECT options
    # ------------------------------------------------------------

    if (
        kind == FieldKind.SELECT
        and options is None
    ):
        options = _options_for_select(
            locator
        )

    # ------------------------------------------------------------
    # DEBUG
    #
    # Everything referenced here has already been calculated.
    # ------------------------------------------------------------

    logger.debug(
        "field question=%r kind=%s required=%s value_present=%s value_length=%d",
        resolved_question,
        kind.value,
        required,
        bool(value),
        len(value or ""),
    )

    # ------------------------------------------------------------
    # Construct immutable FormField snapshot
    # ------------------------------------------------------------

    return FormField(
        field_id=_field_id(
            kind,
            resolved_question,
            name,
            element_id,
            group_id,
        ),
        question=clean_text(
            resolved_question
        ).rstrip("* ").strip(),
        canonical=canonicalize(
            resolved_question
        ),
        kind=kind,
        required=required,
        value=value,
        checked=bool(checked),
        options=options or [],
        locator=_locator_spec(
            locator,
            kind,
        ),
        group_id=group_id,
        placeholder=_safe_attr(
            locator,
            "placeholder",
        ),
        aria_label=_safe_attr(
            locator,
            "aria-label",
        ),
        name=name,
        element_id=element_id,
        context=context,
        visible=True,
        enabled=True,
        metadata={
            "outer_html": _outer_html(
                locator
            )[:1200]
        },
    )
    
    
def _scan_radio_groups(
    page: Page,
) -> list[FormField]:
    groups: dict[str, list[Locator]] = defaultdict(list)

    radios = page.locator(
        "input[type='radio'], [role='radio']"
    )

    for index in range(
        radios.count()
    ):
        radio = radios.nth(index)
        if not _is_visible(radio):
            continue
        if not _is_enabled(radio):
            continue

        name = _safe_attr(
            radio,
            "name",
        )

        # Prefer name. For unnamed ARIA radios, use fieldset/group identity.
        if name:
            key = f"name:{name}"
        else:
            try:
                fieldset = radio.locator(
                    "xpath=ancestor::fieldset[1]"
                ).first
                fieldset_id = _safe_attr(
                    fieldset,
                    "id",
                )
            except Exception:
                fieldset_id = ""

            question = _question_from_locator(
                page,
                radio,
            )
            key = (
                f"group:{fieldset_id or canonicalize(question)}"
            )

        groups[key].append(
            radio
        )

    result: list[FormField] = []

    for group_key, radios_in_group in groups.items():
        if not radios_in_group:
            continue

        representative = radios_in_group[0]
        question = _question_from_locator(
            page,
            representative,
        )
        _question_context(
            page,
            representative,
        )

        labels: list[str] = []
        options: list[FormOption] = []
        selected_value = ""
        selected = False

        for radio in radios_in_group:
            value = _safe_attr(
                radio,
                "value",
            )

            label_text = ""
            radio_id = _safe_attr(
                radio,
                "id",
            )

            if radio_id:
                try:
                    label = page.locator(
                        f"label[for='{_css_escape(radio_id)}']"
                    ).first
                    if label.count():
                        label_text = clean_text(
                            label.inner_text()
                        )
                except Exception:
                    pass

            if not label_text:
                try:
                    label = radio.locator(
                        "xpath=ancestor::label[1]"
                    ).first
                    if label.count():
                        label_text = clean_text(
                            label.inner_text()
                        )
                except Exception:
                    pass

            if not label_text:
                label_text = value

            labels.append(label_text)

            try:
                is_selected = radio.is_checked()
            except Exception:
                is_selected = False

            option = FormOption(
                value=value,
                label=label_text,
                selected=is_selected,
            )
            options.append(option)

            if is_selected:
                selected = True
                selected_value = value

        if not question:
            question = labels[0] if labels else group_key

        field = _live_field(
            page,
            representative,
            question=question,
            group_id=group_key,
            options=options,
            checked=selected,
        )

        if field is None:
            continue

        field.value = selected_value
        field.checked = selected
        field.options = options

        result.append(
            field
        )

    return result


def _build_dom_order_map(page: Page) -> dict[str, int]:
    """Build a map from locator CSS selector to DOM index in a single query.

    This avoids performing querySelectorAll once per field.
    """
    order_map: dict[str, int] = {}
    bs = "\\"
    sq = "'"
    try:
        # Single document-wide query to get all form elements in DOM order
        all_elements = page.locator(
            "input, textarea, select, [role='combobox'], [role='radio'], [role='checkbox']"
        )
        count = all_elements.count()
        
        for index in range(count):
            element = all_elements.nth(index)
            try:
                # Build a CSS selector that can identify this element
                element_id = _safe_attr(element, "id")
                name = _safe_attr(element, "name")
                aria = _safe_attr(element, "aria-label")
                tag = _tag_name(element)
                input_type = _input_type(element)
                
                # Try multiple selector strategies for matching
                selectors = []
                
                if element_id:
                    escaped_id = element_id.replace(bs, bs + bs).replace(sq, bs + sq)
                    selectors.append(f"#{escaped_id}")
                
                if name:
                    escaped_name = name.replace(bs, bs + bs).replace(sq, bs + sq)
                    if input_type:
                        escaped_type = input_type.replace(bs, bs + bs).replace(sq, bs + sq)
                        selectors.append(f"{tag}[name='{escaped_name}'][type='{escaped_type}']")
                    selectors.append(f"{tag}[name='{escaped_name}']")
                
                if aria:
                    escaped_aria = aria.replace(bs, bs + bs).replace(sq, bs + sq)
                    selectors.append(f"{tag}[aria-label='{escaped_aria}']")
                
                # Store all possible selectors for this index
                for sel in selectors:
                    if sel not in order_map:
                        order_map[sel] = index
                        
            except Exception:
                continue
    except Exception:
        pass
    return order_map


def _get_dom_index(field: FormField, order_map: dict[str, int]) -> int:
    """Get DOM index from precomputed map."""
    if not field.locator:
        return 10**9
    # Try exact match first
    if field.locator.value in order_map:
        return order_map[field.locator.value]
    # Try strategy:value as key
    key = f"{field.locator.strategy}:{field.locator.value}"
    if key in order_map:
        return order_map[key]
    return 10**9


def scan_page(
    page: Page,
    timing_ctx: TimingContext | None = None,
) -> list[FormField]:
    """Scan a page for form fields.

    Bulk-first: ONE page.evaluate returns metadata for all controls;
    Python builds Field objects without further browser trips.
    Falls back to the legacy per-field path when evaluate is
    unavailable (e.g. test fakes).

    Args:
        page: Playwright page to scan
        timing_ctx: Optional timing context for performance instrumentation
    """
    import time as _time

    ctx = timing_ctx or create_timing_context()
    total_start = _time.monotonic()

    if _has_page_evaluate(page):
        with ctx.stage("scanner.total"):
            items = _bulk_extract(page, timing_ctx=ctx)
            if items is not None:
                with ctx.stage("scanner.field_object_creation"):
                    fields = _fields_from_bulk_metadata(items, timing_ctx=ctx)
                try:
                    ctx.count("full_scan_count")
                    ctx.record(
                        "scanner.total",
                        int((_time.monotonic() - total_start) * 1000),
                    )
                except Exception:
                    pass
                return fields
            # evaluate present but unusable -> fall through to legacy

    with ctx.stage("scanner.total"):
        fields = _legacy_scan_page(page, timing_ctx=ctx)
        try:
            ctx.count("full_scan_count")
            ctx.record(
                "scanner.total",
                int((_time.monotonic() - total_start) * 1000),
            )
        except Exception:
            pass
    return fields


def _legacy_scan_page(
    page: Page,
    timing_ctx: TimingContext | None = None,
) -> list[FormField]:
    ctx = timing_ctx or create_timing_context()
    
    with ctx.stage("scanner.enumerate_controls") as stage:
        fields: list[FormField] = []

        # Native inputs/selects/textarea.
        controls = page.locator(
            "input, textarea, select"
        )

        radio_locator_ids: set[str] = set()

        for index in range(
            controls.count()
        ):
            locator = controls.nth(index)

            if not _is_visible(locator):
                continue

            kind = _kind(locator)
            if kind == FieldKind.RADIO:
                radio_locator_ids.add(
                    str(index)
                )
                continue

            field = _live_field(
                page,
                locator,
            )
            if field is not None:
                fields.append(field)

        # Custom ARIA controls not represented by native input/select tags.
        role_controls = page.locator(
            "[role='combobox'], [role='spinbutton'], [role='checkbox'], [role='radio']"
        )

        for index in range(
            role_controls.count()
        ):
            locator = role_controls.nth(index)
            if not _is_visible(locator):
                continue

            kind = _kind(locator)
            if kind in {
                FieldKind.RADIO,
                FieldKind.CHECKBOX,
            }:
                if kind == FieldKind.RADIO:
                    continue

            field = _live_field(
                page,
                locator,
            )
            if field is None:
                continue

            if any(
                existing.field_id == field.field_id
                for existing in fields
            ):
                continue

            fields.append(field)

        fields.extend(
            field
            for field in _scan_radio_groups(page)
            if not any(
                existing.field_id == field.field_id
                for existing in fields
            )
        )
        stage.record_field("enumerated", count=len(fields))

    # ------------------------------------------------------------
    # DOM ordering - use single precomputed map
    # ------------------------------------------------------------
    with ctx.stage("scanner.dom_order") as stage:
        order_map = _build_dom_order_map(page)
        fields.sort(key=lambda f: _get_dom_index(f, order_map))
        stage.record_field("dom_order", map_size=len(order_map))

    # Final deduplication by stable field identity.
    with ctx.stage("scanner.dedupe") as stage:
        deduped: list[FormField] = []
        seen_ids: set[str] = set()

        for field in fields:
            if field.field_id in seen_ids:
                # Phase 3 item 21: keep genuinely repeated questions
                # with a suffixed id instead of dropping them.
                suffix = 2
                candidate = f"{field.field_id}-{suffix}"
                while candidate in seen_ids:
                    suffix += 1
                    candidate = f"{field.field_id}-{suffix}"
                try:
                    logger.warning(
                        "SCANNER_AMBIGUOUS_FIELD CODE=SCANNER_AMBIGUOUS_FIELD "
                        f"question={field.question!r} kind={field.kind.value!r} "
                        f"action='kept with suffixed id {candidate}'"
                    )
                except Exception:
                    pass
                field.field_id = candidate
            seen_ids.add(field.field_id)
            deduped.append(field)
        stage.record_field("deduped", count=len(deduped))

    ctx.count("scanner.field_count_total", len(deduped))
    return deduped


def _signature(
    fields: Iterable[FormField],
) -> str:
    """Structural form signature.

    Covers identity/kind/required/visibility/enabled/checked state and
    option shape — but NOT field values, so ordinary typing does not
    read as a structural DOM mutation (no fill -> rescan feedback loop).
    """
    parts: list[str] = []

    for field in fields:
        options = ",".join(
            f"{option.value}:{option.label}:{int(bool(option.selected))}"
            for option in field.options[:30]
        )

        parts.append(
            "|".join(
                [
                    field.field_id,
                    field.kind.value,
                    field.canonical,
                    str(field.required),
                    str(field.checked),
                    str(field.visible),
                    str(field.enabled),
                    str(len(field.options)),
                    options,
                ]
            )
        )

    return hashlib.sha256(
        "||".join(parts).encode(
            "utf-8"
        )
    ).hexdigest()


def snapshot(
    page: Page,
    timing_ctx: TimingContext | None = None,
) -> FormSnapshot:
    ctx = timing_ctx or create_timing_context()

    with ctx.stage("scanner.scan_page") as stage:
        fields = scan_page(page, timing_ctx=ctx)
        stage.record_field("scanned", count=len(fields))

    with ctx.stage("scanner.signature"):
        sig = _signature(fields)
        try:
            ctx.count("scanner.signature_count")
        except Exception:
            pass

    snap = FormSnapshot(
        fields=fields,
        signature=sig,
        timestamp=time.monotonic(),
    )
    try:
        snap.scope = _bulk_extract.last_scope  # type: ignore[attr-defined]
    except Exception:
        pass
    return snap


def summarize(
    snapshot: FormSnapshot,
) -> dict[str, int]:
    """Structured per-kind/required breakdown for diagnostics.

    Contains counts and question shapes only — never field values.
    """
    summary: dict[str, int] = {
        "total": len(snapshot.fields),
        "required": 0,
        "optional": 0,
    }

    for field in snapshot.fields:
        key = field.kind.value
        summary[key] = summary.get(key, 0) + 1

        if field.required:
            summary["required"] += 1
        else:
            summary["optional"] += 1

    return summary


def describe(
    snapshot: FormSnapshot,
) -> str:
    """One-line human-readable form structure summary."""
    summary = summarize(snapshot)

    kinds = " ".join(
        f"{kind}={summary[kind]}"
        for kind in (
            "text",
            "email",
            "phone",
            "number",
            "date",
            "url",
            "textarea",
            "select",
            "radio",
            "checkbox",
            "combobox",
            "file",
            "unknown",
        )
        if summary.get(kind)
    )

    return (
        f"total={summary['total']} "
        f"required={summary['required']} "
        f"optional={summary['optional']} "
        f"{kinds}".strip()
    )


class FormScanner:
    def __init__(
        self,
        timeout_ms: int = 4000,
        stable_ms: int = 350,
        poll_ms: int = 100,
    ) -> None:
        self.timeout_ms = timeout_ms
        self.stable_ms = stable_ms
        self.poll_ms = poll_ms
        self._scan_count = 0
        self._snapshot_count = 0

    def scan(
        self,
        page: Page,
        timing_ctx: TimingContext | None = None,
        hints: ScannerHints | None = None,
    ) -> FormSnapshot:
        """Stable form scan with lightweight signature polling.

        Policy:
        1. Initial full scan → get authoritative field list + signature.
        2. Lightweight signature poll (cheap browser evaluate); if unchanged
           for stable_ms ms, confirm with one full scan and return.
        3. If lightweight signature changes → immediate full scan.
        4. Timeout → return best snapshot seen.

        Guarantees: at most 2 full DOM scans per stabilization window,
        no 5x-repeat loops, fingerprint unchanged by fills.
        """
        ctx = timing_ctx or create_timing_context()
        self._scan_count += 1

        use_lightweight = _has_page_evaluate(page)

        if hints and hints.confidence > 0.5:
            try:
                ctx.count("scanner.hints_received", 1)
                ctx.record("scanner.hint_confidence", int(hints.confidence * 100))
            except Exception:
                pass

        with ctx.stage("form_scanner.scan") as stage:
            deadline = time.monotonic() + self.timeout_ms / 1000

            # ---- Phase 1: initial full scan ----
            best = snapshot(page, timing_ctx=ctx)
            self._snapshot_count += 1
            last_signature = best.signature
            stable_since = 0.0

            # ---- Phase 2: lightweight signature polling ----
            if use_lightweight:
                last_cheap = _lightweight_signature(page)
                if last_cheap is not None and best.signature:
                    stable_since = time.monotonic()

            while time.monotonic() < deadline:
                    if use_lightweight:
                        cheap = _lightweight_signature(page)
                        if cheap is None:
                            # Browser no longer responding to cheap checks;
                            # fall through to full-scan path only.
                            last_cheap = None
                        elif cheap != last_cheap:
                            # Structural change detected → force full scan now.
                            last_cheap = cheap
                            current = snapshot(page, timing_ctx=ctx)
                            self._snapshot_count += 1
                            if current.fields:
                                best = current
                            last_signature = current.signature
                            continue
                        else:
                            # No change; track stability elapsed time.
                            if not stable_since:
                                stable_since = time.monotonic()
                            if (
                                (time.monotonic() - stable_since) * 1000
                                >= self.stable_ms
                            ):
                                # Confirm with exactly one full scan;
                                # return only if authoritative signature agrees.
                                current = snapshot(page, timing_ctx=ctx)
                                self._snapshot_count += 1
                                if current.fields:
                                    best = current
                                if current.signature == last_signature:
                                    stage.record_field(
                                        "stabilized",
                                        iterations=2,
                                        signature_checks=1,
                                    )
                                    ctx.count("scanner.stabilized_count")
                                    return best
                                # Signature mismatch after stability; update and continue.
                                last_signature = current.signature
                                stable_since = 0.0

                    # --- WAIT — do NOT do a full scan here.
                    # Only poll the cheap lightweight signature again.
                    # The loop's continue/break logic handles structural changes.
                    page.wait_for_timeout(self.poll_ms)

                    # After waiting, re-check the lightweight signature
                    # at the top of the next iteration.
                    # No full scan is performed unless cheap changed
                    # or stability timeout was reached above.

            stage.record_field("timeout", iterations=2)
            ctx.count("scanner.timeout_count")
            return best

    def scan_with_hints(
        self,
        page: Page,
        hints: ScannerHints,
        timing_ctx: TimingContext | None = None,
    ) -> FormSnapshot:
        """Scan with adaptive hints from form pattern matching.
        
        This is a convenience method that passes hints to the scan method.
        The hints are used for observability and potential future optimization.
        """
        return self.scan(page, timing_ctx=timing_ctx, hints=hints)
    
    def get_scan_count(self) -> int:
        return self._scan_count
    
    def get_snapshot_count(self) -> int:
        return self._snapshot_count
    
    def reset_counts(self) -> None:
        self._scan_count = 0
        self._snapshot_count = 0
