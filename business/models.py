from django.db import models
from django.contrib.auth.models import User
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError


INDUSTRY_CHOICES = [
    ('tech', 'Technology'),
    ('retail', 'Retail & E-commerce'),
    ('food', 'Food & Beverage'),
    ('service', 'Service Business'),
    ('creator', 'Content Creation'),
    ('freelance', 'Freelancing'),
    ('manufacturing', 'Manufacturing'),
    ('agriculture', 'Agriculture'),
    ('health', 'Health & Wellness'),
    ('education', 'Education'),
    ('finance', 'Financial Services'),
    ('realestate', 'Real Estate'),
    ('transport', 'Transport & Logistics'),
    ('entertainment', 'Entertainment'),
    ('other', 'Other'),
]


class BusinessListing(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='business_listing', db_index=True)
    business_name = models.CharField(max_length=200)
    industry = models.CharField(max_length=30, choices=INDUSTRY_CHOICES, default='other', db_index=True)
    description = models.TextField(blank=True, help_text="Tell others about your business — what you do, who you serve, what makes you different.")
    location = models.CharField(max_length=200, blank=True, help_text="City, State (e.g. Lagos, Nigeria)")
    website = models.URLField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    logo_url = models.URLField(blank=True, help_text="Link to your business logo or image")
    instagram_handle = models.CharField(max_length=100, blank=True, help_text="Your Instagram username (without @)")
    whatsapp_number = models.CharField(max_length=50, blank=True, help_text="Your WhatsApp number with country code, e.g. +2348012345678")
    tiktok_handle = models.CharField(max_length=100, blank=True, help_text="Your TikTok username (without @)")
    is_published = models.BooleanField(default=False, help_text="Show your business in the community directory")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.business_name

    def clean(self):
        if self.website:
            validator = URLValidator()
            try:
                validator(self.website)
            except ValidationError:
                if not self.website.startswith(('http://', 'https://')):
                    self.website = 'https://' + self.website
                try:
                    validator(self.website)
                except ValidationError:
                    raise ValidationError({'website': 'Enter a valid URL.'})


class BusinessConnection(models.Model):
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name='following', db_index=True)
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name='followers', db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['follower', 'following']
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.follower.username} → {self.following.username}"


class Task(models.Model):
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('done', 'Done'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tasks')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending')
    due_date = models.DateField(null=True, blank=True)
    completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    @property
    def priority_order(self):
        order = {'urgent': 0, 'high': 1, 'medium': 2, 'low': 3}
        return order.get(self.priority, 4)

    def __str__(self):
        return self.title


class TaxRecord(models.Model):
    TAX_TYPE_CHOICES = [
        ('vat', 'VAT (7.5%)'),
        ('income_tax', 'Income Tax'),
        ('paye', 'PAYE'),
        ('withholding', 'Withholding Tax'),
        ('business_premises', 'Business Premises'),
        ('development_levy', 'Development Levy'),
        ('other', 'Other Tax'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tax_records', db_index=True)
    tax_type = models.CharField(max_length=20, choices=TAX_TYPE_CHOICES, default='vat', db_index=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.CharField(max_length=200, blank=True)
    date = models.DateField(db_index=True)
    paid = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date']
        indexes = [
            models.Index(fields=['user', 'tax_type']),
            models.Index(fields=['user', 'paid']),
        ]

    def __str__(self):
        return f"{self.get_tax_type_display()} - ₦{self.amount}"


class Contact(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='contacts')
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    company = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class BusinessNote(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='business_notes')
    title = models.CharField(max_length=200)
    content = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class DailyWorkLog(models.Model):
    CATEGORY_CHOICES = [
        ('admin', 'Admin & Paperwork'),
        ('client', 'Client Work'),
        ('meeting', 'Meetings'),
        ('marketing', 'Marketing & Sales'),
        ('operations', 'Operations'),
        ('personal', 'Personal Development'),
        ('planning', 'Planning & Strategy'),
        ('other', 'Other'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='work_logs', db_index=True)
    description = models.CharField(max_length=500)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')
    date = models.DateField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'date']),
        ]

    def __str__(self):
        return f"{self.date}: {self.description[:50]}"


class BusinessStrategy(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='business_strategy')
    vision = models.TextField(blank=True, help_text="Your big picture vision — where do you see your business in 5-10 years?")
    mission = models.TextField(blank=True, help_text="Your purpose — what problem do you solve and for whom?")
    core_values = models.TextField(blank=True, help_text="What principles guide your business decisions? (e.g. integrity, customer-first, innovation)")
    key_strategies = models.TextField(blank=True, help_text="Your main strategies to achieve your vision — what big moves will you make?")
    target_revenue = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True, help_text="Your annual revenue target (₦)")
    target_date = models.DateField(null=True, blank=True, help_text="When do you want to achieve this?")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Business strategies"

    def __str__(self):
        return f"{self.user.username}'s strategy"


class Goal(models.Model):
    CATEGORY_CHOICES = [
        ('business', 'Business Growth'),
        ('financial', 'Financial Target'),
        ('personal', 'Personal Development'),
        ('skill', 'Skill Building'),
        ('dream', 'Big Dream'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='goals')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='business')
    target_date = models.DateField(null=True, blank=True)
    achieved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['achieved', '-created_at']

    def __str__(self):
        return self.title
