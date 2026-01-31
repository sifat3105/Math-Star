from re import sub
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from django.conf import settings
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.views import APIView
from datetime import timedelta
from datetime import datetime
from django.utils import timezone
from django.db import transaction
from .models import SubscriptionsPlan, PaymentMethod, BillingHistory
from apps.subscriptions.models import UserSubscription, StripeCustomer
from .serializers import BillingHistorySerializer, PaymentMethodSerializer, SubscriptionsPlanListSerializer, UserSubscriptionSerializer
from .permissions import IsPremiumUser
from rest_framework.permissions import AllowAny
from apps.user.models import Profile
import logging,stripe
User = get_user_model()
logger = logging.getLogger(__name__)
stripe.api_key = settings.STRIPE_SECRET_KEY


class SubscriptionsPlanListAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        plans = SubscriptionsPlan.objects.all()
        serializer = SubscriptionsPlanListSerializer(plans, many=True)
        return Response({
            "status": "success",
            "status_code": 200,
            "message": "Subscription plans retrieved successfully.",
            "data": serializer.data
        })

class ActiveSubscriptionsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        active_subscriptions = UserSubscription.objects.filter(user=request.user, is_active=True)
        serializer = UserSubscriptionSerializer(active_subscriptions, many=True)
        if not active_subscriptions.exists():
            return Response({
                "status": "success",
                "status_code": 200,
                "message": "No active subscription found.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        
        return Response({
            "status": "Success",
            "status_code": 200,
            "message": "Active subscriptions retrieved successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)



class AddCardView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            if not request.user.stripe_customer_id:
                customer = stripe.Customer.create(
                    email=request.user.email,
                    metadata={"app_user_id": str(request.user.id)}
                )
                request.user.stripe_customer_id = customer.id
                request.user.save(update_fields=["stripe_customer_id"])

            frontend_origin = request.META.get("HTTP_ORIGIN")  
            if not frontend_origin:
                frontend_origin = settings.FRONTEND_URL  

            session = stripe.checkout.Session.create(
                mode="setup",
                customer=request.user.stripe_customer_id,
                payment_method_types=["card"],
                # success_url=request.build_absolute_uri(reverse("add-card-success"))+ '?session_id={CHECKOUT_SESSION_ID}',
                # success_url = f"{settings.FRONTEND_URL}/payments/success",
                # success_url = request.build_absolute_uri()+'payments/success',
                success_url = f"{frontend_origin}/payments/cardSuccess",
                cancel_url=f"{frontend_origin}/payments/cardError",
            )
            return Response({
                "status": "success",
                "session_id": session.id,
                "url": session.url
            }, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"Error creating setup session: {e}")
            return Response({
                "status": "error",
                "message": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        
class RemoveCardView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        stripe_payment_method_id = request.data.get("payment_method_id")

        

        if not stripe_payment_method_id:
            return Response({"error": "Payment method ID is required"}, status=400)
        default_method = StripeCustomer.objects.get(user=request.user).stripe_default_payment_id
        print(default_method)
        if stripe_payment_method_id == default_method:
            
            return Response({
                "status": "error",
                "status_code": 400,
                "message": "You cannot remove the default payment method. Add another one first."}, status=400)

        try:
            customer_id = request.user.stripe_customer_id
            subscriptions = stripe.Subscription.list(customer=customer_id, status="active")

            for sub in subscriptions.auto_paging_iter():
                if sub.get("default_payment_method") == stripe_payment_method_id:
                    return Response({
                        "status": "error",
                        "status code": 403,
                        "message": "This card is the default payment method for an active subscription. Please change your default card before removing."
                    }, status=403)

            pm = stripe.PaymentMethod.retrieve(stripe_payment_method_id)
            if pm.get("customer"):
                stripe.PaymentMethod.detach(stripe_payment_method_id)
            PaymentMethod.objects.filter(stripe_payment_method_id=stripe_payment_method_id).delete()

            return Response({
                "status": "success",
                "status_code": 200,
                "message": "Card removed successfully"
            }, status=200)

        except stripe.error.StripeError as e:
            return Response({
                "status": "error",
                "status_code": 400,
                "message": str(e)
            }, status=400)


class AddCardSuccessView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response({
            "status": "success",
            "status_code": 200,
            "message": "Card added successfully."
        }, status=status.HTTP_200_OK)


class AddCardCancelledView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response({
            "status": "success",
            "status_code": 200,
            "message": "Card addition cancelled."
        }, status=status.HTTP_200_OK)
    
    

class CreateCheckoutSessionAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if UserSubscription.objects.filter(user=request.user, is_active=True).exists():
            return Response({
                "status": "error",
                "status_code": 400,
                "message": "User already has an active subscription.",
                "data": UserSubscriptionSerializer(UserSubscription.objects.filter(user=request.user, is_active=True), many=True).data
            }, status=status.HTTP_400_BAD_REQUEST)

        domain_url = self.request.build_absolute_uri(request.path)
        plan_id = request.query_params.get('plan_id')
       
        if not plan_id:
            return Response({
                'status': 'error',
                'status code': 404,
                'error-message': 'plan_id is required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            plan = SubscriptionsPlan.objects.get(id=plan_id)
            price_id = plan.stripe_price_id
        except SubscriptionsPlan.DoesNotExist:
            return Response({
                'status': 'error',
                'status code': 404,
                'error-message': 'Invalid plan selected.'
            }, status=status.HTTP_400_BAD_REQUEST)

        
        customer_id = getattr(request.user, 'stripe_customer_id', None)
        logger.info(f"User {request.user.id} stripe_customer_id: {customer_id}")

        if not customer_id:    
            customer = stripe.Customer.create(
                email=request.user.email,
                metadata={'app_user_id': str(request.user.id)}
            )
            customer_id = customer.id
            request.user.stripe_customer_id = customer_id
            request.user.save(update_fields=['stripe_customer_id'])
            
        frontend_origin = request.META.get("HTTP_ORIGIN")  
        if not frontend_origin:
            frontend_origin = settings.FRONTEND_URL 

        try:
            if UserSubscription.objects.filter(user=request.user, is_trial=True).exists():
                checkout_session = stripe.checkout.Session.create(
                client_reference_id=request.user.id if request.user.is_authenticated else None,
                payment_method_types=['card'],
                mode='subscription',
                success_url = f"{frontend_origin}/payments/success",
                cancel_url=f"{frontend_origin}/payments/cancel",
                line_items=[{
                    'price': price_id,
                    'quantity': 1,
                }],
                
                customer=customer_id,
                )
                return Response({
                    'status': 'success',
                    'status code': 200,
                    'url': checkout_session['url'],
                    'sessionId': checkout_session['id']}, status=status.HTTP_200_OK)
            else:
                checkout_session = stripe.checkout.Session.create(
                client_reference_id=request.user.id if request.user.is_authenticated else None,
                payment_method_types=['card'],
                mode='subscription',
                success_url = f"{frontend_origin}/payments/success",
                cancel_url=f"{frontend_origin}/payments/cancel",
                line_items=[{
                    'price': price_id,
                    'quantity': 1,
                }],
                subscription_data={
                    'trial_period_days': 3,
                },
                # automatic_tax={
                #     'enabled': True
                # },
                customer=customer_id,
                )
                return Response({
                    'status': 'success',
                    'status code': 200,
                    'url': checkout_session['url'],
                    'sessionId': checkout_session['id']}, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'status': 'error',
                'status code': 400,
                'error-message': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)



class SubscriptionSuccessView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def get(self, request):
        session_id = request.GET.get('session_id')
        if session_id:
            try:

                session = stripe.checkout.Session.retrieve(session_id)
                return Response({
                    "status": "success",
                    "status_code": 200,
                    'message': 'Payment successful!',
                    'session_id': session_id,
                    'subscription_id': session.subscription,
                })
            except stripe.error.StripeError as e:
                return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        
        return Response({
            'status': 'success',
            'status_code': 200,
            'message': 'Payment successful!'
        })


class SubscriptionCancelView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user

       
        try:
            sub = UserSubscription.objects.get(user=user, is_active=True)
        except UserSubscription.DoesNotExist:
            return Response({
                "status": "Error",
                "status_code": 404,
                "message": "No active subscription found."
            }, status=status.HTTP_404_NOT_FOUND)
        
        user_subscription = UserSubscription.objects.filter(user=user, is_active=True).first()
        subscription_id = request.data.get('subscription_id', None)
        if not subscription_id and user_subscription and user_subscription.stripe_subscription_id:
            subscription_id = user_subscription.stripe_subscription_id
            logger.info(f"Fetched subscription_id from UserSubscription: {subscription_id}")

        try:
            stripe.Subscription.delete(sub.stripe_subscription_id)

            sub.is_active = False
            Profile.objects.filter(user=user).update(is_premium=False)
            sub.end_date = timezone.now().date()
            sub.save(update_fields=["is_active", "end_date"])

            payment_method = None
            amount = 0
            plan_name = ""

            last_billing = BillingHistory.objects.filter(user=user).order_by('-billing_time').first()

            return Response({
                "status": "Success",
                "status_code": 200,
                "message": "Subscription canceled immediately."
            }, status=status.HTTP_200_OK)

        except stripe.error.StripeError as e:
            return Response({
                "status": "Error",
                "status_code": 400,
                "message": f"Stripe error: {str(e)}"
            }, status=status.HTTP_400_BAD_REQUEST)


class BillingHistoryAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        billing_history = BillingHistory.objects.filter(user=user).select_related(
            'user',  
        ).order_by('-billing_time')

        billing_history = billing_history.order_by('-billing_time')
        serializer = BillingHistorySerializer(billing_history, many=True)
        
        if not serializer.data:
            return Response({
                "status": "Success",
                "status_code": 200,
                "message": "billing history retrieved successfully.",
                "data": serializer.data
                }, status=status.HTTP_200_OK
            )
        return Response({
            "status": "Success",
            "status_code": 200,
            "message": "Billing history retrieved successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)
    

class PaymentMethodsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = PaymentMethodSerializer

    def get(self, request):
        methods = request.user.payment_methods.all().order_by('-is_default')
        serializer = self.serializer_class(methods, many=True)
        return Response({
            "status": "Success",
            "status_code": 200,
            "message": "Payment methods retrieved successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

       

class ToggleAutoRenewalView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            sub = UserSubscription.objects.get(user=request.user, is_active=True)
        except UserSubscription.DoesNotExist:
            return Response({
                'status': 'Error',
                'status_code': 404,
                'message': 'No active subscription found'
            }, status=status.HTTP_404_NOT_FOUND)

        if not sub.stripe_subscription_id:
            return Response({
                'status': 'Error',
                'status_code': 404,
                'message': 'Stripe subscription ID missing'
            }, status=status.HTTP_404_NOT_FOUND)

        stripe_sub = stripe.Subscription.retrieve(sub.stripe_subscription_id)

        new_cancel_value = not stripe_sub.cancel_at_period_end
        stripe.Subscription.modify(
            sub.stripe_subscription_id,
            cancel_at_period_end=new_cancel_value
        )

        sub.is_auto_renew = not new_cancel_value  
        sub.save(update_fields=["is_auto_renew"])

        return Response({
            'status': 'Success',
            'status_code': 200,
            'message': f"Auto-renew {'enabled' if sub.is_auto_renew else 'disabled'} successfully",
            "data": {'is_auto_renew': sub.is_auto_renew}
        }, status=status.HTTP_200_OK)



@method_decorator(csrf_exempt, name='dispatch')
class WebhookAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request, format=None):
        payload = request.body
        sig_header = request.META.get("HTTP_STRIPE_SIGNATURE")
        endpoint_secret = settings.STRIPE_WEBHOOK_SECRET

        try:
            event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
        except (ValueError, stripe.error.SignatureVerificationError) as e:
            logger.error(f"Webhook error: {str(e)}")
            return Response(status=status.HTTP_400_BAD_REQUEST)

        event_type = event["type"]
        data = event["data"]["object"]

        # ---------------- checkout.session.completed ----------------
        if event_type == "checkout.session.completed":
            customer_id = data.get("customer")
            user_id = data.get("client_reference_id")
            subscription_id = data.get("subscription")
            
            user = User.objects.filter(id=user_id).first()
            session = stripe.checkout.Session.retrieve(data.get("id"))

            if session.get("mode") == "setup":
                setup_intent_id = session.get("setup_intent")
                customer_id = session.get("customer")

                if setup_intent_id and customer_id:
                    setup_intent = stripe.SetupIntent.retrieve(setup_intent_id)
                    payment_method_id = setup_intent.payment_method
                    pm = stripe.PaymentMethod.retrieve(payment_method_id)

        
                    PaymentMethod.objects.update_or_create(
                        user=User.objects.get(stripe_customer_id=customer_id),
                        stripe_payment_method_id=pm.id,
                        card_last4=pm.card.last4,
                        card_brand=pm.card.brand,
                        exp_month=pm.card.exp_month,
                        exp_year=pm.card.exp_year,
                        card_name=pm.billing_details.name or "",
                        # card_fingerprint=pm.card.fingerprint,
                        is_default=False
                    )
                return Response(status=200)

            try:
                subscription_obj = stripe.Subscription.retrieve(subscription_id)
            except Exception as e:
                logger.error(f"Failed to retrieve subscription {subscription_id}: {e}")
                return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

            payment_method_id = subscription_obj.get("default_payment_method")
            print("default payment method id", payment_method_id)
            
            
            if not user:
                logger.error(f"User with ID {user_id} not found")
                return Response(status=200)

            
            stripe_customer, _ = StripeCustomer.objects.get_or_create(user=user)
            stripe_customer.stripe_customer_id = customer_id
            stripe_customer.stripe_subscription_id = subscription_id

            if payment_method_id:
                stripe_customer.stripe_payment_method_id = payment_method_id
                stripe_customer.stripe_default_payment_id = payment_method_id
            stripe_customer.save()
            save_payment_method(user, payment_method_id)

        
            if customer_id and payment_method_id:
                try:
                    stripe.Customer.modify(
                        customer_id,
                        invoice_settings={"default_payment_method": payment_method_id},
                    )
                
                except Exception as e:
                    logger.error(f"Failed to update default payment method: {e}")

        # ---------------- customer.subscription.created ----------------
        if event_type == "customer.subscription.created":
            subscription_id = data.get("id")
            try:
                subscription_obj = stripe.Subscription.retrieve(subscription_id)
            except Exception as e:
                logger.error(f"Failed to retrieve subscription {subscription_id}: {e}")
                return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

            customer_id = subscription_obj.get("customer")
            user = User.objects.filter(stripe_customer_id=customer_id).first()

            if not user:
                return Response(status=200)

            items_data = subscription_obj.get("items", {}).get("data", [])
            price_id = items_data[0]["price"]["id"] if items_data else None
            plan = SubscriptionsPlan.objects.filter(stripe_price_id=price_id).first() if price_id else None

            trial_start = data.get("trial_start")
            trial_end = data.get("trial_end")

            start_date = timezone.make_aware(datetime.utcfromtimestamp(trial_start)) if trial_start else timezone.make_aware(datetime.utcfromtimestamp(subscription_obj["items"]["data"][0]["current_period_start"]))
            end_date = timezone.make_aware(datetime.utcfromtimestamp(trial_end)) if trial_end else timezone.make_aware(datetime.utcfromtimestamp(subscription_obj["items"]["data"][0]["current_period_end"]))

            with transaction.atomic():
                user_subscription, _ = UserSubscription.objects.update_or_create(
                    stripe_subscription_id=subscription_id,
                    defaults={
                        "user": user,
                        "plan": plan,
                        "is_active": True,
                        "is_auto_renew": not subscription_obj["cancel_at_period_end"],
                        "start_date": start_date,
                        "end_date": end_date,
                        "is_trial": bool(trial_end),
                    },
                )
                
                Profile.objects.filter(user=user).update(is_premium=True)

                
                StripeCustomer.objects.update_or_create(
                    user=user,
                    defaults={
                        "stripe_customer_id": customer_id,
                        "stripe_subscription_id": subscription_id,
                    },
                )

            amount = data.get("amount_total", 0) / 100
            

        # ---------------- customer.subscription.updated ----------------
        if event_type == "customer.subscription.updated":
            subscription_id = data.get("id")
            try:
                subscription_obj = stripe.Subscription.retrieve(subscription_id)
            except Exception as e:
                logger.error(f"Failed to retrieve subscription {subscription_id}: {e}")
                return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

            customer_id = subscription_obj.get("customer")
            user = User.objects.filter(stripe_customer_id=customer_id).first()

            if not user:
                return Response(status=200)

            items_data = subscription_obj.get("items", {}).get("data", [])
            price_id = items_data[0]["price"]["id"] if items_data else None
            start = end = None
            if items_data:
                item = items_data[0]
                start = timezone.make_aware(datetime.utcfromtimestamp(item["current_period_start"]))
                end = timezone.make_aware(datetime.utcfromtimestamp(item["current_period_end"]))

            UserSubscription.objects.filter(stripe_subscription_id=subscription_id).update(
                start_date=start, end_date=end
            )


        if event_type == "setup_intent.succeeded":
            payment_method_id = data.get("payment_method")
            customer_id = data.get("customer")
            subscription_id = data.get("subscription")

            user = User.objects.filter(stripe_customer_id=customer_id).first()
            if not user:
                return Response(status=200)

           
            stripe_customer, _ = StripeCustomer.objects.get_or_create(user=user)
            if payment_method_id:
                stripe_customer.stripe_payment_method_id = payment_method_id
                stripe_customer.stripe_default_payment_id = payment_method_id
            if subscription_id:
                stripe_customer.stripe_subscription_id = subscription_id
            stripe_customer.save()

            customer_id = data.get("customer")
            user = User.objects.filter(stripe_customer_id=customer_id).first()
            if not user:
                return Response(status=200)

            subscription_id = data.get("subscription")
            user_subscription = UserSubscription.objects.filter(stripe_subscription_id=subscription_id).first()

           

        # ---------------- invoice.payment_succeeded ----------------
        if event_type in ("invoice.payment_succeeded", "charge.succeeded") or data.get("mode") == "setup":
            payment_method_id = data.get("payment_method")
            customer_id = data.get("customer")
            subscription_id = data.get("subscription")

            user = User.objects.filter(stripe_customer_id=customer_id).first()
            if not user:
                return Response(status=200)

        
            stripe_customer, _ = StripeCustomer.objects.get_or_create(user=user)
            if payment_method_id:
                stripe_customer.stripe_payment_method_id = payment_method_id
                stripe_customer.stripe_default_payment_id = payment_method_id
            if subscription_id:
                stripe_customer.stripe_subscription_id = subscription_id
            stripe_customer.save()

            customer_id = data.get("customer")
            user = User.objects.filter(stripe_customer_id=customer_id).first()
            if not user:
                return Response(status=200)

            subscription_id = data.get("subscription")
            user_subscription = UserSubscription.objects.filter(stripe_subscription_id=subscription_id).first()

            plan = user_subscription.plan if user_subscription else None
            
            
            if event_type == "invoice.payment_succeeded":
                print("---------------------------------------------------invoice.payment_succeeded")
                amount = data.get("amount_paid", 0) / 100 
                if amount == 0:
                    plan = "Free Plan"
                else:
                    plan = "Math Star Plan"
                    
                save_billing_history(user, plan, amount, status="Paid")
            

        # ---------------- customer.subscription.deleted ----------------
        if event_type == "customer.subscription.deleted":
            subscription_id = data.get("id")
            user_subscription = UserSubscription.objects.filter(stripe_subscription_id=subscription_id).first()
            if user_subscription:
                user_subscription.is_active = False
                user_subscription.save(update_fields=["is_active"])
    
                if user_subscription.is_trial:
                    amount = 0
                    plan_name = "Free Plan"
                else:
                    amount = 1.99
                    plan_name = "Math Star Plan"
                save_billing_history(user_subscription.user, plan_name, amount, status="Cancelled")
        return Response(status=200)
    

def save_payment_method(user, payment_method_id_):
    try:
        pm = stripe.PaymentMethod.retrieve(payment_method_id_)
        card = pm.get("card", {})
        card_last4 = card.get("last4")
        card_brand = card.get("brand")
        exp_month = card.get("exp_month")
        exp_year = card.get("exp_year")
        card_fingerprint = card.get("fingerprint")
        
        existing = PaymentMethod.objects.filter(user=user, card_last4=card_last4, card_brand=card_brand, exp_month=exp_month, exp_year=exp_year,).first()
        if not existing and card_fingerprint:
            existing = PaymentMethod.objects.filter(user=user, card_fingerprint=card_fingerprint).first()

        PaymentMethod.objects.filter(user=user).update(is_default=False)
        if existing:
            existing.is_default = True
            existing.stripe_payment_method_id = payment_method_id_
            existing.card_fingerprint = card_fingerprint
            existing.save(update_fields=["is_default", "stripe_payment_method_id", "card_fingerprint"])
    
            StripeCustomer.objects.filter(user=user).update(
                stripe_default_payment_id=payment_method_id_,
                stripe_fringerprint=card_fingerprint
            )
            return existing
        else:
            new_pm = PaymentMethod.objects.create(
                user=user,
                stripe_payment_method_id=payment_method_id_,
                card_last4=card_last4,
                card_brand=card_brand,
                exp_month=exp_month,
                exp_year=exp_year,
                card_fingerprint=card_fingerprint,
                is_default=True,
            )
            StripeCustomer.objects.filter(user=user).update(
                stripe_default_payment_id=payment_method_id_,
                stripe_fringerprint=card_fingerprint
            )
            return new_pm

    except Exception as e:
        logger.error(f"Failed to save payment method: {e}")
        return None



def save_billing_history(user, plan, amount, status):
    BillingHistory.objects.create(
        user=user,
        plan_name=plan if plan else "",
        amount=amount,
        status=status,
        billing_time=timezone.now(),
    )

    

class RenewNowAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        user = request.user

        active_sub = UserSubscription.objects.filter(user=user, is_active=True).first()
        if active_sub:
            return Response({
                "status": "Error",
                "message": "User already has an active subscription."
            }, status=400)

        sub = UserSubscription.objects.filter(user=user, is_active=False).first()
        if not sub:
            return Response({
                "status": "Error",
                "message": "No inactive subscription found to renew."
            }, status=404)

        try:
            stripe_sub = stripe.Subscription.retrieve(sub.stripe_subscription_id)

            if stripe_sub.status == "canceled":
                customer = stripe.Customer.retrieve(user.stripe_customer_id)
                default_payment_method = customer.get("invoice_settings", {}).get("default_payment_method")
                if not default_payment_method:
                    return Response({
                        "status": "Error",
                        "message": "No default payment method found. So make subscription through the buy subscription button."
                    }, status=400)

                new_sub = stripe.Subscription.create(
                    customer=user.stripe_customer_id,
                    items=[{"price": sub.plan.stripe_price_id}],
                    expand=["latest_invoice.payment_intent"]
                )

                sub.stripe_subscription_id = new_sub.id
                sub.is_active = True
                sub.is_auto_renew = True
                sub.end_date = timezone.now().date() + timedelta(days=30)
                sub.save(update_fields=["stripe_subscription_id", "is_active", "is_auto_renew", "end_date"])

                return Response({
                    "status": "Success",
                    "message": "Subscription renewed successfully (new subscription created)",
                    "subscription_id": new_sub.id
                }, status=200)

            else:
                stripe.Subscription.modify(
                    sub.stripe_subscription_id,
                    cancel_at_period_end=False
                )
                sub.is_active = True
                sub.is_auto_renew = True
                sub.save(update_fields=["is_active", "is_auto_renew"])

                return Response({
                    "status": "Success",
                    "message": "Subscription renewed successfully (reactivated)",
                    "subscription_id": sub.stripe_subscription_id
                }, status=200)

        except stripe.error.StripeError as e:
            logger.error(f"Stripe error while renewing: {e}")
            return Response({"status": "Error", "message": str(e)}, status=400)
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            return Response({"status": "Error", "message": "Unexpected error occurred."}, status=500)


