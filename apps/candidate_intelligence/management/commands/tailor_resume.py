"""Build the per-job resume the application agent would upload.

Examples::

    python manage.py tailor_resume --discovered-job 2411
    python manage.py tailor_resume --jd-file jd.txt --title "AI Engineer" --company Acme
    python manage.py tailor_resume --discovered-job 2411 --show-diff

Only reorders ``data/resume.tex``; never rewrites text (ADR-0009).
"""

from __future__ import annotations

import difflib
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.application_intelligence.resume.latex_tailor import (
    candidate_years_from_facts,
    load_settings,
    tailor_resume_for_job,
)


class Command(BaseCommand):
    help = "Tailor data/resume.tex for one job (reorder-only) and report fit"

    def add_arguments(self, parser):
        parser.add_argument("--discovered-job", type=int, help="discovered_jobs.id to read title/company/JD from")
        parser.add_argument("--jd-file", type=str)
        parser.add_argument("--title", type=str, default="")
        parser.add_argument("--company", type=str, default="")
        parser.add_argument("--job-id", type=str, default="")
        parser.add_argument("--min-fit", type=float, default=None, help="override resume_tailoring.min_fit")
        parser.add_argument("--show-diff", action="store_true", help="print the reorder diff against the master")

    def handle(self, *args, **options):
        title, company, job_id = options["title"], options["company"], options["job_id"]
        if options["discovered_job"]:
            from django.db import connection

            with connection.cursor() as cursor:
                cursor.execute(
                    "select title, company, description from discovered_jobs where id = %s",
                    [options["discovered_job"]],
                )
                row = cursor.fetchone()
            if not row:
                raise CommandError(f"discovered_jobs.id={options['discovered_job']} not found")
            title, company, jd_text = title or row[0], company or row[1], row[2] or ""
            job_id = job_id or str(options["discovered_job"])
        elif options["jd_file"]:
            jd_text = Path(options["jd_file"]).read_text(encoding="utf-8")
        else:
            raise CommandError("give --discovered-job or --jd-file")

        settings = load_settings()
        if options["min_fit"] is not None:
            settings["min_fit"] = options["min_fit"]
        result = tailor_resume_for_job(
            title=title, company=company, jd_text=jd_text, job_id=job_id,
            candidate_years=candidate_years_from_facts(), settings=settings,
        )
        fit = result.fit or {}
        self.stdout.write(f"{title} @ {company}")
        self.stdout.write(f"  fit: {fit.get('score')} ({fit.get('band')})")
        self.stdout.write(f"  matched required: {', '.join(fit.get('matched_required', [])) or '-'}")
        self.stdout.write(f"  missing required: {', '.join(fit.get('missing_required', [])) or '-'}")
        self.stdout.write(f"  missing preferred: {', '.join(fit.get('missing_preferred', [])) or '-'}")
        for reason in fit.get("reasons", []):
            self.stdout.write(f"  note: {reason}")
        style = self.style.SUCCESS if result.tailored else self.style.WARNING
        self.stdout.write(style(f"  resume: {'TAILORED' if result.tailored else 'master'} — {result.reason}"))
        self.stdout.write(f"  pdf: {result.pdf_path}  ({result.seconds}s)")
        if options["show_diff"] and result.build_dir:
            master = Path(settings["master_tex"]).read_text(encoding="utf-8").splitlines()
            tailored = (Path(result.build_dir) / "resume.tex").read_text(encoding="utf-8").splitlines()
            for line in difflib.unified_diff(master, tailored, "master", "tailored", n=0, lineterm=""):
                self.stdout.write(line)
