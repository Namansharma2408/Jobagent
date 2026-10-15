from django.contrib import admin

from apps.discovery.models import (
    ATSCompany,
    DiscoveredJob,
    DiscoveryRun,
    JobDiscoverySource,
    JobSnapshot,
    JobSource,
)

admin.site.register(DiscoveredJob)
admin.site.register(JobSnapshot)
admin.site.register(DiscoveryRun)
admin.site.register(JobDiscoverySource)
admin.site.register(ATSCompany)
admin.site.register(JobSource)
