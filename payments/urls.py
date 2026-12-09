from django.urls import path
from landing.views import pricing_view
from . import views

urlpatterns = [
    path('', pricing_view, name='payments_pricing'),
    path('manage/', views.manage_subscription_view, name='manage_subscription'),
    path('cancel/', views.cancel_subscription_view, name='cancel_subscription'),
    path('flutterwave/pay/<int:hire_id>/', views.flutterwave_pay, name='flutterwave_pay'),
    path('flutterwave/callback/', views.flutterwave_callback, name='flutterwave_callback'),
    path('flutterwave/webhook/', views.flutterwave_webhook, name='flutterwave_webhook'),
]
