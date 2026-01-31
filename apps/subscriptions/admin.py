from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.contrib.forms.widgets import WysiwygWidget
from unfold.decorators import display
from .models import SubscriptionsPlan, UserSubscription, PaymentMethod, BillingHistory, StripeCustomer

@admin.register(SubscriptionsPlan)
class SubscriptionsPlanAdmin(ModelAdmin):
    list_display = ["plan_name", "price", "stripe_price_id"]
    list_filter = ["plan_name"]
    search_fields = ["plan_name", "stripe_price_id"]
    list_per_page = 20
    
    fieldsets = (
        ("Plan Information", {
            "fields": ("plan_name", "price", "stripe_price_id")
        }),
    )

@admin.register(UserSubscription)
class UserSubscriptionAdmin(ModelAdmin):
    list_display = ["user_email", "plan_name", "start_date", "end_date", "is_active", "is_auto_renew"]
    list_filter = ["is_active", "is_trial", "is_auto_renew", "plan", "start_date"]
    search_fields = ["user__email", "plan__plan_name", "stripe_subscription_id"]
    list_select_related = ["user", "plan"]
    list_per_page = 20
    date_hierarchy = "start_date"
    
    fieldsets = (
        ("Subscription Details", {
            "fields": ("user", "plan", "start_date", "end_date")
        }),
        ("Status", {
            "fields": ("is_trial", "is_active", "is_auto_renew")
        }),
        ("Stripe Information", {
            "fields": ("stripe_subscription_id",),
            "classes": ("collapse",)
        }),
    )
    
    @display(description="User Email", ordering="user__email")
    def user_email(self, obj):
        return obj.user.email
    
    @display(description="Plan Name", ordering="plan__plan_name")
    def plan_name(self, obj):
        return obj.plan.plan_name

@admin.register(PaymentMethod)
class PaymentMethodAdmin(ModelAdmin):
    list_display = ["user_email", "card_brand", "card_last4_display", "exp_date", "is_default"]
    list_filter = ["card_brand", "is_default"]
    search_fields = ["user__email", "card_last4", "stripe_payment_method_id"]
    list_select_related = ["user"]
    list_per_page = 20
    
    fieldsets = (
        ("User Information", {
            "fields": ("user",)
        }),
        ("Card Details", {
            "fields": ("card_brand", "card_last4", "exp_month", "exp_year", "card_name")
        }),
        ("Stripe Information", {
            "fields": ("stripe_payment_method_id", "is_default"),
            "classes": ("collapse",)
        }),
    )
    
    @display(description="User Email", ordering="user__email")
    def user_email(self, obj):
        return obj.user.email
    
    @display(description="Card Number")
    def card_last4_display(self, obj):
        return f"**** {obj.card_last4}"
    
    @display(description="Expiry Date")
    def exp_date(self, obj):
        return f"{obj.exp_month}/{obj.exp_year}"

@admin.register(BillingHistory)
class BillingHistoryAdmin(ModelAdmin):
    list_display = ["user_email", "plan_name", "amount", "status", "billing_time"]
    list_filter = ["status", "billing_time", "plan_name"]
    search_fields = ["user__email", "plan_name", "status"]
    list_select_related = ["user"]
    list_per_page = 20
    date_hierarchy = "billing_time"
    readonly_fields = ["billing_time"]
    
    fieldsets = (
        ("Billing Information", {
            "fields": ("user", "plan_name", "amount", "status")
        }),
        ("Timestamps", {
            "fields": ("billing_time",),
            "classes": ("collapse",)
        }),
    )
    
    @display(description="User Email", ordering="user__email")
    def user_email(self, obj):
        return obj.user.email

@admin.register(StripeCustomer)
class StripeCustomerAdmin(ModelAdmin):
    list_display = ["user_email", "stripe_customer_id", "has_payment_method", "has_subscription"]
    list_filter = []
    search_fields = ["user__email", "stripe_customer_id", "stripe_payment_method_id"]
    list_select_related = ["user"]
    list_per_page = 20
    
    fieldsets = (
        ("User Information", {
            "fields": ("user",)
        }),
        ("Stripe IDs", {
            "fields": (
                "stripe_customer_id", 
                "stripe_payment_method_id", 
                "stripe_subscription_id",
                "stripe_default_payment_id"
            ),
            "classes": ("collapse",)
        }),
        ("Additional Information", {
            "fields": ("stripe_fringerprint",),
            "classes": ("collapse",)
        }),
    )
    
    @display(description="User Email", ordering="user__email")
    def user_email(self, obj):
        return obj.user.email
    
    @display(description="Payment Method", boolean=True)
    def has_payment_method(self, obj):
        return bool(obj.stripe_payment_method_id)
    
    @display(description="Subscription", boolean=True)
    def has_subscription(self, obj):
        return bool(obj.stripe_subscription_id)