import os

from celery import Celery

# Point Celery at Django settings so tasks can use the ORM, models, etc.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('config')

# Read any CELERY_* keys from Django settings (broker URL, backend, etc.).
app.config_from_object('django.conf:settings', namespace='CELERY')

# Find tasks.py in every installed app automatically.
app.autodiscover_tasks()
