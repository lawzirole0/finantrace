import secrets
import string

from django.contrib.auth.models import User
from django.core.cache import cache
from django.db import models
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from accounts.currencies import CURRENCY_CHOICES
from accounts.states import NIGERIAN_STATES

PEOPLE_NEAR_CACHE_KEY = 'finantrace:people_near:aggregates'


def generate_tracking_number():
    alphabet = string.ascii_uppercase + string.digits
    alphabet = alphabet.replace('O', '').replace('0', '').replace('I', '').replace('1', '')
    for _ in range(50):
        code = 'DLV-' + ''.join(secrets.choice(alphabet) for _ in range(6))
        if not Delivery.objects.filter(tracking_number=code).exists():
            return code
    return 'DLV-' + ''.join(secrets.choice(alphabet) for _ in range(6))


PAYMENT_METHOD_CHOICES = [
    ('escrow', 'Escrow'),
    ('bank_transfer', 'Bank Transfer'),
    ('flutterwave', 'Flutterwave'),
]

PAYMENT_STATUS_CHOICES = [
    ('none', 'Not Paid'),
    ('held', 'In Escrow'),
    ('released', 'Paid Out'),
    ('refunded', 'Refunded'),
]


class Delivery(models.Model):
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('picked_up', 'Picked Up'),
        ('awaiting_approval', 'Awaiting Approval'),
        ('disputed', 'Disputed — Under Review'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
    ]

    tracking_number = models.CharField(max_length=20, unique=True, db_index=True, editable=False)
    poster = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posted_deliveries', db_index=True)
    rider = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='accepted_deliveries', db_index=True)
    item_description = models.CharField(max_length=200, help_text="What are you sending? e.g. 2 cartons of shoes")
    pickup_area = models.CharField(max_length=100, help_text="Area to be picked up from, e.g. Yaba, Lagos")
    dropoff_area = models.CharField(max_length=100, help_text="Area to be dropped off at, e.g. Ikeja, Lagos")
    pickup_state = models.CharField(max_length=30, choices=NIGERIAN_STATES, blank=True, default='', db_index=True)
    dropoff_state = models.CharField(max_length=30, choices=NIGERIAN_STATES, blank=True, default='', db_index=True)
    pickup_address = models.CharField(max_length=200, blank=True, help_text="Doorstep pickup address — street and house number")
    dropoff_address = models.CharField(max_length=200, blank=True, help_text="Doorstep delivery address — street and house number")
    fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    currency = models.CharField(max_length=5, choices=CURRENCY_CHOICES, default='NGN')
    commission = models.DecimalField(max_digits=12, decimal_places=2, default=400, help_text="Platform fee (₦) taken from escrow on client approval")
    payment_method = models.CharField(max_length=13, choices=PAYMENT_METHOD_CHOICES, default='escrow', help_text="How the rider gets paid")
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='none', db_index=True)
    escrow_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0, help_text="Agreed fee (₦) — held in escrow")
    dispute_reason = models.TextField(blank=True, default='', help_text="Why the poster raised this dispute")
    dispute_evidence = models.TextField(blank=True, default='', help_text="Evidence described or linked by the poster")
    disputed_at = models.DateTimeField(null=True, blank=True)
    dispute_resolved_at = models.DateTimeField(null=True, blank=True)
    dispute_resolution = models.CharField(max_length=20, blank=True, default='', help_text="How it was resolved: refunded or released")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open', db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['status', 'pickup_state', '-created_at']),
            models.Index(fields=['poster', 'status'], name='deliv_poster_status_idx'),
            models.Index(fields=['rider', 'status'], name='deliv_rider_status_idx'),
            models.Index(fields=['status', 'pickup_state', 'dropoff_state'], name='deliv_status_states_idx'),
        ]

    def __str__(self):
        return f"{self.tracking_number} — {self.item_description}"

    def save(self, *args, **kwargs):
        if not self.tracking_number:
            self.tracking_number = generate_tracking_number()
        super().save(*args, **kwargs)


class DeliveryTracking(models.Model):
    delivery = models.ForeignKey(Delivery, on_delete=models.CASCADE, related_name='tracking_events')
    status = models.CharField(max_length=20, choices=Delivery.STATUS_CHOICES)
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']

    def __str__(self):
        return f"{self.delivery.tracking_number} — {self.get_status_display()}"


class SkillListing(models.Model):
    CATEGORY_CHOICES = [
        ('mechanic', 'Mechanic'),
        ('barbing', 'Barbing'),
        ('tailor', 'Tailor'),
        ('nailtech', 'Nail Tech'),
        ('makeup', 'Makeup'),
        ('drycleaner', 'Dry Cleaner'),
        ('electrician', 'Electrician'),
        ('plumber', 'Plumber'),
        ('welder', 'Welder'),
        ('carpenter', 'Carpenter'),
        ('painter', 'Painter'),
        ('cleaner', 'Cleaner'),
        ('caterer', 'Caterer'),
        ('photographer', 'Photographer'),
        ('hairdresser', 'Hairdresser'),
        ('driver', 'Driver'),
        ('vulcanizer', 'Vulcanizer'),
        ('pos_agent', 'POS Agent'),
        ('other', 'Other Skill'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='skill_listings', db_index=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other', db_index=True)
    title = models.CharField(max_length=200, help_text="What do you offer? e.g. Tailor — kaftan & native outfits")
    description = models.TextField(blank=True, help_text="Tell customers about your work.")
    area = models.CharField(max_length=100, help_text="Where do you work? e.g. Yaba, Lagos")
    state = models.CharField(max_length=30, choices=NIGERIAN_STATES, blank=True, default='', db_index=True, help_text="Which state do you work in?")
    charge = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="Fixed price for the service (₦)")
    currency = models.CharField(max_length=5, choices=CURRENCY_CHOICES, default='NGN')
    is_active = models.BooleanField(default=True, help_text="Show this listing in the Market")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['state', 'is_active']),
            models.Index(fields=['category', 'state', 'is_active']),
            models.Index(fields=['user', 'is_active'], name='skill_user_active_idx'),
        ]

    def __str__(self):
        return f"{self.get_category_display()} — {self.title}"


class HireRequest(models.Model):
    STATUS_CHOICES = [
        ('requested', 'Requested'),
        ('accepted', 'Accepted'),
        ('in_progress', 'In Progress'),
        ('under_review', 'Under Review'),
        ('awaiting_approval', 'Awaiting Approval'),
        ('disputed', 'Disputed — Under Review'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    skill = models.ForeignKey(SkillListing, on_delete=models.CASCADE, related_name='hire_requests', db_index=True)
    skill_call = models.ForeignKey('SkillCall', on_delete=models.SET_NULL, null=True, blank=True, related_name='hire_requests', help_text="Skill Call this order was claimed from")
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name='hire_requests_made', db_index=True)
    item = models.CharField(max_length=200, help_text="What do you need? e.g. 2 kaftans, a full set of gel nails")
    details = models.TextField(blank=True, help_text="Extra details — style, colour, any instructions")
    quantity = models.PositiveIntegerField(null=True, blank=True, help_text="Optional — how many?")
    when_needed = models.DateField(null=True, blank=True, help_text="Optional — when do you need it?")
    where = models.CharField(max_length=100, blank=True, help_text="Optional — where should the work be done or delivered?")
    state = models.CharField(max_length=30, choices=NIGERIAN_STATES, blank=True, default='', db_index=True, help_text="Which state do you need this work in?")
    budget = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, help_text="Optional — your budget (₦)")
    currency = models.CharField(max_length=5, choices=CURRENCY_CHOICES, default='NGN')
    commission = models.DecimalField(max_digits=12, decimal_places=2, default=400, help_text="Platform fee (₦) taken from escrow on client approval")
    payment_method = models.CharField(max_length=13, choices=PAYMENT_METHOD_CHOICES, default='escrow', help_text="How the worker gets paid")
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='none', db_index=True)
    escrow_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0, help_text="Agreed service charge (₦) — held in escrow")
    dispute_reason = models.TextField(blank=True, default='', help_text="Why the client raised this dispute")
    dispute_evidence = models.TextField(blank=True, default='', help_text="Evidence described or linked by the client")
    disputed_at = models.DateTimeField(null=True, blank=True)
    dispute_resolved_at = models.DateTimeField(null=True, blank=True)
    dispute_resolution = models.CharField(max_length=20, blank=True, default='', help_text="How it was resolved: refunded or released")
    work_report = models.TextField(blank=True, default='', help_text="Worker's written report of the completed work")
    report_submitted_at = models.DateTimeField(null=True, blank=True)
    report_review_note = models.CharField(max_length=200, blank=True, default='', help_text="Why a work report was returned by review")
    share_location = models.BooleanField(default=False, help_text="Worker is sharing live location with the client on this order")
    recipient_name = models.CharField(max_length=150, blank=True, default='', help_text="If this order is for someone else — the loved one's name")
    recipient_phone = models.CharField(max_length=30, blank=True, default='', help_text="The recipient's phone number the worker should reach them on")
    recipient_relation = models.CharField(max_length=50, blank=True, default='', help_text="e.g. my mum, my sister, a friend")
    recipient_address = models.CharField(max_length=200, blank=True, default='', help_text="Where the recipient is — overrides 'where' for the worker")
    last_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    last_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    last_location_at = models.DateTimeField(null=True, blank=True)
    client_share_location = models.BooleanField(default=False, help_text="Client is sharing live location with the worker on this order")
    client_last_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    client_last_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    client_last_location_at = models.DateTimeField(null=True, blank=True)
    eta_minutes = models.PositiveSmallIntegerField(null=True, blank=True, help_text="Worker's estimated minutes until arrival")
    eta_set_at = models.DateTimeField(null=True, blank=True, help_text="When the worker last set their ETA")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='requested', db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['skill', 'status', '-created_at']),
            models.Index(fields=['skill', 'status', '-created_at'], name='hire_skill_status_idx'),
            models.Index(fields=['client', 'status'], name='hire_client_status_idx'),
        ]

    def __str__(self):
        return f"{self.client.username} → {self.skill.title}"

    @property
    def eta_at(self):
        if self.eta_set_at and self.eta_minutes:
            from datetime import timedelta
            return self.eta_set_at + timedelta(minutes=self.eta_minutes)
        return None


class HireLocationPing(models.Model):
    hire = models.ForeignKey(HireRequest, on_delete=models.CASCADE, related_name='location_pings')
    lat = models.DecimalField(max_digits=9, decimal_places=6)
    lng = models.DecimalField(max_digits=9, decimal_places=6)
    accuracy = models.DecimalField(max_digits=8, decimal_places=1, default=0, help_text="GPS accuracy in metres")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['hire', '-created_at']),
        ]

    def __str__(self):
        return f"Order #{self.hire_id} at {self.lat},{self.lng}"


class HireStatusEvent(models.Model):
    hire = models.ForeignKey(HireRequest, on_delete=models.CASCADE, related_name='tracking_events')
    status = models.CharField(max_length=20, choices=HireRequest.STATUS_CHOICES)
    note = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']

    def __str__(self):
        return f"{self.hire_id} — {self.get_status_display()}"


class DeliveryRating(models.Model):
    delivery = models.OneToOneField(Delivery, on_delete=models.CASCADE, related_name='rating')
    rater = models.ForeignKey(User, on_delete=models.CASCADE, related_name='delivery_ratings_given')
    rider = models.ForeignKey(User, on_delete=models.CASCADE, related_name='delivery_ratings_received', db_index=True)
    stars = models.PositiveSmallIntegerField(choices=[(i, i) for i in range(1, 6)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.rater.username} rated {self.rider.username} {self.stars}★"


class SkillRating(models.Model):
    hire_request = models.OneToOneField(HireRequest, on_delete=models.CASCADE, related_name='rating')
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name='skill_ratings_given')
    worker = models.ForeignKey(User, on_delete=models.CASCADE, related_name='skill_ratings_received', db_index=True)
    stars = models.PositiveSmallIntegerField(choices=[(i, i) for i in range(1, 6)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['worker', '-created_at'], name='skillrating_worker_idx'),
        ]

    def __str__(self):
        return f"{self.client.username} rated {self.worker.username} {self.stars}★"


class SkillCall(models.Model):
    """A client-first job post. Workers in the same area with a matching
    active listing can claim it directly, creating a HireRequest."""

    STATUS_CHOICES = [
        ('open', 'Open'),
        ('accepted', 'Accepted'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name='skill_calls', db_index=True)
    category = models.CharField(max_length=20, choices=SkillListing.CATEGORY_CHOICES, default='other', db_index=True)
    client_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, help_text="Client's GPS latitude when posting (shared so workers can find them)")
    client_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, help_text="Client's GPS longitude when posting (shared so workers can find them)")
    client_location_at = models.DateTimeField(null=True, blank=True, help_text="When the client shared this location")
    title = models.CharField(max_length=200, help_text="What work do you need done? e.g. Fix my generator")
    details = models.TextField(blank=True, help_text="More detail — what's wrong, what you need, any instructions")
    area = models.CharField(max_length=100, blank=True, help_text="Where is the work needed? e.g. Yaba, Lagos")
    state = models.CharField(max_length=30, choices=NIGERIAN_STATES, blank=True, default='', db_index=True)
    budget = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True, help_text="What you want to pay (₦)")
    currency = models.CharField(max_length=5, choices=CURRENCY_CHOICES, default='NGN')
    claimed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='claimed_skill_calls')
    listing = models.ForeignKey(SkillListing, on_delete=models.SET_NULL, null=True, blank=True, related_name='skill_calls')
    hire = models.ForeignKey(HireRequest, on_delete=models.SET_NULL, null=True, blank=True, related_name='skill_calls', help_text="The order created when this call was claimed")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open', db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'state', '-created_at']),
            models.Index(fields=['category', 'status', 'state']),
        ]

    def __str__(self):
        return f"{self.client.username} → {self.get_category_display()}: {self.title}"


class AccountReport(models.Model):
    REASON_CHOICES = [
        ('fraud', 'Fraud / Scam'),
        ('offensive', 'Abusive / Offensive content'),
        ('fake', 'Fake listing / Not real'),
        ('no_show', 'No-show / Kept me waiting'),
        ('payment', 'Off-platform payment attempt'),
        ('other', 'Other'),
    ]
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('reviewed', 'Reviewed'),
        ('dismissed', 'Dismissed'),
        ('acted', 'Action taken'),
    ]

    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports_filed', db_index=True)
    target_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports_received', db_index=True)
    reason = models.CharField(max_length=20, choices=REASON_CHOICES, db_index=True)
    note = models.TextField(blank=True, help_text="Any extra details from the reporter")
    delivery = models.ForeignKey(Delivery, on_delete=models.SET_NULL, null=True, blank=True, related_name='reports')
    hire = models.ForeignKey(HireRequest, on_delete=models.SET_NULL, null=True, blank=True, related_name='reports')
    skill_listing = models.ForeignKey(SkillListing, on_delete=models.SET_NULL, null=True, blank=True, related_name='reports')
    skill_call = models.ForeignKey(SkillCall, on_delete=models.SET_NULL, null=True, blank=True, related_name='reports')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='open', db_index=True)
    admin_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', '-created_at']),
            models.Index(fields=['target_user', 'status']),
        ]

    def __str__(self):
        return f"Report: {self.reporter.username} → {self.target_user.username} ({self.get_reason_display()})"


def _invalidate_people_near_cache(sender, instance, **kwargs):
    cache.delete(PEOPLE_NEAR_CACHE_KEY)


for _model in (SkillListing, SkillRating, DeliveryRating):
    post_save.connect(_invalidate_people_near_cache, sender=_model)
    post_delete.connect(_invalidate_people_near_cache, sender=_model)