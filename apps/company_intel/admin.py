from django.contrib import admin

from apps.company_intel.models import (
    CompanyEmployment,
    CompanyEnrichment,
    CompanyJobOpportunity,
    CompanyQualification,
    CompanyScoreHistory,
    CompanySignal,
    CompanySource,
    CompanySourceRecord,
    CompanyTargetingEvent,
    CompanyTargetingRun,
    JobSourceReference,
    OutreachCompanyAssociation,
)


@admin.register(CompanySource)
class CompanySourceAdmin(admin.ModelAdmin):
    list_display = (
        "provider",
        "name",
        "source_type",
        "enabled",
        "health_status",
        "priority",
        "last_success_at",
        "consecutive_failures",
    )
    list_filter = ("enabled", "health_status", "provider")
    search_fields = ("name", "provider", "title")
    readonly_fields = ("last_success_at", "last_failure_at", "created_at", "updated_at")


@admin.register(CompanySourceRecord)
class CompanySourceRecordAdmin(admin.ModelAdmin):
    list_display = (
        "company",
        "source",
        "source_record_id",
        "yc_batch",
        "is_hiring",
        "visible_jobs",
        "observed_at",
    )
    list_filter = ("source", "is_hiring", "yc_batch")
    search_fields = ("company__name", "source_record_id", "yc_slug", "yc_batch")
    raw_id_fields = ("company", "source")
    readonly_fields = ("first_seen_at", "last_seen_at", "observed_at")


@admin.register(CompanySignal)
class CompanySignalAdmin(admin.ModelAdmin):
    list_display = ("company", "kind", "confidence", "observed_at")
    list_filter = ("kind", "confidence")
    search_fields = ("company__name",)
    raw_id_fields = ("company", "source")


@admin.register(CompanyEnrichment)
class CompanyEnrichmentAdmin(admin.ModelAdmin):
    list_display = (
        "company",
        "status",
        "website_verified",
        "ats_provider",
        "ats_supported",
        "careers_url",
        "updated_at",
    )
    list_filter = ("status", "ats_provider", "ats_supported")
    search_fields = ("company__name", "website", "careers_url")
    raw_id_fields = ("company",)
    readonly_fields = ("started_at", "finished_at", "created_at", "updated_at")


@admin.register(CompanyJobOpportunity)
class CompanyJobOpportunityAdmin(admin.ModelAdmin):
    list_display = (
        "company",
        "title",
        "status",
        "remote",
        "employment_type",
        "last_seen_at",
    )
    list_filter = ("status", "remote", "employment_type")
    search_fields = ("company__name", "title")
    raw_id_fields = ("company",)


@admin.register(JobSourceReference)
class JobSourceReferenceAdmin(admin.ModelAdmin):
    list_display = ("opportunity", "provider", "external_job_id", "seen_at")
    list_filter = ("provider",)
    search_fields = ("opportunity__title", "external_job_id")
    raw_id_fields = ("opportunity", "discovered_job")


@admin.register(CompanyQualification)
class CompanyQualificationAdmin(admin.ModelAdmin):
    list_display = ("company", "status", "score", "scored_at")
    list_filter = ("status",)
    search_fields = ("company__name",)
    raw_id_fields = ("company",)
    readonly_fields = ("scored_at",)


@admin.register(CompanyEmployment)
class CompanyEmploymentAdmin(admin.ModelAdmin):
    list_display = (
        "company",
        "contact",
        "role_category",
        "source",
        "confidence",
        "is_current",
        "observed_at",
    )
    list_filter = ("role_category", "source", "is_current")
    search_fields = ("company__name", "contact__full_name")
    raw_id_fields = ("company", "contact")
    readonly_fields = ("created_at", "updated_at", "observed_at")


@admin.register(CompanyScoreHistory)
class CompanyScoreHistoryAdmin(admin.ModelAdmin):
    list_display = ("company", "score", "status", "trigger", "created_at")
    list_filter = ("status", "trigger")
    search_fields = ("company__name",)
    raw_id_fields = ("company",)


@admin.register(CompanyTargetingRun)
class CompanyTargetingRunAdmin(admin.ModelAdmin):
    list_display = ("company", "state", "status", "current_step", "updated_at")
    list_filter = ("state", "status")
    search_fields = ("company__name",)
    raw_id_fields = ("company",)
    readonly_fields = ("created_at", "updated_at", "started_at", "finished_at")


@admin.register(CompanyTargetingEvent)
class CompanyTargetingEventAdmin(admin.ModelAdmin):
    list_display = ("run", "step", "from_state", "to_state", "level", "created_at")
    list_filter = ("step", "level")
    search_fields = ("run__company__name",)
    raw_id_fields = ("run",)


@admin.register(OutreachCompanyAssociation)
class OutreachCompanyAssociationAdmin(admin.ModelAdmin):
    list_display = ("company", "contact", "strategy", "opportunity", "status", "created_at")
    list_filter = ("strategy", "status", "channel")
    search_fields = ("company__name", "contact__full_name")
    raw_id_fields = ("company", "contact", "opportunity")
