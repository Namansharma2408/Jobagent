"""Hiring decision-maker discovery.

The package turns *authorized* result pages into qualified, explainable
profiles:

* :mod:`apps.outreach.discovery.parser` - the result-card parser (one
  profile URL belongs to one card; a mutual connection is never the name
  of a result);
* :mod:`apps.outreach.discovery.roles` - the configurable role taxonomy
  (Priority A/B/C plus the exclusions);
* :mod:`apps.outreach.discovery.scoring` - the deterministic score with
  its explanation;
* :mod:`apps.outreach.discovery.sources` - the authorized sources;
* :mod:`apps.outreach.discovery.worker` - the resumable worker;
* :mod:`apps.outreach.discovery.store` - the persistence in the existing
  lead generation database;
* :mod:`apps.outreach.discovery.cli` - the command line interface.

Discovery only: nothing in this package sends a message, requests a
connection or changes an outreach status.
"""

from __future__ import annotations

__all__ = [
    "config",
    "errors",
    "parser",
    "roles",
    "scoring",
    "sources",
    "store",
    "worker",
]
