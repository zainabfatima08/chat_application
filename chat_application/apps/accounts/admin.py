from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import CustomUser, UserProfile, TokenBlacklist, LoginHistory, DeviceToken, UserPreference


@admin.register(CustomUser)
class CustomUserAdmin(BaseUserAdmin):

    list_display = ['username', 'email', 'first_name', 'last_name', 'is_online', 'last_seen', 'created_at']
    list_filter = ['is_online', 'is_verified', 'is_active', 'created_at']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    readonly_fields = ['last_seen', 'created_at', 'updated_at']

    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal Info', {'fields': ('first_name', 'last_name', 'email', 'phone', 'bio', 'avatar', 'date_of_birth')}),
        ('Status', {'fields': ('is_active', 'is_verified', 'is_online', 'last_seen')}),
        ('Permissions', {'fields': ('is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important Dates', {'fields': ('last_login', 'created_at', 'updated_at')}),
        ('Settings', {'fields': ('two_factor_enabled', 'notifications_enabled')}),
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):

    list_display = ['user', 'gender', 'location', 'company', 'theme', 'created_at']
    list_filter = ['gender', 'theme', 'language', 'created_at']
    search_fields = ['user__username', 'user__email', 'location', 'company']
    readonly_fields = ['created_at', 'updated_at']

    fieldsets = (
        ('User Info', {'fields': ('user',)}),
        ('Personal', {'fields': ('gender', 'location', 'website', 'company', 'job_title')}),
        ('Preferences', {'fields': ('theme', 'language', 'timezone')}),
        ('Privacy',
         {'fields': ('show_online_status', 'show_last_seen', 'allow_friend_requests', 'allow_group_invites')}),
        ('Notifications',
         {'fields': ('email_on_message', 'email_on_friend_request', 'push_notifications', 'sound_notifications')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )


@admin.register(TokenBlacklist)
class TokenBlacklistAdmin(admin.ModelAdmin):
    list_display = ['user', 'blacklisted_at', 'expires_at']
    list_filter = ['blacklisted_at', 'expires_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['blacklisted_at']


@admin.register(LoginHistory)
class LoginHistoryAdmin(admin.ModelAdmin):

    list_display = ['user', 'ip_address', 'device_type', 'logged_in_at', 'is_active']
    list_filter = ['device_type', 'is_active', 'logged_in_at']
    search_fields = ['user__username', 'ip_address', 'location']
    readonly_fields = ['logged_in_at']


@admin.register(DeviceToken)
class DeviceTokenAdmin(admin.ModelAdmin):
    list_display = ['user', 'device_type', 'device_name', 'is_active', 'last_used']
    list_filter = ['device_type', 'is_active', 'created_at']
    search_fields = ['user__username', 'device_name', 'token']
    readonly_fields = ['created_at', 'updated_at', 'last_used']


@admin.register(UserPreference)
class UserPreferenceAdmin(admin.ModelAdmin):
    list_display = ['user', 'show_typing_indicator', 'show_read_receipts', 'compact_mode']
    list_filter = ['show_typing_indicator', 'show_read_receipts', 'compact_mode']
    search_fields = ['user__username', 'user__email']
