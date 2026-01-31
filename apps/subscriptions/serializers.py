from dataclasses import fields
from pyexpat import model
from rest_framework import serializers
from .models import BillingHistory,SubscriptionsPlan, UserSubscription

class SubscriptionsPlanListSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionsPlan
        fields = (
            'id',
            'plan_name',
            'price',
            'stripe_price_id',
        )


from rest_framework import serializers
from .models import PaymentMethod, BillingHistory

class PaymentMethodSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentMethod
        fields = "__all__"
        read_only_fields = ["user"]

class BillingHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = BillingHistory
        fields = "__all__"
        read_only_fields = ["user", "created_at"]



class UserSubscriptionSerializer(serializers.ModelSerializer):
    plan_name = serializers.SerializerMethodField()

    def get_plan_name(self, obj):
        return obj.plan.plan_name if obj.plan else None
    
    class Meta:
        model = UserSubscription
        fields = (
            'id',
            'user',
            'plan_id',
            'plan_name',
            'start_date',
            'end_date',
            'is_active',
            'is_trial',
            'is_auto_renew',
            'stripe_subscription_id',
        )
        read_only_fields = ('id', 'user', 'start_date', 'end_date', 'is_active', 'is_trial', 'is_auto_renew', 'stripe_subscription_id')