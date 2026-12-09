from django.contrib import admin, messages as django_messages
from django.contrib.auth.models import User
from django.utils import timezone
from .disputes import (
    resolve_delivery_refund,
    resolve_delivery_release,
    resolve_hire_refund,
    resolve_hire_release,
)
from .reviews import approve_hire_work, reject_hire_report
from .models import Delivery, DeliveryTracking, SkillListing, HireRequest, DeliveryRating, SkillRating, AccountReport


@admin.register(Delivery)
class DeliveryAdmin(admin.ModelAdmin):
    list_display = ('tracking_number', 'poster', 'rider', 'pickup_area', 'dropoff_area', 'fee',
                    'status', 'payment_method', 'payment_status', 'escrow_amount', 'commission', 'created_at')
    list_filter = ('status', 'payment_status', 'payment_method', 'pickup_state', 'dropoff_state')
    search_fields = ('tracking_number', 'item_description', 'poster__username', 'poster__email', 'rider__username')
    date_hierarchy = 'created_at'
    list_select_related = ('poster', 'rider')
    readonly_fields = ('dispute_reason', 'dispute_evidence', 'disputed_at', 'dispute_resolved_at', 'dispute_resolution')
    actions = ['action_refund_poster', 'action_release_rider']

    @admin.action(description='Resolve dispute: REFUND the poster (platform keeps fee)')
    def action_refund_poster(self, request, queryset):
        count = 0
        for delivery in queryset.filter(status='disputed'):
            resolve_delivery_refund(delivery, by_user=request.user)
            count += 1
        self.message_user(request, f'{count} disputed delivery(ies) refunded to the poster (fee kept).')

    @admin.action(description='Resolve dispute: RELEASE payment to the rider')
    def action_release_rider(self, request, queryset):
        count = 0
        for delivery in queryset.filter(status='disputed'):
            resolve_delivery_release(delivery, by_user=request.user)
            count += 1
        self.message_user(request, f'{count} disputed delivery(ies) released to the rider.')


@admin.register(DeliveryTracking)
class DeliveryTrackingAdmin(admin.ModelAdmin):
    list_display = ('delivery', 'status', 'note', 'created_at')
    list_filter = ('status',)


@admin.register(SkillListing)
class SkillListingAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'category', 'state', 'charge', 'is_active', 'created_at')
    list_filter = ('category', 'state', 'is_active')
    search_fields = ('title', 'user__username', 'user__email', 'area')
    date_hierarchy = 'created_at'


@admin.register(HireRequest)
class HireRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'skill', 'client', 'item', 'status', 'payment_method',
                    'payment_status', 'escrow_amount', 'commission', 'created_at')
    list_filter = ('status', 'payment_status', 'payment_method', 'state')
    search_fields = ('item', 'client__username', 'client__email', 'skill__title', 'skill__user__username')
    date_hierarchy = 'created_at'
    readonly_fields = ('created_at', 'updated_at', 'dispute_reason', 'dispute_evidence',
                       'disputed_at', 'dispute_resolved_at', 'dispute_resolution',
                       'work_report', 'report_submitted_at', 'report_review_note')
    list_select_related = ('skill', 'client', 'skill__user')
    actions = ['action_approve_work', 'action_reject_report', 'action_refund_client', 'action_release_worker']

    @admin.action(description='Approve work → release payment to the worker (fee kept)')
    def action_approve_work(self, request, queryset):
        count = 0
        for hire in queryset.filter(status='under_review'):
            approve_hire_work(hire, by_user=request.user)
            count += 1
        self.message_user(request, f'{count} order(s) approved — payment released to the worker.')

    @admin.action(description='Return report to the worker for resubmission')
    def action_reject_report(self, request, queryset):
        count = 0
        for hire in queryset.filter(status='under_review'):
            reject_hire_report(hire, by_user=request.user)
            count += 1
        self.message_user(request, f'{count} report(s) returned to the worker.')

    @admin.action(description='Resolve dispute: REFUND the client (platform keeps 5%% fee)')
    def action_refund_client(self, request, queryset):
        count = 0
        for hire in queryset.filter(status='disputed'):
            resolve_hire_refund(hire, by_user=request.user)
            count += 1
        self.message_user(request, f'{count} disputed order(s) refunded to the client (fee kept).')

    @admin.action(description='Resolve dispute: RELEASE payment to the worker')
    def action_release_worker(self, request, queryset):
        count = 0
        for hire in queryset.filter(status='disputed'):
            resolve_hire_release(hire, by_user=request.user)
            count += 1
        self.message_user(request, f'{count} dispute(s) released to the worker.')


@admin.register(DeliveryRating)
class DeliveryRatingAdmin(admin.ModelAdmin):
    list_display = ('delivery', 'rater', 'rider', 'stars', 'created_at')
    list_filter = ('stars',)


@admin.register(SkillRating)
class SkillRatingAdmin(admin.ModelAdmin):
    list_display = ('hire_request', 'client', 'worker', 'stars', 'created_at')
    list_filter = ('stars',)


@admin.register(AccountReport)
class AccountReportAdmin(admin.ModelAdmin):
    list_display = ('target_user', 'reporter', 'reason', 'status', 'created_at')
    list_filter = ('status', 'reason')
    search_fields = ('reporter__username', 'target_user__username', 'note', 'admin_note')
    readonly_fields = ('reporter', 'target_user', 'reason', 'note', 'delivery', 'hire',
                       'skill_listing', 'skill_call', 'created_at', 'updated_at')
    actions = ['mark_reviewed', 'mark_dismissed', 'issue_warning', 'suspend_user_7d', 'suspend_user_30d']

    @admin.action(description='Mark selected reports as reviewed')
    def mark_reviewed(self, request, queryset):
        count = queryset.filter(status='open').update(status='reviewed')
        self.message_user(request, f'{count} report(s) marked as reviewed.')

    @admin.action(description='Dismiss selected reports')
    def mark_dismissed(self, request, queryset):
        count = queryset.filter(status='open').update(status='dismissed')
        self.message_user(request, f'{count} report(s) dismissed.')

    @admin.action(description='Issue 1 warning (3 = auto-suspend)')
    def issue_warning(self, request, queryset):
        from accounts.models import UserProfile
        target_ids = queryset.filter(status='open').values_list('target_user_id', flat=True).distinct()
        count = 0
        for uid in target_ids:
            try:
                prof = UserProfile.objects.get(user_id=uid)
            except UserProfile.DoesNotExist:
                continue
            prof.warnings_count += 1
            if prof.warnings_count >= 3:
                prof.is_suspended = True
                prof.suspended_reason = f'3 warnings received — last by {request.user.username}'
                prof.suspended_until = None  # permanent until admin lifts
                prof.save(update_fields=['warnings_count', 'is_suspended', 'suspended_until', 'suspended_reason'])
            else:
                prof.save(update_fields=['warnings_count'])
            count += 1
        queryset.filter(status='open').update(status='acted')
        self.message_user(request, f'{count} user(s) warned. At 3 warnings, auto-suspended.')

    @admin.action(description='Suspend selected targets for 7 days')
    def suspend_user_7d(self, request, queryset):
        from accounts.models import UserProfile
        self._suspend_targets(request, queryset, days=7)

    @admin.action(description='Suspend selected targets for 30 days')
    def suspend_user_30d(self, request, queryset):
        from accounts.models import UserProfile
        self._suspend_targets(request, queryset, days=30)

    def _suspend_targets(self, request, queryset, days):
        from accounts.models import UserProfile
        target_ids = queryset.filter(status='open').values_list('target_user_id', flat=True).distinct()
        count = 0
        for uid in target_ids:
            try:
                prof = UserProfile.objects.get(user_id=uid)
            except UserProfile.DoesNotExist:
                continue
            prof.is_suspended = True
            prof.suspended_until = timezone.now() + timezone.timedelta(days=days)
            prof.suspended_reason = f'Suspended {days}d by admin {request.user.username}'
            prof.save(update_fields=['is_suspended', 'suspended_until', 'suspended_reason'])
            count += 1
        queryset.filter(status='open').update(status='acted')
        self.message_user(request, f'{count} user(s) suspended for {days} days.')
