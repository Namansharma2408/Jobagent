from django.contrib import admin

from apps.leadgen.models import (
    Company,
    Contact,
    ContactSourceRecord,
    DiscoveryLedgerEntry,
    ReviewItem,
    SearchQueryRecord,
)


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "industry",
        "employee_count_exact",
        "size_band",
        "size_confidence",
        "country",
        "verification_status",
    )
    search_fields = ("name", "domain", "industry")
    list_filter = ("size_band", "size_confidence", "verification_status", "region")


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "current_job_title",
        "persona_category",
        "current_company_name",
        "contact_country",
        "lead_score",
        "verification_status",
        "outreach_status",
    )
    search_fields = ("full_name", "current_company_name", "linkedin_profile_url")
    list_filter = ("persona_category", "verification_status", "outreach_status", "contact_region")
    readonly_fields = ("first_discovered_at", "duplicate_group_id")


@admin.register(ContactSourceRecord)
class ContactSourceRecordAdmin(admin.ModelAdmin):
    list_display = ("source_name", "source_record_id", "permission_basis", "observed_at")
    list_filter = ("source_name", "permission_basis")


@admin.register(SearchQueryRecord)
class SearchQueryRecordAdmin(admin.ModelAdmin):
    list_display = (
        "source_name",
        "persona",
        "country",
        "status",
        "records_returned",
        "new_records",
        "last_run_at",
    )
    list_filter = ("source_name", "persona", "status")


@admin.register(DiscoveryLedgerEntry)
class DiscoveryLedgerEntryAdmin(admin.ModelAdmin):
    list_display = ("source_name", "executed_at", "status", "records_returned", "new_records")
    list_filter = ("source_name", "status")


@admin.register(ReviewItem)
class ReviewItemAdmin(admin.ModelAdmin):
    list_display = ("subject_type", "subject_id", "reason", "status", "created_at")
    list_filter = ("subject_type", "reason", "status")
