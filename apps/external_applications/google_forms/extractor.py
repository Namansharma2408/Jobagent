"""Browser-side bulk extraction of Google Forms structure.

A single page.evaluate() collects the whole form so we avoid dozens
of Python <-> browser round trips. Elements are tagged with a stable
``data-ja-idx`` attribute at extraction time so the submitter can
target the exact element later.
"""

from __future__ import annotations

from typing import Any

_EXTRACTION_JS = r"""
() => {
  const out = [];
  let idx = 0;

  function rawTitle(block) {
    const candidates = block.querySelectorAll(
      '.freebirdFormviewerComponentsQuestionBaseTitle, [role="heading"], h1, h2, h3, .M7eMe, .freebirdFormviewerViewItemsItemItemTitle'
    );
    for (const el of candidates) {
      const t = (el.innerText || el.textContent || '').trim();
      if (t) return t;
    }
    return '';
  }

  function splitTitle(raw) {
    // Google Forms renders a required marker as a trailing '*'.
    const required = /\*\s*$/.test(raw) || /\n\s*\*\s*$/.test(raw);
    const question = raw.replace(/\s*\*\s*$/, '').trim();
    return { question, required };
  }

  function questionText(block) {
    return splitTitle(rawTitle(block)).question;
  }

  function tag(el) {
    el.setAttribute('data-ja-idx', String(idx++));
    return el.getAttribute('data-ja-idx');
  }

  function pushField(q) {
    if (q.question || q.type === 'file') {
      out.push(q);
    }
  }

  // Google Forms groups every question in a listitem block.
  const blocks = document.querySelectorAll('[role="listitem"]');
  const seen = new Set();

  for (const block of blocks) {
    const titleInfo = splitTitle(rawTitle(block));
    const question = titleInfo.question;
    const required = titleInfo.required || !!block.querySelector('[aria-required="true"]');

    // Text-like inputs
    const textEls = block.querySelectorAll(
      'input[type="text"], input[type="email"], input[type="url"], input[type="tel"], input[type="number"], input[type="date"], textarea'
    );
    for (const el of textEls) {
      if (seen.has(el)) continue;
      seen.add(el);
      const t = el.tagName.toLowerCase();
      const type = t === 'textarea' ? 'textarea' : (el.type || 'text');
      pushField({
        question, type, required,
        name: el.name || '', id: el.id || '',
        placeholder: el.placeholder || '',
        aria_label: el.getAttribute('aria-label') || '',
        options: [], dom_idx: tag(el),
      });
    }

    // Radios: group by question block
    const radios = block.querySelectorAll('[role="radio"], input[type="radio"]');
    if (radios.length) {
      const options = [];
      for (const r of radios) {
        if (seen.has(r)) continue;
        seen.add(r);
        options.push({
          label: (r.getAttribute('aria-label') || r.value || r.innerText || '').trim(),
          dom_idx: tag(r),
        });
      }
      if (options.length) pushField({ question, type: 'radio', required, options, name: '', id: '', placeholder: '', aria_label: '', dom_idx: null });
    }

    // Checkboxes
    const boxes = block.querySelectorAll('[role="checkbox"], input[type="checkbox"]');
    if (boxes.length) {
      const options = [];
      for (const c of boxes) {
        if (seen.has(c)) continue;
        seen.add(c);
        options.push({
          label: (c.getAttribute('aria-label') || c.value || c.innerText || '').trim(),
          dom_idx: tag(c),
        });
      }
      if (options.length) pushField({ question, type: 'checkbox', required, options, name: '', id: '', placeholder: '', aria_label: '', dom_idx: null });
    }

    // Dropdown (listbox trigger)
    const listboxes = block.querySelectorAll('[role="listbox"]');
    for (const lb of listboxes) {
      if (seen.has(lb)) continue;
      seen.add(lb);
      pushField({ question, type: 'select', required,
        name: '', id: '', placeholder: '', aria_label: '',
        options: [], dom_idx: tag(lb) });
    }

    // File upload
    const fileInputs = block.querySelectorAll('input[type="file"]');
    for (const f of fileInputs) {
      if (seen.has(f)) continue;
      seen.add(f);
      pushField({ question, type: 'file', required,
        name: '', id: '', placeholder: '', aria_label: '',
        options: [], dom_idx: tag(f) });
    }
  }

  // Fallback: plain HTML forms without role=listitem structure.
  if (out.length === 0) {
    const els = document.querySelectorAll('input, textarea, select');
    for (const el of els) {
      const type = (el.type || el.tagName).toLowerCase();
      if (['hidden', 'submit', 'button', 'image', 'reset'].includes(type)) continue;
      let label = '';
      if (el.id) {
        const lab = document.querySelector('label[for="' + el.id + '"]');
        if (lab) label = (lab.innerText || '').trim();
      }
      if (!label) label = el.closest('label')?.innerText?.trim() || '';
      out.push({
        question: label || el.placeholder || el.name || '',
        type: type === 'select-one' || type === 'select' ? 'select' : type,
        required: !!el.required,
        name: el.name || '', id: el.id || '',
        placeholder: el.placeholder || '',
        aria_label: el.getAttribute('aria-label') || '',
        options: el.tagName === 'SELECT'
          ? Array.from(el.options).map(o => ({ label: o.text, value: o.value }))
          : [],
        dom_idx: tag(el),
      });
    }
  }

  return out;
}
"""


def extract_fields(page: Any) -> list[dict[str, Any]]:
    """Return the normalized field list for the current form page."""
    try:
        fields = page.evaluate(_EXTRACTION_JS)
    except Exception:
        return []

    if not isinstance(fields, list):
        return []

    return fields
