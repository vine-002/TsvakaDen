from django.contrib import admin
from django.urls import reverse
from .models import Profile
from django.utils.html import format_html


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'verification_status', 'contact_number']
    list_filter = ['role', 'verification_status']
    search_fields = ['user__username', 'user__email']

    fieldsets = (
        ('User Info', {
            'fields': ('user', 'role', 'contact_number', 'academic_level')
        }),
        ('Verification', {
            'fields': ('verification_status', 'verification_note', 'national_id_link', 'water_bill_link')
        }),
        ('Student Preferences', {
            'fields': ('desired_price_min', 'desired_price_max', 'desired_location', 'distance_from_campus'),
            'classes': ('collapse',)
        }),
    )

    readonly_fields = ['national_id_link', 'water_bill_link']

    def national_id_link(self, obj):
        if obj.national_id:
            url = reverse('accounts:view_verification_document', args=[obj.id, 'national_id'])
            return format_html('<a href="{}" target="_blank">View National ID</a>', url)
        return 'Not uploaded'
    national_id_link.short_description = 'National ID'

    def water_bill_link(self, obj):
        if obj.water_bill:
            url = reverse('accounts:view_verification_document', args=[obj.id, 'water_bill'])
            return format_html('<a href="{}" target="_blank">View Water Bill</a>', url)
        return 'Not uploaded'
    water_bill_link.short_description = 'Water Bill'

    actions = ['approve_landlords', 'reject_landlords']

    def approve_landlords(self, request, queryset):
        updated = queryset.filter(role='landlord').update(verification_status='verified')
        self.message_user(request, f"{updated} landlord(s) approved.")
    approve_landlords.short_description = "✅ Approve selected landlords"

    def reject_landlords(self, request, queryset):
        updated = queryset.filter(role='landlord').update(verification_status='rejected')
        self.message_user(request, f"{updated} landlord(s) rejected.")
    reject_landlords.short_description = "❌ Reject selected landlords"
