"""Hiring-manager and technical-recruiter discovery subsystem.

Discovers, validates, ranks, stores and exports professional contacts
(hiring managers, engineering leaders, technical recruiters) working at
software companies of a configurable size.

Compliance contract (see ``apps/leadgen/sources/base.py``):

* only authorized, explicitly configured sources are queried;
* no profile scraping, no search-result-limit bypass, no CAPTCHA
  evasion, no bulk automated messaging;
* every record keeps provenance and a permission basis;
* a source that does not authorize bulk extraction is used through a
  manual import workflow only.
"""

default_app_config = "apps.leadgen.apps.LeadgenConfig"
