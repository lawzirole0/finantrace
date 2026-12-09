from django.contrib import admin

from .models import PlatformFee, WaitingFee, Wallet, WalletTransaction


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ('user', 'balance', 'held', 'earned', 'spent')
    search_fields = ('user__username', 'user__email')


@admin.register(WalletTransaction)
class WalletTransactionAdmin(admin.ModelAdmin):
    list_display = ('wallet', 'kind', 'amount', 'created_at')
    list_filter = ('kind',)
    search_fields = ('wallet__user__username', 'wallet__user__email', 'note')
    date_hierarchy = 'created_at'


@admin.register(WaitingFee)
class WaitingFeeAdmin(admin.ModelAdmin):
    list_display = ('amount', 'status', 'hire', 'delivery', 'created_at')
    list_filter = ('status',)
    search_fields = ('hire__item', 'delivery__tracking_number')


@admin.register(PlatformFee)
class PlatformFeeAdmin(admin.ModelAdmin):
    list_display = ('kind', 'amount', 'status', 'created_at')
    list_filter = ('kind', 'status')
