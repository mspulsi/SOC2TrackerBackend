from django.contrib import admin
from .models import Integration, CompanyIntegration, SyncJob


@admin.register(Integration)
class IntegrationAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'category', 'is_active')
    list_filter = ('category', 'is_active')
    search_fields = ('id', 'name')


@admin.register(CompanyIntegration)
class CompanyIntegrationAdmin(admin.ModelAdmin):
    list_display = ('company', 'integration', 'status', 'last_sync', 'updated_at')
    list_filter = ('status', 'integration')
    search_fields = ('company__name', 'integration__name')


@admin.register(SyncJob)
class SyncJobAdmin(admin.ModelAdmin):
    list_display = ('id', 'company_integration', 'status', 'started_at', 'completed_at')
    list_filter = ('status',)
