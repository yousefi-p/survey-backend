from django.contrib import admin
from django.utils import timezone
from .models import DeviceInfo, Contributor, OTPVerification


@admin.register(DeviceInfo)
class DeviceInfoAdmin(admin.ModelAdmin):
    list_display = ['name', 'device_type', 'os_name', 'browser_name', 'ip_address', 'created_at']
    list_filter = ['device_type', 'os_name', 'browser_name', 'created_at']
    search_fields = ['name', 'device_id', 'ip_address']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']


@admin.register(Contributor)
class ContributorAdmin(admin.ModelAdmin):
    list_display = ['phone_number', 'is_phone_verified', 'verified_at', 'device_info', 'created_at']
    list_filter = ['is_phone_verified', 'created_at', 'verified_at']
    search_fields = ['phone_number']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('اطلاعات کاربر', {
            'fields': ('phone_number', 'device_info')
        }),
        ('وضعیت تایید', {
            'fields': ('is_phone_verified', 'verified_at')
        }),
        ('تاریخ‌ها', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(OTPVerification)
class OTPVerificationAdmin(admin.ModelAdmin):
    list_display = ['phone_number', 'otp_code', 'is_verified', 'attempts', 'expires_at', 'created_at']
    list_filter = ['is_verified', 'created_at', 'expires_at']
    search_fields = ['phone_number']
    readonly_fields = ['created_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('اطلاعات OTP', {
            'fields': ('phone_number', 'otp_code')
        }),
        ('وضعیت', {
            'fields': ('is_verified', 'attempts', 'expires_at')
        }),
        ('تاریخ‌ها', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.order_by('-created_at')
    
    def has_change_permission(self, request, obj=None):
        # Allow viewing but limit editing of sensitive OTP data
        if obj and obj.is_verified:
            return False
        return super().has_change_permission(request, obj)
