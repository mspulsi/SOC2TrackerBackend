from django.contrib import admin
from .models import ComplianceCheck, CompanyCheckResult


@admin.register(ComplianceCheck)
class ComplianceCheckAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'integration', 'is_active')
    list_filter = ('integration', 'is_active')
    search_fields = ('id', 'name', 'description')


@admin.register(CompanyCheckResult)
class CompanyCheckResultAdmin(admin.ModelAdmin):
    list_display = ('company', 'compliance_check', 'status', 'last_run', 'acknowledged_by')
    list_filter = ('status', 'compliance_check__integration')
    search_fields = ('company__name', 'compliance_check__name')
