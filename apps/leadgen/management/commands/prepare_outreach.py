"""Prepare individualized outreach drafts (never sends anything).

    python manage.py prepare_outreach --limit 50
    python manage.py prepare_outreach --out data/leadgen_exports/outreach_drafts.json
    python manage.py prepare_outreach --verified-only --persona tier_a_direct_technical_hiring

The command produces drafts for the operator to review and send
manually through an authorized channel.  There is no bulk-send path.

By default a draft is produced for the contacts whose persona was
established (Tier A/B/C) — the people the system identified as
relevant.  ``--all-statuses`` includes the unclassified records and
``--verified-only`` restricts the run to contacts that passed
validation.
"""

from __future__ import annotations

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.leadgen.cli import add_limit_argument, ensure_output_dir, split_list
from apps.leadgen.models import Contact
from apps.leadgen.outreach import ApplicantContext, draft_outreach_batch


#: Personas that make a contact relevant for outreach.
RELEVANT_PERSONAS = (
    "tier_a_direct_technical_hiring",
    "tier_b_technical_recruitment",
    "tier_c_leadership",
)


class Command(BaseCommand):
    help = "Prepare message drafts for the contacts that may be contacted."

    def add_arguments(self, parser):
        add_limit_argument(parser)
        parser.add_argument("--output-dir", default="data/leadgen_exports")
        parser.add_argument("--name", default="outreach_drafts.json")
        parser.add_argument(
            "--no-save",
            action="store_true",
            help="Do not move the contacts into the 'message drafted' state.",
        )
        parser.add_argument(
            "--all-statuses",
            action="store_true",
            help="Also draft for contacts whose persona is not established.",
        )
        parser.add_argument(
            "--verified-only",
            action="store_true",
            help="Only draft for contacts that passed validation.",
        )
        parser.add_argument(
            "--personas",
            default=None,
            help="Comma separated personas to draft for.",
        )
        parser.add_argument(
            "--min-lead-score",
            type=float,
            default=None,
            help="Only draft for contacts at or above this lead score.",
        )

    def handle(self, *args, **options):
        limit = options.get("limit")
        queryset = Contact.objects.filter(opt_out=False, do_not_contact=False)
        if not options.get("all_statuses"):
            queryset = queryset.filter(persona_category__in=RELEVANT_PERSONAS)
        else:
            queryset = queryset.filter(
                persona_category__in=RELEVANT_PERSONAS + ("unclassified",)
            )
        personas = split_list(options.get("personas"))
        if personas:
            unknown = [item for item in personas if item not in RELEVANT_PERSONAS]
            if unknown:
                raise CommandError(
                    f"unknown persona(s): {', '.join(unknown)} "
                    f"(known: {', '.join(RELEVANT_PERSONAS)})"
                )
            queryset = queryset.filter(persona_category__in=personas)
        if options.get("verified_only"):
            queryset = queryset.filter(verification_status="verified")
        if options.get("min_lead_score") is not None:
            queryset = queryset.filter(lead_score__gte=options["min_lead_score"])

        contacts = list(queryset.order_by("-lead_score", "full_name"))
        if limit:
            contacts = contacts[:limit]
        applicant = ApplicantContext.load()
        drafts = draft_outreach_batch(
            contacts, applicant=applicant, limit=limit, save=not options["no_save"]
        )
        output_dir = ensure_output_dir(options["output_dir"])
        path = Path(output_dir) / options["name"]
        with path.open("w", encoding="utf-8") as handle:
            json.dump(
                [draft.to_dict() for draft in drafts], handle, ensure_ascii=False, indent=2
            )
        self.stdout.write(
            f"drafts={len(drafts)} file={path} "
            f"(drafts are for manual review; nothing was sent)"
        )
