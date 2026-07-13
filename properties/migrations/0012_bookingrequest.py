from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0004_profile_verification'),
        ('properties', '0011_alter_notification_notification_type_message_and_more'),
    ]
    operations = [
        migrations.CreateModel(
            name='BookingRequest',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('rental_type', models.CharField(choices=[('short_term','Short Term (Daily)'),('long_term','Long Term (Monthly)')], default='short_term', max_length=20)),
                ('move_in_date', models.DateField()),
                ('move_out_date', models.DateField(blank=True, null=True)),
                ('message', models.TextField(blank=True)),
                ('status', models.CharField(choices=[('pending','Pending'),('approved','Approved'),('rejected','Rejected'),('cancelled','Cancelled')], default='pending', max_length=20)),
                ('landlord_note', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('room', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='booking_requests', to='properties.room')),
                ('student', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='booking_requests', to='accounts.profile')),
            ],
            options={'ordering': ['-created_at']},
        ),
    ]
