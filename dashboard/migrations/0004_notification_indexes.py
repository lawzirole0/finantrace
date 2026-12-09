from django.db import migrations, models


class Migration(migrations.Migration):
    """Add indexes for Notification — queried on every page load for unread count."""

    dependencies = [
        ('dashboard', '0003_alter_notification_notification_type'),
    ]

    operations = [
        migrations.AddIndex(
            model_name='notification',
            index=models.Index(fields=['user', 'is_read'], name='notif_user_unread_idx'),
        ),
        migrations.AddIndex(
            model_name='notification',
            index=models.Index(fields=['user', '-created_at'], name='notif_user_date_idx'),
        ),
    ]
