from __future__ import annotations

from pathlib import Path


def test_runtime_browser_launch_apis_are_confined_to_manager():
    root = Path(__file__).resolve().parents[2]
    blocked = (
        "launch_" + "persistent_context",
        "." + "launch(",
        "connect_" + "over_cdp",
        "chromium." + "launch",
    )
    excluded = {".git", "venv", ".venv", "node_modules"}
    offenders = []
    for path in root.rglob("*.py"):
        relative = path.relative_to(root)
        if path.name == "manager.py" and relative.parts[:2] == ("apps", "browser"):
            continue
        if any(part in excluded for part in relative.parts):
            continue
        source = path.read_text(encoding="utf-8", errors="replace")
        if any(token in source for token in blocked):
            offenders.append(relative.as_posix())
    assert not offenders, "Browser launch APIs found outside manager.py: " + ", ".join(offenders)
