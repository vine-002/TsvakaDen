from django.db import migrations, models
import django.core.validators
import accounts.models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0004_profile_verification'),
    ]

    operations = [
        migrations.AlterField(
            model_name='profile',
            name='national_id',
            field=models.FileField(
                blank=True,
                null=True,
                upload_to=accounts.models.verification_upload_path,
                validators=[django.core.validators.FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'pdf'])],
            ),
        ),
        migrations.AlterField(
            model_name='profile',
            name='water_bill',
            field=models.FileField(
                blank=True,
                null=True,
                upload_to=accounts.models.verification_upload_path,
                validators=[django.core.validators.FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'pdf'])],
            ),
        ),
    ]
