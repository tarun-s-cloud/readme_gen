from django.contrib import admin
from .models import OAuthProvider, OAuthUser, OAuthToken
from django.utils.html import format_html

@admin.register(OAuthProvider)
class OAuthProviderAdmin(admin.ModelAdmin):
    list_display = ('name', 'auth_url', 'token_url','user_api_url')
    search_fields = ('name',)


class OAuthTokenInline(admin.TabularInline):
    model = OAuthToken
    extra = 0
    readonly_fields = ('short_token', 'created_at', 'expires_at')
    fields = ('short_token', 'token_type', 'scope', 'created_at', 'expires_at')

    def short_token(self, obj):
        if obj._access_token:
            try:
                # show partial decrypted token
                token = obj.access_token
                return f"{token[:6]}...{token[-4:]}"
            except Exception:
                return "encrypted"
        return "—"
    short_token.short_description = "Access Token"


@admin.register(OAuthUser)
class OAuthUserAdmin(admin.ModelAdmin):
    list_display = ('provider', 'avatar', 'username', 'email', 'profile_link', 'created_at')
    search_fields = ('username', 'email', 'provider__name')
    list_filter = ('provider',)
    inlines = [OAuthTokenInline]

    def avatar(self, obj):
        if obj.avatar_url:
            return format_html('<img src="{}" width="40" style="border-radius:50%"/>', obj.avatar_url)
        return "—"
    avatar.short_description = "Avatar"

    def profile_link(self, obj):
        if obj.profile_url:
            return format_html('<a href="{}" target="_blank">Open</a>', obj.profile_url)
        return "—"


@admin.register(OAuthToken)
class OAuthTokenAdmin(admin.ModelAdmin):
    list_display = ('oauth_user', 'short_token', 'token_type', 'scope', 'created_at', 'expires_at')
    readonly_fields = ('short_token', 'created_at', 'expires_at')

    def short_token(self, obj):
        if obj._access_token:
            try:
                token = obj.access_token
                return f"{token[:6]}...{token[-4:]}"
            except Exception:
                return "encrypted"
        return "—"
    short_token.short_description = "Access Token"