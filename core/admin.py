from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Company, IntakeData


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('email', 'company', 'is_staff', 'is_active')
    list_filter = ('is_staff', 'is_active', 'company')
    search_fields = ('email',)
    ordering = ('email',)
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {'fields': ('first_name', 'last_name')}),
        ('Company', {'fields': ('company',)}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2', 'company'),
        }),
    )


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at', 'updated_at')
    search_fields = ('name',)


@admin.register(IntakeData)
class IntakeDataAdmin(admin.ModelAdmin):
    list_display = ('company', 'soc2_type', 'target_completion_date', 'created_at')
    list_filter = ('soc2_type',)
    search_fields = ('company__name',)
