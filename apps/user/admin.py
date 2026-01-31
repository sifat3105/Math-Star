from django.contrib import admin
from django import forms
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from unfold.admin import ModelAdmin
from unfold.decorators import display
from .models import User, Profile, Reward, Achievement, UserAchievement
from .widgets import EmojiPickerWidget

@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    list_display = ["email", "is_active", "is_staff", "is_admin", "last_login"]
    list_filter = ["is_active", "is_staff", "is_admin", "is_superuser"]
    search_fields = ["email", ]
    ordering = ["-id"]  # Changed from date_joined to id
    list_per_page = 20
    date_hierarchy = "last_login"  # Changed from date_joined to last_login
    
    fieldsets = (
        ("Login Credentials", {
            "fields": ("email", "password")
        }),
        ("Permissions", {
            "fields": (
                "is_active", 
                "is_staff", 
                "is_admin",
                "is_superuser", 
                "groups", 
            )
        }),
    
        ("Important Dates", {
            "fields": ("last_login",),
            "classes": ("collapse",)
        }),
    )
    
    add_fieldsets = (
        ("Create User", {
            "classes": ("wide",),
            "fields": ("email", "password1", "password2"),
        }),
    )
    

class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = "Profile"
    extra = 0
    fields = ["name", "profile_pic", "grade", "star", "level", "is_premium", "otp_verified"]

@admin.register(Profile)
class ProfileAdmin(ModelAdmin):
    list_display = ["user_email", "name", "grade", "star", "level", "is_premium", "otp_verified"]
    list_filter = ["grade", "is_premium", "otp_verified", "created_at"]
    search_fields = ["user__email", "name", "grade"]
    list_select_related = ["user"]
    list_per_page = 20
    date_hierarchy = "created_at"
    
    fieldsets = (
        ("User Information", {
            "fields": ("user", "name", "profile_pic", "grade")
        }),
        ("Progress Tracking", {
            "fields": ("star", "level", "is_premium")
        }),
        ("OTP Verification", {
            "fields": ("otp", "otp_exp", "otp_verified"),
            "classes": ("collapse",)
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )
    
    readonly_fields = ["created_at", "updated_at"]
    
    @display(description="User Email", ordering="user__email")
    def user_email(self, obj):
        return obj.user.email
from django.utils.html import format_html
@admin.register(Reward)
class RewardAdmin(ModelAdmin):
    list_display = ["name", "star_range", "icon_preview", "created_at"]
    list_filter = ["star_range", "created_at"]
    search_fields = ["name", "description"]
    list_per_page = 20
    date_hierarchy = "created_at"
    
    fieldsets = (
        ("Reward Information", {
            "fields": ("icon", "name", "description", "star_range")
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )
    
    readonly_fields = ["created_at", "updated_at"]
 
    @admin.display(description="Icon")
    def icon_preview(self, obj):
        if obj.icon:
            return format_html(
                '<img src="{}" style="height:30px;width:30px;object-fit:cover;" />',
                obj.icon.url
            )
        return "No Icon"

class AchievementAdminForm(forms.ModelForm):
    class Meta:
        model = Achievement
        fields = "__all__"
        widgets = {
            "icon": EmojiPickerWidget
        }

@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    form = AchievementAdminForm
    list_display = ["name", "type", "difficulty", "requirement", "is_child_friendly"]
    list_filter = ["type", "difficulty", "is_child_friendly"]
    search_fields = ["name", "description", "type"]
    list_per_page = 20
    fieldsets = (
        ("Achievement Details", {"fields": ("name", "type", "description", "icon")}),
        ("Requirements", {"fields": ("requirement", "difficulty", "is_child_friendly")}),
    )

class UserAchievementInline(admin.TabularInline):
    model = UserAchievement
    extra = 0
    readonly_fields = ["earned_at", "progress", "notified"]
    can_delete = False

@admin.register(UserAchievement)
class UserAchievementAdmin(ModelAdmin):
    list_display = ["user_email", "achievement_name", "difficulty", "progress", "earned_at", "notified"]
    list_filter = ["achievement__difficulty", "achievement__type", "notified", "earned_at"]
    search_fields = ["user__email", "achievement__name"]
    list_select_related = ["user", "achievement"]
    list_per_page = 20
    date_hierarchy = "earned_at"
    
    fieldsets = (
        ("User & Achievement", {
            "fields": ("user", "achievement")
        }),
        ("Progress", {
            "fields": ("progress", "notified")
        }),
        ("Timestamps", {
            "fields": ("earned_at",),
            "classes": ("collapse",)
        }),
    )
    
    readonly_fields = ["earned_at"]
    
    @display(description="User Email", ordering="user__email")
    def user_email(self, obj):
        return obj.user.email
    
    @display(description="Achievement", ordering="achievement__name")
    def achievement_name(self, obj):
        return obj.achievement.name
    
    @display(description="Difficulty", ordering="achievement__difficulty")
    def difficulty(self, obj):
        return obj.achievement.difficulty