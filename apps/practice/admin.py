from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.decorators import display
from .models import Practice, CarrySettings, QuestionSet, Challenge, ChallengeTopScore

class CarrySettingsInline(admin.TabularInline):
    model = CarrySettings
    extra = 0
    fields = ["mode", "range_value", "percentage", "star"]
    readonly_fields = ["percentage", "star"]

class ChallengeInline(admin.TabularInline):
    model = Challenge
    extra = 0
    fields = ["type", "final_score", "completed", "time_taken_seconds"]
    readonly_fields = ["final_score", "completed"]

@admin.register(Practice)
class PracticeAdmin(ModelAdmin):
    list_display = ["user_email", "practice_type", "created_at", "updated_at", "challenges_count"]
    list_filter = ["practice_type", "created_at"]
    search_fields = ["user__email", "practice_type"]
    list_select_related = ["user"]
    list_per_page = 20
    date_hierarchy = "created_at"
    inlines = [CarrySettingsInline, ChallengeInline]
    
    fieldsets = (
        ("Practice Information", {
            "fields": ("user", "practice_type")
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
    
    @display(description="Challenges")
    def challenges_count(self, obj):
        return obj.challenges.count()

class QuestionSetInline(admin.TabularInline):
    model = QuestionSet
    extra = 0
    fields = ["number", "total_correct", "total_wrong", "created_at"]
    readonly_fields = ["created_at"]

@admin.register(CarrySettings)
class CarrySettingsAdmin(ModelAdmin):
    list_display = ["practice_info", "mode", "range_value", "percentage", "star", "created_at"]
    list_filter = ["mode", "practice__practice_type", "created_at"]
    search_fields = ["practice__user__email", "range_value"]
    list_select_related = ["practice__user"]
    list_per_page = 20
    date_hierarchy = "created_at"
    inlines = [QuestionSetInline]
    
    fieldsets = (
        ("Settings", {
            "fields": ("practice", "mode", "range_value")
        }),
        ("Statistics", {
            "fields": ("percentage", "star")
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )
    
    readonly_fields = ["percentage", "star", "created_at", "updated_at"]
    
    @display(description="Practice", ordering="practice__user__email")
    def practice_info(self, obj):
        return f"{obj.practice.user.email} - {obj.practice.get_practice_type_display()}"

@admin.register(QuestionSet)
class QuestionSetAdmin(ModelAdmin):
    list_display = ["carry_setting_info", "number", "total_correct", "total_wrong", "created_at"]
    list_filter = ["carry_setting__mode", "created_at"]
    search_fields = ["carry_setting__practice__user__email", "number"]
    list_select_related = ["carry_setting__practice__user"]
    list_per_page = 20
    date_hierarchy = "created_at"
    
    fieldsets = (
        ("Question Set", {
            "fields": ("carry_setting", "number")
        }),
        ("Results", {
            "fields": ("total_correct", "total_wrong")
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )
    
    readonly_fields = ["created_at", "updated_at"]
    
    @display(description="Carry Setting", ordering="carry_setting__practice__user__email")
    def carry_setting_info(self, obj):
        return f"{obj.carry_setting.practice.user.email} - {obj.carry_setting.mode}"

@admin.register(Challenge)
class ChallengeAdmin(ModelAdmin):
    list_display = [
        "user_email", 
        "practice_type", 
        "challenge_type", 
        "final_score", 
        "completed", 
        "time_taken_display",
        "created_at"
    ]
    list_filter = ["type", "completed", "perfect_score", "practice__practice_type", "created_at"]
    search_fields = ["practice__user__email", "type"]
    list_select_related = ["practice__user"]
    list_per_page = 20
    date_hierarchy = "created_at"
    
    fieldsets = (
        ("Challenge Information", {
            "fields": ("practice", "type")
        }),
        ("Results", {
            "fields": (
                "final_score", 
                "total_questions", 
                "total_correct", 
                "total_wrong",
                "time_taken_seconds",
                "completed",
                "perfect_score",
                "is_perfect_for_child"
            )
        }),
        ("Challenge Specific", {
            "fields": (
                "speed_mode_time",
                "current_question",
                "whats_missing_pattern"
            ),
            "classes": ("collapse",)
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )
    
    readonly_fields = ["created_at", "updated_at"]
    
    @display(description="User Email", ordering="practice__user__email")
    def user_email(self, obj):
        return obj.practice.user.email
    
    @display(description="Practice Type", ordering="practice__practice_type")
    def practice_type(self, obj):
        return obj.practice.get_practice_type_display()
    
    @display(description="Challenge Type")
    def challenge_type(self, obj):
        return obj.get_type_display()
    
    @display(description="Time Taken")
    def time_taken_display(self, obj):
        if obj.time_taken_seconds:
            minutes = obj.time_taken_seconds // 60
            seconds = obj.time_taken_seconds % 60
            return f"{minutes}:{seconds:02d}"
        return "N/A"

@admin.register(ChallengeTopScore)
class ChallengeTopScoreAdmin(ModelAdmin):
    list_display = ["user_email", "practice_type", "challenge_type", "score_display", "time_display", "created_at"]
    list_filter = ["practice_type", "challenge_type", "created_at"]
    search_fields = ["user__email", "practice_type", "challenge_type"]
    list_select_related = ["user"]
    list_per_page = 20
    date_hierarchy = "created_at"
    
    fieldsets = (
        ("Top Score Information", {
            "fields": ("user", "practice_type", "challenge_type")
        }),
        ("Scores", {
            "fields": ("score", "time")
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
    
    @display(description="Score Display")
    def score_display(self, obj):
        if obj.challenge_type != '100_QUESTIONS' and obj.score:
            return f"{obj.score} Problems"
        return "N/A"
    
    @display(description="Time Display")
    def time_display(self, obj):
        if obj.challenge_type == '100_QUESTIONS' and obj.time:
            minutes = obj.time // 60
            seconds = obj.time % 60
            return f"{minutes}:{seconds:02d} Minutes"
        return "N/A"