from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0003_alter_profile_academic_level'),
    ]
    operations = [
        migrations.AddField(
            model_name='profile',
            name='national_id',
            field=models.ImageField(blank=True, null=True, upload_to='verification/ids/'),
        ),
        migrations.AddField(
            model_name='profile',
            name='water_bill',
            field=models.ImageField(blank=True, null=True, upload_to='verification/bills/'),
        ),
        migrations.AddField(
            model_name='profile',
            name='verification_status',
            field=models.CharField(
                choices=[('unsubmitted','Not Submitted'),('pending','Pending Review'),('verified','Verified'),('rejected','Rejected')],
                default='unsubmitted',
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name='profile',
            name='verification_note',
            field=models.TextField(blank=True),
        ),
    ]
