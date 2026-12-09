from django.db import migrations, models


class Migration(migrations.Migration):
    """
    Performance indexes for 1M-user scale.

    Each index targets the most frequent ORM query patterns:
    - HireRequest: client lookups, skill+status filtering
    - Delivery: status+poster, rider lookups, state filtering
    - SkillListing: user lookups, category+state feed queries
    - SkillRating: worker average ratings
    """

    dependencies = [
        ('delivery', '0014_hire_eta'),
    ]

    operations = [
        # HireRequest — the most queried model
        migrations.AddIndex(
            model_name='hirerequest',
            index=models.Index(fields=['client', 'status'], name='hire_client_status_idx'),
        ),
        migrations.AddIndex(
            model_name='hirerequest',
            index=models.Index(fields=['skill', 'status', '-created_at'], name='hire_skill_status_idx'),
        ),

        # Delivery — status, poster, rider, state queries
        migrations.AddIndex(
            model_name='delivery',
            index=models.Index(fields=['poster', 'status'], name='deliv_poster_status_idx'),
        ),
        migrations.AddIndex(
            model_name='delivery',
            index=models.Index(fields=['rider', 'status'], name='deliv_rider_status_idx'),
        ),
        migrations.AddIndex(
            model_name='delivery',
            index=models.Index(fields=['status', 'pickup_state', 'dropoff_state'], name='deliv_status_states_idx'),
        ),

        # SkillListing — user lookups, feed queries
        migrations.AddIndex(
            model_name='skilllisting',
            index=models.Index(fields=['user', 'is_active'], name='skill_user_active_idx'),
        ),

        # SkillRating — worker average ratings
        migrations.AddIndex(
            model_name='skillrating',
            index=models.Index(fields=['worker', '-created_at'], name='skillrating_worker_idx'),
        ),
    ]
