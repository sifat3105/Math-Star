
from django.urls import path
from .views import (ActiveSubscriptionsAPIView, CreateCheckoutSessionAPIView, SubscriptionSuccessView, 
                    SubscriptionCancelView, PaymentMethodsAPIView,SubscriptionsPlanListAPIView,
                    WebhookAPIView, ToggleAutoRenewalView,AddCardView, AddCardSuccessView, 
                    AddCardCancelledView,RenewNowAPIView,RemoveCardView,BillingHistoryAPIView)

urlpatterns = [
    path('plan-list/',SubscriptionsPlanListAPIView.as_view(),name='plan-list'),
    path('user-active-plan/', ActiveSubscriptionsAPIView.as_view(), name='user-active-plan'),
    path('add-card/', AddCardView.as_view(), name='add-card'),
    path('add-card-success/', AddCardSuccessView.as_view(), name='add-card-success'),
    path('add-card-cancelled/', AddCardCancelledView.as_view(), name='add-card-cancelled'),
    path('remove-card/', RemoveCardView.as_view(), name='remove-card'),

    path('create-subscription/', CreateCheckoutSessionAPIView.as_view(), name='create-subscription'),
    path('subscription-success/', SubscriptionSuccessView.as_view(), name='subscription-success'),
    path('billing-history/', BillingHistoryAPIView.as_view(), name='billing-history'),
    path('subscription-cancel/', SubscriptionCancelView.as_view(), name='subscription-cancel'),
    path('payment-method/', PaymentMethodsAPIView.as_view(), name='payment-method'),
    path('webhook/', WebhookAPIView.as_view(), name='webhook'),
    path('toggle-auto-renewal/', ToggleAutoRenewalView.as_view(), name='toggle-auto-renewal'),
    path('renew-now/', RenewNowAPIView.as_view(), name='renew-now')
]
