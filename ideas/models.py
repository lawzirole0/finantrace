from django.db import models
from django.contrib.auth.models import User


class UserIdea(models.Model):
    STATUS_CHOICES = [
        ('idea', 'Idea'),
        ('planning', 'Planning'),
        ('saving', 'Saving'),
        ('launching', 'Launching'),
        ('launched', 'Launched'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ideas', db_index=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    analysis = models.JSONField(null=True, blank=True, help_text="AI-generated structured analysis")
    is_analyzed = models.BooleanField(default=False)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='idea', db_index=True)
    target_budget = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="Total amount needed to launch")
    amount_saved = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="Amount saved so far toward this idea")
    launch_date = models.DateField(null=True, blank=True, help_text="Target date to launch")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def savings_progress(self):
        if self.target_budget <= 0:
            return 0
        return min(100, round((self.amount_saved / self.target_budget) * 100))

    @property
    def weekly_savings_needed(self):
        if not self.launch_date or self.target_budget <= 0:
            return 0
        from django.utils import timezone
        weeks_left = max(1, (self.launch_date - timezone.now().date()).days // 7)
        remaining = max(0, self.target_budget - self.amount_saved)
        return remaining / weeks_left

    @property
    def total_invested(self):
        return self.idea_expenses.aggregate(total=models.Sum('amount'))['total'] or 0


class IdeaExpense(models.Model):
    CATEGORY_CHOICES = [
        ('equipment', 'Equipment'),
        ('supplies', 'Supplies'),
        ('marketing', 'Marketing'),
        ('registration', 'Registration & Permits'),
        ('rent', 'Rent & Space'),
        ('transport', 'Transport'),
        ('digital', 'Digital Tools & Software'),
        ('training', 'Training & Courses'),
        ('inventory', 'Inventory'),
        ('other', 'Other'),
    ]
    idea = models.ForeignKey(UserIdea, on_delete=models.CASCADE, related_name='idea_expenses', db_index=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='idea_expenses', db_index=True)
    description = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    category = models.CharField(max_length=15, choices=CATEGORY_CHOICES, default='other')
    date = models.DateField(db_index=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.idea.title}: {self.description} - ₦{self.amount}"


class IdeaReminder(models.Model):
    FREQUENCY_CHOICES = [
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reminders')
    idea = models.ForeignKey(UserIdea, on_delete=models.CASCADE, related_name='reminders')
    frequency = models.CharField(max_length=10, choices=FREQUENCY_CHOICES)
    time = models.TimeField(default="09:00")
    day_of_week = models.IntegerField(default=0, help_text="0=Mon..6=Sun, only for weekly")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['frequency', 'time']

    def __str__(self):
        return f"{self.idea.title} - {self.frequency} @ {self.time}"


class Idea(models.Model):
    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]
    RISK_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
    ]
    INDUSTRY_CHOICES = [
        ('fintech', 'FinTech & SaaS'),
        ('energy', 'Sustainable Energy'),
        ('health', 'Health & Wellness'),
        ('edtech', 'EdTech'),
        ('food', 'Food & Agriculture'),
        ('retail', 'Retail & Trade'),
        ('services', 'Services'),
        ('fashion', 'Fashion & Beauty'),
        ('logistics', 'Transport & Delivery'),
        ('creative', 'Creative & Media'),
        ('education', 'Education & Training'),
        ('manufacturing', 'Manufacturing'),
    ]
    title = models.CharField(max_length=200)
    description = models.TextField()
    long_description = models.TextField(blank=True, help_text="Full analysis text")
    industry = models.CharField(max_length=20, choices=INDUSTRY_CHOICES, db_index=True)
    market_demand = models.IntegerField(help_text="Percentage 0-100")
    ease_of_entry = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, db_index=True)
    risk_level = models.CharField(max_length=10, choices=RISK_CHOICES, default='medium', db_index=True)
    profit_range_min = models.IntegerField(help_text="Min yearly profit in USD")
    profit_range_max = models.IntegerField(help_text="Max yearly profit in USD")
    monthly_revenue_min = models.IntegerField(default=0, help_text="Est. monthly revenue min")
    monthly_revenue_max = models.IntegerField(default=0, help_text="Est. monthly revenue max")
    startup_cost_min = models.IntegerField(default=0, help_text="Min startup cost in USD")
    startup_cost_max = models.IntegerField(default=0, help_text="Max startup cost in USD")
    time_to_revenue = models.IntegerField(default=3, help_text="Months to first revenue")
    time_to_profit = models.IntegerField(default=6, help_text="Months to profitability")
    growth_potential = models.IntegerField(default=50, help_text="Long-term growth score 0-100")
    why_now = models.TextField(blank=True, help_text="Why this is a good time for this idea")
    steps_to_start = models.TextField(blank=True, help_text="Key steps to launch (one per line)")
    key_metrics = models.TextField(blank=True, help_text="KPIs to track (one per line)")
    strategies = models.TextField(blank=True, help_text="Different success strategies (one per line)")
    getting_started_guide = models.TextField(blank=True, help_text="Step-by-step getting started guide")
    market_guide = models.TextField(blank=True, help_text="Customers, pricing, and revenue streams guide")
    marketing_guide = models.TextField(blank=True, help_text="How to find and keep customers guide")
    growth_guide = models.TextField(blank=True, help_text="Scaling, expansion, and mindset guide")
    resources_guide = models.TextField(blank=True, help_text="Suppliers, tools, permits, and training guide")
    icon = models.CharField(max_length=50, default="currency_exchange")
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['industry', 'is_active']),
            models.Index(fields=['risk_level', 'is_active']),
            models.Index(fields=['ease_of_entry', 'is_active']),
            models.Index(fields=['startup_cost_min', 'is_active']),
        ]

    def __str__(self):
        return self.title
