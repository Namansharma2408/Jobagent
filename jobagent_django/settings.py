"""
Django settings for the JobAgent project.

Layout notes:
- One SQLite database (``data/jobagent.db``) shared with the legacy
  SQLAlchemy layer in ``apps.knowledge.db``. JobAgent domain tables are
  declared ``managed = False`` in the apps and pinned to their existing
  names, so Django never rewrites them; only Django's own tables (admin,
  auth, sessions, migrations) are created by ``manage.py migrate``.
- Two template engines are configured: the Django Template Language
  (required by ``django.contrib.admin``) and Jinja2 (used by application
  pages, per the migration directive).
"""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-jobagent-dev-key-not-for-production",
)

DEBUG = os.environ.get("DJANGO_DEBUG", "1").lower() in {"1", "true", "yes"}

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "*").split(",")
    if host.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # JobAgent domain apps
    "apps.questions",
    "apps.graph",
    "apps.applications",
    "apps.observability",
    "apps.ops",
    "apps.notifications",
    # Agent engine services (ported from the legacy core/ package)
    "apps.knowledge",
    "apps.forms",
    "apps.browser",
    "apps.authagent",
    "apps.jobboards",
    "apps.outreach",
    "apps.llm",
    # Django Admin API layer
    "apps.core",
    "apps.runs",
    "apps.configs",
    "apps.discovery",
    "apps.analytics",
    "apps.external_applications",
    "apps.profile",
    # Hiring-manager / technical-recruiter discovery subsystem
    "apps.leadgen",
    # Company intelligence / targeting (YC ecosystem first)
    "apps.company_intel",
    # Candidate intelligence & resume generation
    "apps.candidate_intelligence",
    "apps.application_intelligence",
    # Email discovery & enrichment
    "apps.email_discovery",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "jobagent_django.urls"

TEMPLATES = [
    {
        # Used by JobAgent application pages (.jinja2 templates), which
        # live in each app's ``jinja2/`` directory (Django's convention
        # for the Jinja2 engine). Listed first so ``render()`` prefers
        # it; the DTL backend below only ever sees admin/*.html names.
        "BACKEND": "django.template.backends.jinja2.Jinja2",
        "NAME": "jinja2",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "environment": "jobagent_django.jinja2.environment",
        },
    },
    {
        # Required by django.contrib.admin (scans ``templates/`` dirs).
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "jobagent_django.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "data" / "jobagent.db",
        "OPTIONS": {
            # The agent core keeps writing through SQLAlchemy from other
            # threads/processes; give concurrent writes headroom instead
            # of failing immediately on a locked database.
            "timeout": 20,
        },
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

# SQLAlchemy stored naive UTC datetimes; Django's SQLite backend likewise
# stores naive UTC strings when USE_TZ is on, so existing values compare
# correctly with anything Django writes.
USE_TZ = True

USE_I18N = True

STATIC_URL = "static/"

_STATIC_ROOT_DIR = BASE_DIR / "static"
STATICFILES_DIRS = [_STATIC_ROOT_DIR] if _STATIC_ROOT_DIR.is_dir() else []

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
