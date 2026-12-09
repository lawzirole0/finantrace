from django.db import migrations, models


class Migration(migrations.Migration):
    """Capture client's GPS location when posting a skill call so workers can find them."""

    dependencies = [
        ('delivery', '0015_performance_indexes'),
    ]

    operations = [
        migrations.AddField(
            model_name='skillcall',
            name='client_lat',
            field=models.DecimalField(decimal_places=6, help_text="Client's GPS latitude when posting (shared so workers can find them)", max_digits=9, null=True, blank=True),
        ),
        migrations.AddField(
            model_name='skillcall',
            name='client_lng',
            field=models.DecimalField(decimal_places=6, help_text="Client's GPS longitude when posting (shared so workers can find them)", max_digits=9, null=True, blank=True),
        ),
        migrations.AddField(
            model_name='skillcall',
            name='client_location_at',
            field=models.DateTimeField(blank=True, help_text='When the client shared this location', null=True),
        ),
    ]