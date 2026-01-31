from django.db import models
from django.conf import settings

User = settings.AUTH_USER_MODEL

class SubscriptionsPlan(models.Model):
    plan_name = models.CharField(max_length=255)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stripe_price_id = models.CharField(max_length=255)

    def __str__(self):
        return self.plan_name
    

class StripeCustomer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="stripe_customer")
    stripe_customer_id = models.CharField(max_length=255, null=True, blank=True)
    stripe_payment_method_id = models.CharField(max_length=255, null=True, blank=True)
    stripe_subscription_id = models.CharField(max_length=255, null=True, blank=True)
    stripe_default_payment_id = models.CharField(max_length=255, null=True, blank=True)
    stripe_fringerprint = models.CharField(max_length=255, null=True, blank=True)

    def __str__(self):
        return getattr(self.user, "email", str(self.user))

class UserSubscription(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscriptions')
    plan = models.ForeignKey(SubscriptionsPlan, on_delete=models.CASCADE, related_name='user_subscriptions')
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()
    is_trial = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)
    is_auto_renew = models.BooleanField(default=True)
    stripe_subscription_id = models.CharField(max_length=255, blank=True, null=True)


    def __str__(self):
        return f"{getattr(self.user, 'email', str(self.user))} - {self.plan.plan_name}"


class PaymentMethod(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="payment_methods")
    card_last4 = models.CharField(max_length=10, null=True, blank=True)  
    card_brand = models.CharField(max_length=20, null=True, blank=True)  
    exp_month = models.IntegerField(null=True, blank=True)
    exp_year = models.IntegerField(null=True, blank=True)
    card_name = models.CharField(max_length=100, blank=True, null=True)  
    stripe_payment_method_id = models.CharField(max_length=255, unique=True)  
    is_default = models.BooleanField(default=False)
    card_fingerprint = models.CharField(max_length=255, blank=True, null=True) 

    def __str__(self):
        return f"{self.card_brand} ****{self.card_last4}"


class BillingHistory(models.Model):

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='billing_histories')
    plan_name = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, default='Pending')
    billing_time = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.user} - {self.plan_name} - {self.status}'

    class Meta:
        verbose_name = 'Billing History'
        ordering = ['-billing_time']


# class StripeCustomer(models.Model):
#     user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="stripe_customer")
#     stripe_customer_id = models.CharField(max_length=255, null=True, blank=True)
#     stripe_payment_method_id = models.CharField(max_length=255, null=True, blank=True)
#     stripe_subscription_id = models.CharField(max_length=255, null=True, blank=True)
#     stripe_default_payment_id = models.CharField(max_length=255, null=True, blank=True)
#     stripe_fringerprint = models.CharField(max_length=255, null=True, blank=True)

#     def __str__(self):
#         return getattr(self.user, "email", str(self.user))
