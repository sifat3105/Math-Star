# myapp/admin.py
from django import forms
from django.contrib import admin
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.utils.safestring import mark_safe
from unfold.admin import ModelAdmin as UnfoldModelAdmin
from django.core.exceptions import ValidationError
from unfold.admin import ModelAdmin  # Unfold's admin base class
from .models import Languages
from .models import SocialLinks
base_input_style = "w-full h-12 px-3 rounded-md border border-gray-300 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"

class SocialLinksForm(forms.ModelForm):
    # Define base_input_style at the class level, outside of Meta
    base_input_style = "w-full h-12 px-3 rounded-md border border-gray-300 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"

    class Meta:
        model = SocialLinks
        fields = "__all__"
        widgets = {
            "header_video_title": forms.TextInput(attrs={
                "class": base_input_style + " text-lg font-medium",  # Now this will work
                "placeholder": "e.g. Welcome to My Website"
            }),
            "facebook_link": forms.URLInput(attrs={
                "class": base_input_style,
                "placeholder": "https://facebook.com/your-page"
            }),
            "twitter_x_link": forms.URLInput(attrs={
                "class": base_input_style,
                "placeholder": "https://x.com/your-handle"
            }),
            "instagram_link": forms.URLInput(attrs={
                "class": base_input_style,
                "placeholder": "https://instagram.com/your-profile"
            }),
            "youtube_link": forms.URLInput(attrs={
                "class": base_input_style,
                "placeholder": "https://youtube.com/your-channel"
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        
        # Singleton validation
        if not self.instance.pk and SocialLinks.objects.exists():
            raise ValidationError("Only one SocialLinks instance is allowed. Please edit the existing one.")
        
        # URL validation for social media links
        social_fields = {
            'facebook_link': 'facebook.com',
            'twitter_x_link': ['x.com', 'twitter.com'],
            'instagram_link': 'instagram.com',
            'youtube_link': 'youtube.com',
        }
        
        for field, domain in social_fields.items():
            url = cleaned_data.get(field)
            if url:
                if isinstance(domain, list):
                    if not any(d in url for d in domain):
                        raise ValidationError({
                            field: f"URL must contain one of: {', '.join(domain)}"
                        })
                else:
                    if domain not in url:
                        raise ValidationError({
                            field: f"URL must contain: {domain}"
                        })
        
        return cleaned_data


@admin.register(SocialLinks)
class SocialLinksAdmin(UnfoldModelAdmin):
    form = SocialLinksForm
    readonly_fields = ("created_at", "updated_at", "preview_links")

    fieldsets = (
        ("📝 General", {
            "fields": ("header_video_title",),
            "description": "Main title shown in your website's header section."
        }),
        ("🌐 Social Media Profiles", {
            "fields": (
                "facebook_link",
                "twitter_x_link",
                "instagram_link",
                "youtube_link",
            ),
            "description": "Add links to your social media profiles. These appear in the website header & footer."
        }),
        ("👀 Preview", {
            "fields": ("preview_links",),
            "description": "Preview your social links"
        }),
        ("⚙️ System Info", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),
            "description": "Timestamps (read-only, for internal use)."
        }),
    )

    # Preview social links
    def preview_links(self, obj):
        if not obj.pk:
            return "Save the instance to see preview"
        
        social_links = []
        social_data = [
            ('Facebook', obj.facebook_link, '#1877f2'),
            ('Twitter/X', obj.twitter_x_link, '#000000'),
            ('Instagram', obj.instagram_link, '#e4405f'),
            ('YouTube', obj.youtube_link, '#ff0000'),
        ]
        
        for name, link, color in social_data:
            if link:
                social_links.append(
                    f'<a href="{link}" target="_blank" style="display: inline-flex; align-items: center; margin: 5px; padding: 8px 12px; background-color: {color}; color: white; text-decoration: none; border-radius: 4px;">'
                    f'<span style="margin-right: 5px;">{name}</span>'
                    f'<svg width="16" height="16" fill="currentColor" viewBox="0 0 16 16"><path d="M8 0a8 8 0 1 0 0 16A8 8 0 0 0 8 0zM7 11.5V5.5h2v6h-2zm1-7a1 1 0 1 1 0-2 1 1 0 0 1 0 2z"/></svg>'
                    f'</a>'
                )
        
        return mark_safe(''.join(social_links)) if social_links else "No social links configured"
    preview_links.short_description = "Live Preview"

    # ✅ Redirect list page → edit page
    def changelist_view(self, request, extra_context=None):
        if SocialLinks.objects.exists():
            obj = SocialLinks.objects.first()
            return HttpResponseRedirect(
                reverse("admin:cms_sociallinks_change", args=[obj.pk])
            )
        else:
            return HttpResponseRedirect(reverse("admin:cms_sociallinks_add"))

    # ✅ After save → stay on edit page
    def response_add(self, request, obj, post_url_continue=None):
        return HttpResponseRedirect(reverse("admin:cms_sociallinks_change", args=[obj.pk]))

    def response_change(self, request, obj):
        return HttpResponseRedirect(request.path)

    # ✅ Prevent multiple add
    def has_add_permission(self, request):
        return not SocialLinks.objects.exists()

    # ✅ Hide delete button
    def has_delete_permission(self, request, obj=None):
        return False

    # Remove delete selected action
    def get_actions(self, request):
        actions = super().get_actions(request)
        if 'delete_selected' in actions:
            del actions['delete_selected']
        return actions
    


@admin.register(Languages)
class LanguagesAdmin(ModelAdmin):
    list_display = ('language', 'created_at', 'updated_at')
    search_fields = ('language',)
    list_filter = ('language', 'created_at', 'updated_at')
    ordering = ('language',)

    # Optional: better grouping in the form view
    fieldsets = (
        ("Language Information", {
            "fields": ("language", "content"),
            "description": "Set the language code and its related content."
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",),  # collapsible section
        }),
    )

    readonly_fields = ('created_at', 'updated_at')