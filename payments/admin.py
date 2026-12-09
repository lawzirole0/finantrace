from django.contrib import admin
from .models import PayoutAccount, UserPayoutAccount, Subscription, FlutterwavePayment

@admin.register(PayoutAccount)
class PayoutAccountAdmin(admin.ModelAdmin):
    list_display = ['account_name', 'bank_name', 'account_number', 'currency', 'is_active', 'updated_at']
    list_filter = ['is_active', 'bank_name']
    search_fields = ['account_name', 'account_number', 'bank_name']
    list_editable = ['is_active']

@admin.register(UserPayoutAccount)
class UserPayoutAccountAdmin(admin.ModelAdmin):
    list_display = ['user', 'account_name', 'bank_name', 'account_number', 'updated_at']
    list_filter = ['bank_name']
    search_fields = ['user__username', 'user__email', 'account_name', 'account_number']

@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ['user', 'plan', 'is_active', 'started_at', 'renews_at']
    list_filter = ['plan', 'is_active']
    search_fields = ['user__username', 'user__email']
    fields = ['user', 'plan', 'is_active', 'started_at', 'renews_at']


@admin.register(FlutterwavePayment)
class FlutterwavePaymentAdmin(admin.ModelAdmin):
    list_display = ['tx_ref', 'user', 'hire', 'amount', 'currency', 'status',
                    'payment_method', 'transfer_status', 'transfer_amount', 'created_at']
    list_filter = ['status', 'transfer_status', 'payment_method', 'currency']
    search_fields = ['tx_ref', 'flutterwave_charge_id', 'transfer_ref',
                     'user__username', 'user__email']
    date_hierarchy = 'created_at'
    readonly_fields = ['created_at', 'updated_at']
    list_select_related = ['user', 'hire']
