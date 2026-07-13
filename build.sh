#!/usr/bin/env bash
# Render build command: runs on every deploy.
set -o errexit

pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate

# One-time superuser bootstrap for platforms without shell access (e.g.
# Render's free tier). Only runs if all three env vars are set AND that
# username doesn't already exist — safe to leave this in permanently, and
# safe to delete the env vars from Render afterwards (nothing here depends
# on them being present once the account has been created).
python manage.py shell -c "
from django.contrib.auth.models import User
import os
username = os.environ.get('DJANGO_SUPERUSER_USERNAME')
email = os.environ.get('DJANGO_SUPERUSER_EMAIL', '')
password = os.environ.get('DJANGO_SUPERUSER_PASSWORD')
if username and password and not User.objects.filter(username=username).exists():
    User.objects.create_superuser(username, email, password)
    print('Superuser created:', username)
elif username:
    print('Superuser already exists, skipping:', username)
"
