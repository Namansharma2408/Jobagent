#!/usr/bin/env python3
"""
Generate hard, deterministic, self-contained form fixtures into
tests/forms/generated.

These fixtures deliberately include browser-automation pain points:
custom calendar widgets, time-slot schedulers, chip multi-selects,
sliders, steppers, star ratings, ranking lists, dependent dropdowns,
autocomplete comboboxes, iframe-embedded sub-forms, delayed and
conditional fields, strict validation, likert grids and math checks.

Every fixture is a single HTML file with inline CSS/JS, works from
file://, and exposes success via document.body.dataset.submitted.
"""

from __future__ import annotations

import json
from pathlib import Path

OUTPUT_DIR = Path("tests/forms/generated")

START_ID = 11

# ============================================================
# Shared CSS
# ============================================================

CSS = """
    body {
        font-family: Arial, sans-serif;
        margin: 30px;
        max-width: 960px;
    }
    .form-page { display: none; }
    .form-page.active { display: block; }
    .field { margin-bottom: 18px; }
    label { display: block; margin-bottom: 6px; font-weight: 600; }
    input, select, textarea, button { font-size: 16px; padding: 8px; }
    input[type=text], input[type=email], input[type=tel], input[type=url],
    input[type=password], input[type=date], input[type=number],
    select, textarea { width: 100%; box-sizing: border-box; }
    .radio-group label, .checkbox-group label {
        font-weight: normal; display: block; margin: 6px 0;
    }
    fieldset { border: 1px solid #bbb; margin-bottom: 18px; }
    legend { font-weight: 600; padding: 0 6px; }
    .actions { display: flex; gap: 10px; margin-top: 25px; }
    .error { color: #b00020; margin-top: 6px; min-height: 1em; }
    .hint { color: #555; font-size: 13px; margin-top: 4px; }

    /* calendar */
    .cal { border: 1px solid #999; width: 320px; user-select: none; }
    .cal-head { display: flex; justify-content: space-between;
        align-items: center; padding: 8px; background: #eee; }
    .cal-grid { display: grid; grid-template-columns: repeat(7, 1fr); }
    .cal-grid .dow { background: #f4f4f4; font-weight: 600;
        text-align: center; padding: 4px 0; font-size: 12px; }
    .cal-day { text-align: center; padding: 8px 0; cursor: pointer;
        border: 1px solid #fff; }
    .cal-day.empty { cursor: default; visibility: hidden; }
    .cal-day:hover { background: #d0e4ff; }
    .cal-day.selected { background: #1565c0; color: #fff; }
    .cal-day.disabled { color: #bbb; cursor: not-allowed; }

    /* timeslots */
    .slot-row { margin: 8px 0; }
    .chip {
        display: inline-block; border: 1px solid #888; border-radius: 16px;
        padding: 6px 14px; margin: 4px; cursor: pointer;
    }
    .chip.selected { background: #1565c0; color: #fff;
        border-color: #1565c0; }

    /* chips input */
    .chip-box { border: 1px solid #999; padding: 8px; min-height: 42px; }
    .chip-box .tag { display: inline-block; background: #e3f2fd;
        border: 1px solid #90caf9; border-radius: 12px; padding: 4px 10px;
        margin: 3px; }
    .chip-box .tag button { border: none; background: none; cursor:
        pointer; font-weight: 700; padding: 0 4px; }

    /* stars */
    .star { font-size: 28px; cursor: pointer; background: none;
        border: none; color: #ccc; padding: 0 4px; }
    .star.on { color: #f5a623; }

    /* ranking */
    .rank-item { display: flex; align-items: center; gap: 10px;
        border: 1px solid #aaa; padding: 8px; margin: 6px 0; }
    .rank-item .rank-no { font-weight: 700; width: 24px; }
    .rank-item .rank-label { flex: 1; }
    .rank-item button { padding: 2px 10px; cursor: pointer; }

    /* switch */
    .switch { position: relative; width: 52px; height: 28px; }
    .switch input { opacity: 0; width: 52px; height: 28px; margin: 0; }
    .switch .track { position: absolute; inset: 0; background: #999;
        border-radius: 14px; pointer-events: none; }
    .switch .track::after { content: ""; position: absolute; top: 3px;
        left: 3px; width: 22px; height: 22px; background: #fff;
        border-radius: 50%; transition: 0.2s; }
    .switch input:checked + .track { background: #2e7d32; }
    .switch input:checked + .track::after { left: 27px; }

    /* autocomplete */
    .ac-wrap { position: relative; }
    .ac-list { position: absolute; top: 100%; left: 0; right: 0;
        background: #fff; border: 1px solid #888; z-index: 10;
        max-height: 180px; overflow: auto; display: none; }
    .ac-list div { padding: 8px; cursor: pointer; }
    .ac-list div:hover { background: #e3f2fd; }

    /* likert grid */
    table.grid { border-collapse: collapse; width: 100%; }
    table.grid th, table.grid td { border: 1px solid #aaa;
        padding: 8px; text-align: center; }
    table.grid th { background: #f0f0f0; }
    table.grid td:first-child { text-align: left; font-weight: 600; }

    .delayed { display: none; }
"""


# ============================================================
# Shared runtime JS (navigation + validation + widgets)
# ============================================================

RUNTIME = """
let currentPage = 0;
const pages = Array.from(document.querySelectorAll(".form-page"));
const nextButton = document.getElementById("next-button");
const backButton = document.getElementById("back-button");
const reviewButton = document.getElementById("review-button");
const submitButton = document.getElementById("submit-button");
const status = document.getElementById("status");

function visiblePage() { return pages[currentPage]; }

function applyRule(rule, value, field) {
    if (!rule) return value.trim().length > 0;
    return rule.split(";").every(function (part) {
        const bits = part.split(":");
        const key = bits[0];
        const arg = bits.slice(1).join(":");
        if (key === "digits") {
            return new RegExp("^\\\\d{" + arg + "}$").test(value.trim());
        }
        if (key === "minlen") { return value.length >= Number(arg); }
        if (key === "email") {
            return /^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(value.trim());
        }
        if (key === "exact") { return value.trim() === arg; }
        if (key === "match") {
            const other = document.getElementById(arg);
            return !!other && other.value === value;
        }
        if (key === "checked") {
            const box = field.querySelector("input[type=checkbox]");
            return !!box && box.checked;
        }
        if (key === "moved") {
            const s = field.querySelector("input[type=range]");
            return !!s && s.value !== s.dataset.default;
        }
        if (key === "mincount") {
            const box = field.querySelector(".chip-box");
            return !!box && box.querySelectorAll(".tag").length >= Number(arg);
        }
        if (key === "exactcount") {
            const box = field.querySelector(".chip-box");
            return !!box && box.querySelectorAll(".tag").length === Number(arg);
        }
        return true;
    });
}

function fieldComplete(field) {
    if (field.offsetParent === null) { return true; }
    const wv = field.querySelector(".wv");
    if (wv) { return applyRule(field.dataset.rule || "", wv.value, field); }
    const ctrls = Array.from(
        field.querySelectorAll("input,select,textarea")
    ).filter(function (c) { return c.type !== "hidden"; });
    if (!ctrls.length) { return true; }
    const groups = {};
    let firstText = "";
    for (const c of ctrls) {
        if (c.type === "radio") {
            groups[c.name] = groups[c.name] || [];
            groups[c.name].push(c);
            continue;
        }
        if (c.type === "checkbox") { continue; }
        if (!c.value.trim()) { return false; }
        if (!firstText) { firstText = c.value; }
    }
    const hasRadios = Object.keys(groups).length > 0;
    for (const name in groups) {
        if (!groups[name].some(function (r) { return r.checked; })) {
            return false;
        }
    }
    if (hasRadios && !firstText) { return true; }
    return applyRule(field.dataset.rule || "", firstText, field);
}

function requiredFieldsComplete(page) {
    let ok = true;
    page.querySelectorAll("[data-required]").forEach(function (field) {
        const good = fieldComplete(field);
        const err = field.querySelector(".error");
        if (err) { err.textContent = good ? "" : "This field is required."; }
        if (!good) { ok = false; }
    });
    return ok;
}

function showPage(index) {
    currentPage = index;
    pages.forEach(function (page, i) {
        page.classList.toggle("active", i === currentPage);
    });
    backButton.style.display = currentPage === 0 ? "none" : "inline-block";
    nextButton.style.display =
        currentPage < pages.length - 1 ? "inline-block" : "none";
    reviewButton.style.display =
        currentPage === pages.length - 1 ? "inline-block" : "none";
    submitButton.style.display = "none";
    status.textContent = "";
}

nextButton.addEventListener("click", function (event) {
    event.preventDefault();
    if (!requiredFieldsComplete(visiblePage())) {
        status.textContent = "Required fields are incomplete.";
        return;
    }
    showPage(currentPage + 1);
});

backButton.addEventListener("click", function (event) {
    event.preventDefault();
    if (currentPage > 0) { showPage(currentPage - 1); }
});

reviewButton.addEventListener("click", function (event) {
    event.preventDefault();
    if (!requiredFieldsComplete(visiblePage())) {
        status.textContent = "Required fields are incomplete.";
        return;
    }
    reviewButton.style.display = "none";
    submitButton.style.display = "inline-block";
    status.textContent = "Review page ready.";
});

submitButton.addEventListener("click", function (event) {
    event.preventDefault();
    if (!requiredFieldsComplete(visiblePage())) {
        status.textContent = "Required fields are incomplete.";
        return;
    }
    status.textContent = "Application submitted successfully.";
    document.body.dataset.submitted = "true";
});

/* ============================================================ */
/* Widgets                                                       */
/* ============================================================ */

function initCalendar(root) {
    const grid = root.querySelector(".cal-grid");
    const title = root.querySelector(".cal-title");
    let year = Number(root.dataset.year);
    let month = Number(root.dataset.month);
    let selected = null;
    const dows = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"];
    const monthNames = ["January", "February", "March", "April", "May",
        "June", "July", "August", "September", "October", "November",
        "December"];

    function render() {
        title.textContent = monthNames[month] + " " + year;
        grid.innerHTML = "";
        dows.forEach(function (d) {
            const cell = document.createElement("div");
            cell.className = "dow";
            cell.textContent = d;
            grid.appendChild(cell);
        });
        const first = new Date(year, month, 1);
        let lead = (first.getDay() + 6) % 7;
        const total = new Date(year, month + 1, 0).getDate();
        for (let i = 0; i < lead; i++) {
            const cell = document.createElement("div");
            cell.className = "cal-day empty";
            grid.appendChild(cell);
        }
        for (let day = 1; day <= total; day++) {
            const cell = document.createElement("div");
            cell.className = "cal-day";
            cell.textContent = String(day);
            cell.dataset.day = String(day);
            if (selected && selected.y === year && selected.m === month
                    && selected.d === day) {
                cell.classList.add("selected");
            }
            cell.addEventListener("click", function () {
                selected = { y: year, m: month, d: day };
                const mm = String(month + 1).padStart(2, "0");
                const dd = String(day).padStart(2, "0");
                root.querySelector(".wv").value =
                    year + "-" + mm + "-" + dd;
                render();
            });
            grid.appendChild(cell);
        }
    }

    root.querySelector(".cal-prev").addEventListener("click", function () {
        month -= 1;
        if (month < 0) { month = 11; year -= 1; }
        render();
    });
    root.querySelector(".cal-next").addEventListener("click", function () {
        month += 1;
        if (month > 11) { month = 0; year += 1; }
        render();
    });
    render();
}

function initTimeslots(root) {
    const days = root.dataset.days.split("|");
    const slots = root.dataset.slots.split("|");
    const dayRow = root.querySelector(".slot-days");
    const slotRow = root.querySelector(".slot-times");
    let day = null;
    let time = null;

    function update() {
        if (day !== null && time !== null) {
            root.querySelector(".wv").value = day + " " + time;
        }
    }

    days.forEach(function (d) {
        const chip = document.createElement("span");
        chip.className = "chip";
        chip.textContent = d;
        chip.addEventListener("click", function () {
            day = d;
            dayRow.querySelectorAll(".chip").forEach(function (c) {
                c.classList.remove("selected");
            });
            chip.classList.add("selected");
            update();
        });
        dayRow.appendChild(chip);
    });
    slots.forEach(function (s) {
        const chip = document.createElement("span");
        chip.className = "chip";
        chip.textContent = s;
        chip.addEventListener("click", function () {
            time = s;
            slotRow.querySelectorAll(".chip").forEach(function (c) {
                c.classList.remove("selected");
            });
            chip.classList.add("selected");
            update();
        });
        slotRow.appendChild(chip);
    });
}

function initChips(root) {
    const box = root.querySelector(".chip-box");
    const input = root.querySelector(".chip-input");
    const add = root.querySelector(".chip-add");

    function addTag(value) {
        const tag = document.createElement("span");
        tag.className = "tag";
        tag.textContent = value + " ";
        const x = document.createElement("button");
        x.type = "button";
        x.textContent = "\\u00d7";
        x.setAttribute("aria-label", "Remove " + value);
        x.addEventListener("click", function () { tag.remove(); });
        tag.appendChild(x);
        box.appendChild(tag);
    }

    function commit() {
        const value = input.value.trim();
        if (!value) { return; }
        const existing = Array.from(box.querySelectorAll(".tag"))
            .map(function (t) {
                return t.textContent.replace("\\u00d7", "").trim();
            });
        if (existing.indexOf(value) === -1) { addTag(value); }
        input.value = "";
    }

    add.addEventListener("click", function (event) {
        event.preventDefault();
        commit();
    });
    input.addEventListener("keydown", function (event) {
        if (event.key === "Enter") {
            event.preventDefault();
            commit();
        }
    });
}

function initStars(root) {
    const stars = Array.from(root.querySelectorAll(".star"));
    stars.forEach(function (star, index) {
        star.addEventListener("click", function () {
            root.querySelector(".wv").value = String(index + 1);
            stars.forEach(function (s, i) {
                s.classList.toggle("on", i <= index);
            });
        });
    });
}

function initStepper(root) {
    const out = root.querySelector(".step-value");
    const min = Number(root.dataset.min);
    const max = Number(root.dataset.max);
    const step = Number(root.dataset.step || 1);
    let value = Number(root.dataset.start || min);
    root.querySelector(".step-dec").addEventListener("click", function () {
        value = Math.max(min, value - step);
        out.textContent = String(value);
        root.querySelector(".wv").value = String(value);
    });
    root.querySelector(".step-inc").addEventListener("click", function () {
        value = Math.min(max, value + step);
        out.textContent = String(value);
        root.querySelector(".wv").value = String(value);
    });
}

function initRanking(root) {
    const list = root.querySelector(".rank-list");

    function render() {
        Array.from(list.children).forEach(function (item, index) {
            item.querySelector(".rank-no").textContent =
                String(index + 1) + ".";
        });
        const order = Array.from(list.children).map(function (item) {
            return item.dataset.value;
        });
        root.querySelector(".wv").value = order.join("|");
    }

    Array.from(list.children).forEach(function (item) {
        item.querySelector(".rank-up").addEventListener("click",
            function () {
                if (item.previousElementSibling) {
                    list.insertBefore(item, item.previousElementSibling);
                    render();
                }
            });
        item.querySelector(".rank-down").addEventListener("click",
            function () {
                if (item.nextElementSibling) {
                    list.insertBefore(item.nextElementSibling, item);
                    render();
                }
            });
    });
    render();
}

function initDependent(root) {
    const data = JSON.parse(root.dataset.source);
    const country = root.querySelector(".dep-country");
    const state = root.querySelector(".dep-state");
    const city = root.querySelector(".dep-city");

    function fill(select, values, label) {
        select.innerHTML = "";
        const placeholder = document.createElement("option");
        placeholder.value = "";
        placeholder.textContent = label;
        select.appendChild(placeholder);
        values.forEach(function (v) {
            const option = document.createElement("option");
            option.value = v;
            option.textContent = v;
            select.appendChild(option);
        });
    }

    fill(country, Object.keys(data), "Select country");
    fill(state, [], "Select state");
    fill(city, [], "Select city");
    country.addEventListener("change", function () {
        const states = data[country.value] || {};
        fill(state, Object.keys(states), "Select state");
        fill(city, [], "Select city");
    });
    state.addEventListener("change", function () {
        const states = data[country.value] || {};
        fill(city, states[state.value] || [], "Select city");
    });
    function sync() {
        root.querySelector(".wv").value =
            country.value + "/" + state.value + "/" + city.value;
    }
    country.addEventListener("change", sync);
    state.addEventListener("change", sync);
    city.addEventListener("change", sync);
}

function initAutocomplete(root) {
    const options = JSON.parse(root.dataset.options);
    const input = root.querySelector(".ac-input");
    const list = root.querySelector(".ac-list");
    const hidden = root.querySelector(".wv");

    function render(filter) {
        list.innerHTML = "";
        const needle = filter.trim().toLowerCase();
        const matches = options.filter(function (option) {
            return !needle || option.toLowerCase().indexOf(needle) !== -1;
        });
        matches.slice(0, 8).forEach(function (option) {
            const row = document.createElement("div");
            row.setAttribute("role", "option");
            row.textContent = option;
            row.addEventListener("click", function () {
                input.value = option;
                hidden.value = option;
                list.style.display = "none";
            });
            list.appendChild(row);
        });
        list.style.display = matches.length ? "block" : "none";
    }

    input.addEventListener("focus", function () { render(input.value); });
    input.addEventListener("input", function () {
        hidden.value = "";
        render(input.value);
    });
    input.addEventListener("blur", function () {
        setTimeout(function () { list.style.display = "none"; }, 200);
    });
    input.setAttribute("role", "combobox");
    input.setAttribute("aria-expanded", "true");
    list.setAttribute("role", "listbox");
}

function initConditional(root) {
    const triggerName = root.dataset.trigger;
    const triggerValue = root.dataset.value;
    document.querySelectorAll(
        'input[type=radio][name="' + triggerName + '"]'
    ).forEach(function (radio) {
        radio.addEventListener("change", function () {
            const show = radio.checked && radio.value === triggerValue;
            root.classList.toggle("delayed", !show);
            root.dataset.hidden = show ? "false" : "true";
        });
    });
}

function initIframeForm(root) {
    window.addEventListener("message", function (event) {
        if (event.data && event.data.type === "section-complete") {
            root.querySelector(".wv").value = event.data.value || "done";
        }
    });
}

const INITIALIZERS = {
    calendar: initCalendar,
    timeslots: initTimeslots,
    chips: initChips,
    stars: initStars,
    stepper: initStepper,
    ranking: initRanking,
    dependent: initDependent,
    autocomplete: initAutocomplete,
    conditional: initConditional,
    iframe: initIframeForm
};

document.querySelectorAll("[data-widget]").forEach(function (root) {
    const init = INITIALIZERS[root.dataset.widget];
    if (init) { init(root); }
});

document.querySelectorAll("[data-delay-ms]").forEach(function (el) {
    setTimeout(function () {
        el.classList.remove("delayed");
        el.dataset.hidden = "false";
    }, Number(el.dataset.delayMs));
});

showPage(0);
"""


# ============================================================
# Widget HTML helpers
# ============================================================

def wv(name: str) -> str:
    return (
        f'<input type="hidden" class="wv" '
        f'id="{name}" name="{name}">'
    )


def calendar_widget(name: str, year: int, month: int) -> str:
    return f'''
<div class="widget" data-widget="calendar" data-year="{year}" data-month="{month}">
    {wv(name)}
    <div class="cal">
        <div class="cal-head">
            <button type="button" class="cal-prev"
                aria-label="Previous month">&lt;</button>
            <span class="cal-title"></span>
            <button type="button" class="cal-next"
                aria-label="Next month">&gt;</button>
        </div>
        <div class="cal-grid"></div>
    </div>
</div>'''


def timeslot_widget(name: str, days: list[str], slots: list[str]) -> str:
    return f'''
<div class="widget" data-widget="timeslots"
    data-days="{'|'.join(days)}" data-slots="{'|'.join(slots)}">
    {wv(name)}
    <div class="slot-row slot-days"></div>
    <div class="slot-row slot-times"></div>
</div>'''


def chip_widget(name: str, minimum: int, suggestions: list[str]) -> str:
    datalist = "".join(
        f'<option value="{s}"></option>' for s in suggestions
    )
    return f'''
<div class="widget" data-widget="chips">
    {wv(name)}
    <div class="chip-box" aria-live="polite"></div>
    <div style="display:flex; gap:8px; margin-top:6px;">
        <input class="chip-input" type="text"
            aria-label="Add skill" list="{name}_suggestions">
        <datalist id="{name}_suggestions">{datalist}</datalist>
        <button type="button" class="chip-add">Add</button>
    </div>
    <div class="hint">Add at least {minimum} skills, then remove one to test deletion.</div>
</div>'''


def slider_widget(name: str, minimum: int, maximum: int, default: int,
                  suffix: str) -> str:
    return f'''
<div class="widget" data-widget="slider">
    {wv(name)}
    <input type="range" min="{minimum}" max="{maximum}"
        value="{default}" data-default="{default}"
        aria-label="{name.replace('_', ' ')}"
        oninput="this.closest('.field').querySelector('.slider-out').textContent = this.value + ' {suffix}'; this.closest('.widget').querySelector('.wv').value = this.value;">
    <div>Selected: <span class="slider-out">{default} {suffix}</span></div>
</div>'''


def stepper_widget(name: str, minimum: int, maximum: int, start: int) -> str:
    return f'''
<div class="widget" data-widget="stepper" data-min="{minimum}"
    data-max="{maximum}" data-start="{start}">
    {wv(name)}
    <div style="display:flex; align-items:center; gap:12px;">
        <button type="button" class="step-dec"
            aria-label="Decrease">&minus;</button>
        <span class="step-value">{start}</span>
        <button type="button" class="step-inc"
            aria-label="Increase">+</button>
    </div>
</div>'''


def stars_widget(name: str) -> str:
    stars = "".join(
        f'<button type="button" class="star" aria-label="{i} star"'
        f' data-value="{i}">&#9733;</button>'
        for i in range(1, 6)
    )
    return f'''
<div class="widget" data-widget="stars">
    {wv(name)}
    <div>{stars}</div>
</div>'''


def ranking_widget(name: str, items: list[str]) -> str:
    rows = "".join(
        f'<li class="rank-item" data-value="{item}">'
        f'<span class="rank-no"></span>'
        f'<span class="rank-label">{item}</span>'
        f'<button type="button" class="rank-up"'
        f' aria-label="Move {item} up">&#9650;</button>'
        f'<button type="button" class="rank-down"'
        f' aria-label="Move {item} down">&#9660;</button>'
        f'</li>'
        for item in items
    )
    return f'''
<div class="widget" data-widget="ranking">
    {wv(name)}
    <ol class="rank-list" style="list-style:none; padding:0;">{rows}</ol>
    <div class="hint">Rank at least one change: the initial order is pre-filled.</div>
</div>'''


def dependent_widget(name: str, data: dict) -> str:
    source = json.dumps(data).replace('"', '&quot;')
    return f'''
<div class="widget" data-widget="dependent" data-source="{source}">
    {wv(name)}
    <div class="field" style="margin-bottom:8px;">
        <label for="{name}_country">Country</label>
        <select id="{name}_country" class="dep-country"></select>
    </div>
    <div class="field" style="margin-bottom:8px;">
        <label for="{name}_state">State / Province</label>
        <select id="{name}_state" class="dep-state"></select>
    </div>
    <div class="field" style="margin-bottom:8px;">
        <label for="{name}_city">City</label>
        <select id="{name}_city" class="dep-city"></select>
    </div>
</div>'''


def autocomplete_widget(name: str, label: str, options: list[str]) -> str:
    source = json.dumps(options).replace('"', '&quot;')
    return f'''
<div class="widget" data-widget="autocomplete" data-options="{source}">
    {wv(name)}
    <div class="ac-wrap">
        <input class="ac-input" type="text" autocomplete="off"
            aria-label="{label}" placeholder="Start typing...">
        <div class="ac-list"></div>
    </div>
</div>'''


def iframe_widget(name: str, fields_html: str) -> str:
    doc = f'''<!DOCTYPE html>
<html><head><meta charset=&quot;UTF-8&quot;><style>
body {{ font-family: Arial, sans-serif; margin: 12px; }}
label {{ display:block; font-weight:600; margin-top:10px; }}
input, select {{ width: 95%; padding: 6px; margin-top: 4px; }}
button {{ margin-top: 14px; padding: 8px 16px; }}
#msg {{ color: #b00020; margin-top: 8px; }}
</style></head><body>
{fields_html}
<div id="msg"></div>
<button id="save" type="button">Save section</button>
<script>
document.getElementById("save").addEventListener("click", function () {{
    var ids = Array.prototype.slice.call(
        document.querySelectorAll("input,select")
    );
    for (var i = 0; i < ids.length; i++) {{
        if (!String(ids[i].value).trim()) {{
            document.getElementById("msg").textContent =
                "Fill every field in this section first.";
            return;
        }}
    }}
    parent.postMessage(
        {{ type: "section-complete", value: "section-saved" }}, "*"
    );
    document.getElementById("msg").textContent = "Section saved.";
}});
<\/script>
</body></html>'''
    doc_attr = doc.replace('"', '&quot;')
    return f'''
<div class="widget" data-widget="iframe">
    {wv(name)}
    <iframe title="Additional details" style="width:100%; height:260px;
        border:1px solid #888;" srcdoc="{doc_attr}"></iframe>
</div>'''


def field(label: str, control: str, *, required: bool = True,
          rule: str = "", hint: str = "", extra_class: str = "",
          delay_ms: int = 0, error_id: str = "", attrs: str = "") -> str:
    attrs_full = attrs
    if required:
        attrs_full += ' data-required="true"'
    if rule:
        attrs_full += f' data-rule="{rule}"'
    if delay_ms:
        attrs_full += f' data-delay-ms="{delay_ms}" data-hidden="true"'
        extra_class = (extra_class + " delayed").strip()
    attrs_str = f" {attrs_full.strip()}" if attrs_full.strip() else ""
    error = f' data-error-for="{error_id}"' if error_id else ""
    hint_html = f'<div class="hint">{hint}</div>' if hint else ""
    return f'''
<div class="field {extra_class}"{attrs_str}>
    <div class="q">{label}</div>
    {control}
    {hint_html}
    <div class="error"{error}></div>
</div>'''


def text_control(name: str, *, aria: str = "", placeholder: str = "",
                 type_: str = "text") -> str:
    aria_attr = f' aria-label="{aria}"' if aria else ""
    return (
        f'<input id="{name}" name="{name}" type="{type_}"'
        f'{aria_attr} placeholder="{placeholder}">'
    )


def select_control(name: str, options: list[str], *,
                   placeholder: str = "Select...") -> str:
    rows = "".join(f'<option value="{o}">{o}</option>' for o in options)
    return (
        f'<select id="{name}" name="{name}">'
        f'<option value="">{placeholder}</option>{rows}</select>'
    )


def radio_group(name: str, options: list[str], *, legend: str = "") -> str:
    rows = "".join(
        f'<label><input type="radio" name="{name}"'
        f' value="{o}"> {o}</label>'
        for o in options
    )
    if legend:
        return f'<fieldset><legend>{legend}</legend>{rows}</fieldset>'
    return f'<div class="radio-group">{rows}</div>'


def checkbox_control(name: str, label: str) -> str:
    return (
        f'<div class="checkbox-group"><label>'
        f'<input type="checkbox" id="{name}" name="{name}">'
        f' {label}</label></div>'
    )


def textarea_control(name: str, *, maxlength: int = 0,
                     counter: bool = False) -> str:
    max_attr = f' maxlength="{maxlength}"' if maxlength else ""
    counter_html = ""
    if counter:
        counter_html = (
            f'<div class="hint"><span id="{name}_count">0</span>'
            f'/{maxlength} characters</div>'
        )
    return (
        f'<textarea id="{name}" name="{name}" rows="4"{max_attr}>'
        f'</textarea>{counter_html}'
    )


def file_control(name: str, accept: str) -> str:
    return f'<input id="{name}" name="{name}" type="file" accept="{accept}">'


def page(inner: str) -> str:
    return f'<div class="form-page">{inner}</div>'


def build_html(title: str, pages: list[str], extra_js: str = "") -> str:
    pages_html = "\n".join(pages)
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>{CSS}</style>
</head>
<body>
<h1>{title}</h1>
<form id="application-form">
{pages_html}
<div class="actions">
    <button type="button" id="back-button">Back</button>
    <button type="button" id="next-button">Next</button>
    <button type="button" id="review-button">Review</button>
    <button type="button" id="submit-button">Submit application</button>
</div>
<div id="status"></div>
</form>
<script>
{RUNTIME}
{extra_js}
// live character counters
document.querySelectorAll("textarea[maxlength]").forEach(function (ta) {{
    var counter = document.getElementById(ta.id + "_count");
    if (counter) {{
        var update = function () {{ counter.textContent = String(ta.value.length); }};
        ta.addEventListener("input", update);
        update();
    }}
}});
</script>
</body>
</html>'''


# ============================================================
# Fixture definitions
# ============================================================

DEPS = {
    "India": {
        "Chhattisgarh": ["Bhilai", "Raipur"],
        "Karnataka": ["Bengaluru", "Mysuru"],
        "Maharashtra": ["Pune", "Mumbai"],
    },
    "United States": {
        "California": ["San Francisco", "San Jose"],
        "Washington": ["Seattle", "Redmond"],
    },
    "Germany": {
        "Bavaria": ["Munich", "Nuremberg"],
        "Berlin": ["Berlin"],
    },
}

UNIVERSITIES = [
    "Indian Institute of Technology Bhilai",
    "Indian Institute of Technology Bombay",
    "Indian Institute of Technology Delhi",
    "National Institute of Technology Raipur",
    "Birla Institute of Technology and Science Pilani",
    "Massachusetts Institute of Technology",
    "Stanford University",
    "University of Oxford",
]

SKILL_SUGGESTIONS = [
    "Python", "JavaScript", "TypeScript", "React", "Playwright",
    "SQL", "Docker", "Kubernetes", "Go", "Rust",
]


def fixture_calendar() -> tuple[str, list[str]]:
    title = "Calendar and scheduling application"
    p1 = page(
        field("First name", text_control("first_name"))
        + field("Last name", text_control("last_name"))
        + field("Email address", text_control("email", type_="email"),
                rule="email")
        + field(
            "Date of birth (pick from the calendar widget)",
            calendar_widget("dob_pick", 2000, 0)
            + '<div class="hint">Open the calendar and pick a day.'
            ' Use the arrows to change months.</div>',
        )
        + field(
            "Earliest start date",
            text_control("start_date", type_="date"),
            hint="Native date input; must be within 2026.",
        )
    )
    p2 = page(
        field(
            "Choose an interview slot (day and time)",
            timeslot_widget(
                "interview_slot",
                ["Mon 24 Aug", "Tue 25 Aug", "Wed 26 Aug"],
                ["10:00", "13:30", "16:00"],
            ),
        )
        + field(
            "Preferred interview duration",
            select_control("interview_duration",
                           ["30 minutes", "45 minutes", "60 minutes"]),
        )
        + field(
            "Anything we should know about your availability?",
            textarea_control("availability_notes"),
            required=False,
        )
    )
    return title, [p1, p2]


def fixture_chips() -> tuple[str, list[str]]:
    title = "Skills and preferences application"
    p1 = page(
        field("Full name", text_control("full_name"))
        + field(
            "Technical skills (add at least 4)",
            chip_widget("skills", 4, SKILL_SUGGESTIONS),
            rule="mincount:4",
        )
        + field(
            "Now trim to exactly 3 core skills",
            chip_widget("core_skills", 3, ["Python", "Go", "Rust"]),
            rule="exactcount:3",
            hint="This second list must contain EXACTLY 3 entries.",
        )
    )
    p2 = page(
        field(
            "I agree to the processing of my data (toggle the switch)",
            '<div class="switch">'
            '<input type="checkbox" id="gdpr_toggle" name="gdpr_toggle">'
            '<span class="track"></span></div>',
            rule="checked",
        )
        + field(
            "Describe a project you are proud of (max 300 chars)",
            textarea_control("project_description", maxlength=300,
                             counter=True),
            rule="minlen:50",
        )
        + field("Notice period",
                select_control("notice_period",
                               ["Immediate", "2 weeks", "1 month",
                                "3 months"]))
    )
    return title, [p1, p2]


def fixture_slider_stepper() -> tuple[str, list[str]]:
    title = "Experience calibration form"
    p1 = page(
        field("Candidate name", text_control("candidate_name"))
        + field(
            "Overall professional experience",
            slider_widget("experience_years", 0, 20, 0, "years"),
            rule="moved",
            hint="Move the slider off the default 0.",
        )
        + field(
            "How many references are you providing?",
            stepper_widget("reference_count", 1, 5, 1),
        )
        + field(
            "Rate your interest in this role (1-5 stars)",
            stars_widget("interest_rating"),
        )
    )
    p2 = page(
        field("Current employer", text_control("current_employer"))
        + field("Current role", text_control("current_role"))
        + field(
            "Expected annual compensation (USD)",
            text_control("expected_salary", type_="number"),
        )
        + field("Willing to relocate?",
                radio_group("relocate", ["Yes", "No"],
                            legend="Relocation"))
    )
    return title, [p1, p2]


def fixture_ranking() -> tuple[str, list[str]]:
    title = "Team placement questionnaire"
    p1 = page(
        field("Applicant name", text_control("applicant_name"))
        + field(
            "Rank your preferred teams (most preferred first)",
            ranking_widget(
                "team_ranking",
                ["Platform", "Payments", "Growth", "Mobile", "Data"],
            ),
            hint="Use the arrows; the value updates automatically.",
        )
        + field(
            "Where are you currently based?",
            dependent_widget("current_location", DEPS),
            hint="Country, then state, then city become available"
                 " progressively.",
        )
    )
    p2 = page(
        field("Willing to work from office?",
              radio_group("office", ["Fully remote", "Hybrid",
                                     "On-site"]))
        + field("Earliest joining date",
                text_control("joining_date", type_="date"))
        + field("Portfolio URL",
                text_control("portfolio_url", type_="url"),
                required=False)
    )
    return title, [p1, p2]


def fixture_autocomplete() -> tuple[str, list[str]]:
    title = "Education verification form"
    p1 = page(
        field("Full name", text_control("full_name"))
        + field(
            "University (type to filter the list)",
            autocomplete_widget("university", "University",
                                UNIVERSITIES),
        )
        + field("Degree", select_control(
            "degree",
            ["Bachelor of Technology", "Bachelor of Science",
             "Master of Technology", "Master of Science", "PhD"],
        ))
        + field("Field of study", text_control("field_of_study"))
    )
    p2 = page(
        field("Access check: what is 17 - 9?",
              text_control("math_answer", aria="Math answer",
                           placeholder="Numeric answer"),
              rule="exact:8")
        + field("Choose a new password (min 8 chars)",
                text_control("new_password", type_="password"),
                rule="minlen:8")
        + field("Confirm password",
                text_control("confirm_password", type_="password"),
                rule="match:new_password")
        + field("I verify the information is accurate",
                checkbox_control("verify_acc", "Yes, I verify"),
                rule="checked")
    )
    return title, [p1, p2]


def fixture_iframe() -> tuple[str, list[str]]:
    title = "Embedded section application"
    inner_fields = '''
<label for="inner_first">First name (inside iframe)</label>
<input id="inner_first" type="text">
<label for="inner_last">Last name (inside iframe)</label>
<input id="inner_last" type="text">
<label for="inner_role">Role applied for</label>
<select id="inner_role">
    <option value="">Select...</option>
    <option>Backend Engineer</option>
    <option>Frontend Engineer</option>
    <option>QA Engineer</option>
</select>
'''
    p1 = page(
        field("Email address", text_control("email", type_="email"),
              rule="email")
        + field("Phone number", text_control("phone", type_="tel"),
                rule="digits:10")
        + field(
            "Additional details (embedded section)",
            iframe_widget("embedded_section", inner_fields),
            hint="Fill and save the embedded section to continue.",
        )
    )
    p2 = page(
        field("Current city", text_control("current_city"))
        + field("Total experience (years)",
                text_control("total_experience", type_="number"))
        + field("Why this role?",
                textarea_control("why_role"), rule="minlen:30")
    )
    return title, [p1, p2]


def fixture_delayed_conditional() -> tuple[str, list[str]]:
    title = "Dynamic eligibility questionnaire"
    p1 = page(
        field("Full name", text_control("full_name"))
        + field("Email address", text_control("email", type_="email"),
                rule="email")
        + field(
            "This field appears after a short delay",
            text_control("delayed_referral", aria="Referral code"),
            required=False,
            delay_ms=700,
        )
    )
    p2 = page(
        field(
            "Will you now or in the future require work sponsorship?",
            radio_group("needs_sponsorship", ["Yes", "No"]),
        )
        + field(
            "Which visa type would you need?",
            select_control("visa_type",
                           ["H-1B", "L-1", "O-1", "Other"]),
            required=True,
            extra_class="delayed",
            attrs=('data-widget="conditional"'
                   ' data-trigger="needs_sponsorship"'
                   ' data-value="Yes"'),
        )
        + field("Are you over 18?",
                radio_group("adult", ["Yes", "No"],
                            legend="Age confirmation"))
    )
    return title, [p1, p2]


def fixture_validation() -> tuple[str, list[str]]:
    title = "Strict validation application"
    p1 = page(
        field("Email address", text_control("email", type_="email"),
              rule="email")
        + field("Confirm email address",
                text_control("confirm_email", type_="email"),
                rule="email;match:email")
        + field("Mobile phone (exactly 10 digits)",
                text_control("phone", type_="tel"),
                rule="digits:10")
        + field("ZIP / PIN code (6 digits)",
                text_control("zipcode"),
                rule="digits:6")
    )
    p2 = page(
        field("Create passphrase (min 10 chars)",
              text_control("passphrase", type_="password"),
              rule="minlen:10")
        + field("Repeat passphrase",
                text_control("repeat_passphrase", type_="password"),
                rule="match:passphrase")
        + field("Cover letter (min 80 characters)",
                textarea_control("cover_letter"),
                rule="minlen:80")
        + field("Upload your resume (PDF)",
                file_control("resume", "application/pdf"))
    )
    return title, [p1, p2]


def fixture_likert() -> tuple[str, list[str]]:
    title = "Working style assessment"
    statements = [
        "I enjoy debugging production incidents",
        "I prefer written communication over meetings",
        "I am comfortable with on-call rotations",
        "I like mentoring junior engineers",
    ]
    options = ["Strongly disagree", "Disagree", "Neutral", "Agree",
               "Strongly agree"]
    header = "".join(
        f"<th>{o}</th>" for o in options
    )
    rows = ""
    for index, statement in enumerate(statements):
        cells = "".join(
            f'<td><input type="radio" name="likert_{index}"'
            f' value="{o}" aria-label="{statement}: {o}"></td>'
            for o in options
        )
        rows += f"<tr><td>{statement}</td>{cells}</tr>"
    p1 = page(
        field("Candidate name", text_control("candidate_name"))
        + field(
            "Rate each statement",
            f'<table class="grid"><thead><tr><th>Statement</th>'
            f'{header}</tr></thead><tbody>{rows}</tbody></table>',
        )
    )
    p2 = page(
        field("How did you hear about us?",
              select_control("source", ["LinkedIn", "Referral",
                                        "Job board", "Company site"]))
        + field("Referral name (if any)",
                text_control("referral_name"), required=False)
        + field("Anything else?",
                textarea_control("anything_else"), required=False)
    )
    return title, [p1, p2]


def fixture_mega() -> tuple[str, list[str]]:
    title = "Graduate program mega application"
    p1 = page(
        field("First name", text_control("first_name"))
        + field("Last name", text_control("last_name"))
        + field("Email", text_control("email", type_="email"),
                rule="email")
        + field("Phone (10 digits)", text_control("phone", type_="tel"),
                rule="digits:10")
    )
    p2 = page(
        field("Date of birth (calendar widget)",
              calendar_widget("dob", 2002, 4))
        + field("University (autocomplete)",
                autocomplete_widget("university", "University",
                                    UNIVERSITIES))
        + field("Graduation year",
                select_control("grad_year",
                               ["2025", "2026", "2027", "2028"]))
        + field("CGPA (out of 10)", text_control("cgpa", type_="number"))
    )
    p3 = page(
        field("Skills (add at least 3)",
              chip_widget("skills", 3, SKILL_SUGGESTIONS),
              rule="mincount:3")
        + field("Relocate to any office?",
                dependent_widget("office_location", DEPS))
        + field("Interest in the program (stars)",
                stars_widget("interest"))
    )
    p4 = page(
        field("Why should we hire you? (min 60 chars)",
              textarea_control("why_hire"), rule="minlen:60")
        + field("Upload resume (PDF)",
                file_control("resume", "application/pdf"))
        + field("I accept the program terms",
                checkbox_control("terms", "I accept"),
                rule="checked")
    )
    return title, [p1, p2, p3, p4]


FIXTURES = [
    ("calendar_datepicker", fixture_calendar),
    ("chips_multiselect", fixture_chips),
    ("slider_stepper_stars", fixture_slider_stepper),
    ("ranking_dependent", fixture_ranking),
    ("autocomplete_math", fixture_autocomplete),
    ("iframe_embedded", fixture_iframe),
    ("delayed_conditional", fixture_delayed_conditional),
    ("validation_gauntlet", fixture_validation),
    ("likert_grid", fixture_likert),
    ("mega_widget_mix", fixture_mega),
]


# ============================================================
# Main
# ============================================================


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    created = []
    for offset, (name, builder) in enumerate(FIXTURES):
        form_id = START_ID + offset
        title, pages = builder()
        html = build_html(title, pages)
        filename = f"form_{form_id:03d}_{name}.html"
        path = OUTPUT_DIR / filename
        path.write_text(html, encoding="utf-8")
        created.append(filename)
        print(f"[fixtures] wrote {filename}")
    print(f"[fixtures] {len(created)} fixtures written to {OUTPUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
