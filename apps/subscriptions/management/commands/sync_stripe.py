from django.core.management.base import BaseCommand
from django.conf import settings
from apps.subscriptions.models import SubscriptionsPlan
from django.contrib.auth import get_user_model
import stripe
from datetime import datetime
from django.utils import timezone

User = get_user_model()

class Command(BaseCommand):
    help = 'Syncs subscriptions and payment methods from Stripe to the local database.'


    def handle(self, *args, **options):
        stripe.api_key = settings.STRIPE_SECRET_KEY
        self.sync_plans()
        self.stdout.write(self.style.SUCCESS('Stripe plan sync complete.'))


    def sync_plans(self):
        self.stdout.write('Syncing subscription plans from Stripe...')
        for price in stripe.Price.list(limit=100, expand=["data.product"])['data']:
            if not price.get('active'):
                continue
            product = price.get('product')
            plan_name = product['name'] if isinstance(product, dict) else str(product)
            SubscriptionsPlan.objects.update_or_create(
                stripe_price_id=price['id'],
                defaults={
                    'plan_name': plan_name,
                    'price': int(price['unit_amount']) / 100 if price.get('unit_amount') else 0,
                }
            )


    # Removed sync_payment_methods and sync_subscriptions. Only syncing plans now.
