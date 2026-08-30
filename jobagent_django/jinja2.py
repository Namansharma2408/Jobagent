"""Shared Jinja2 environment for JobAgent pages.

Every template receives ``url`` (``django.urls.reverse``) and ``static``
as globals so pages never hard-code paths.
"""

from __future__ import annotations

from django.templatetags.static import static
from django.urls import reverse


def environment(**options):
    from jinja2 import Environment

    env = Environment(**options)
    env.globals.update({"static": static, "url": reverse})
    return env
