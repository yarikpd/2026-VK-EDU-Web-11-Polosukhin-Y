import os

from celery import Celery


os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'AskVK.settings')

app = Celery('AskVK')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
