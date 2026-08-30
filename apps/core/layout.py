"""Filesystem layout shared by the dashboard-layer apps.

Mirrors the legacy ``dashboard/app.py`` constants so every ported view
reads/writes the exact same files the agent core uses.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

APPLIED_LOG = ROOT / "data" / "applied_jobs.json"
OUTREACH_LOG = ROOT / "data" / "outreach_log.json"
LOGS_DIR = ROOT / "logs"
CONFIG_DIR = ROOT / "config"
KNOWLEDGE_PATH = CONFIG_DIR / "knowledge.json"
SEMANTIC_INDEX_PATH = CONFIG_DIR / "semantic_index.json"
BACKUP_DIR = CONFIG_DIR / "backups"

AVAILABLE_BOARDS = ["linkedin", "glassdoor", "indeed", "wellfound", "ats"]

VALID_JOB_TYPES = [
    "Full-time",
    "Part-time",
    "Contract",
    "Internship",
    "Temporary",
    "Volunteer",
    "Freelance",
]
