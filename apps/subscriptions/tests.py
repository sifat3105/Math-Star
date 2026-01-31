

from django.test import TestCase
from django.utils import timezone
from apps.user.models import User
from .models import SubscriptionsPlan, UserSubscription, PaymentMethod, BillingHistory, StripeCustomer

class SubscriptionsModelsTest(TestCase):
	def setUp(self):
		self.user = User.objects.create_user(email="testuser@example.com", password="testpass", name="Test User")
		self.plan = SubscriptionsPlan.objects.create(
			plan_name="Basic Plan",
			price=9.99,
			stripe_price_id="price_12345"
		)

	def test_create_and_store_plan(self):
		self.assertEqual(SubscriptionsPlan.objects.count(), 1)
		plan = SubscriptionsPlan.objects.first()
		self.assertEqual(plan.plan_name, "Basic Plan")
		self.assertEqual(float(plan.price), 9.99)
		self.assertEqual(plan.stripe_price_id, "price_12345")

	def test_create_and_store_user_subscription(self):
		sub = UserSubscription.objects.create(
			user=self.user,
			plan=self.plan,
			end_date=timezone.now() + timezone.timedelta(days=30),
			is_active=True
		)
		self.assertEqual(UserSubscription.objects.count(), 1)
		self.assertEqual(sub.user, self.user)
		self.assertEqual(sub.plan, self.plan)
		self.assertTrue(sub.is_active)

	def test_create_and_store_payment_method(self):
		pm = PaymentMethod.objects.create(
			user=self.user,
			plan=self.plan,
			payment_method_id="pm_12345",
			card_last4="4242",
			card_brand="Visa",
			card_exp_month=12,
			card_exp_year=2030,
			card_name="Test User",
			is_default=True
		)
		self.assertEqual(PaymentMethod.objects.count(), 1)
		self.assertEqual(pm.user, self.user)
		self.assertEqual(pm.card_last4, "4242")
		self.assertTrue(pm.is_default)

	def test_create_and_store_billing_history(self):
		sub = UserSubscription.objects.create(
			user=self.user,
			plan=self.plan,
			end_date=timezone.now() + timezone.timedelta(days=30),
			is_active=True
		)
		pm = PaymentMethod.objects.create(
			user=self.user,
			plan=self.plan,
			payment_method_id="pm_12345",
			card_last4="4242",
			card_brand="Visa",
			card_exp_month=12,
			card_exp_year=2030,
			card_name="Test User",
			is_default=True
		)
		bh = BillingHistory.objects.create(
			user=self.user,
			subscription=sub,
			payment_method=pm,
			plan_name=self.plan.plan_name,
			amount=9.99,
			status='Paid'
		)
		self.assertEqual(BillingHistory.objects.count(), 1)
		self.assertEqual(bh.user, self.user)
		self.assertEqual(bh.plan_name, self.plan.plan_name)
		self.assertEqual(float(bh.amount), 9.99)
		self.assertEqual(bh.status, 'Paid')

	def test_create_and_store_stripe_customer(self):
		sc = StripeCustomer.objects.create(
			user=self.user,
			stripe_customer_id="cus_12345",
			stripePaymentMethodId="pm_12345",
			stripeSubscriptionId="sub_12345"
		)
		self.assertEqual(StripeCustomer.objects.count(), 1)
		self.assertEqual(sc.user, self.user)
		self.assertEqual(sc.stripe_customer_id, "cus_12345")
