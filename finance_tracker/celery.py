import os
from celery import Celery
from celery.schedules import crontab

# Step 1: Django standard settings file ko register karein
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'finance_tracker.settings')

app = Celery('finance_tracker')                                # Celery instance with project name

# Step 2: Settings file se 'CELERY_' prefix ke sath configurations load karein
app.config_from_object('django.conf:settings', namespace='CELERY')

# Step 3: Autodiscover 'tasks.py' files across active apps (e.g., tracker/tasks.py)
app.autodiscover_tasks()

# Step 4: Celery Beat Schedules (Automated Scheduled Background Tasks)
app.conf.beat_schedule = {
    'process-recurring-transactions-midnight': {
        'task': 'tracker.tasks.process_recurring_transactions', # Task identification path
        'schedule': crontab(hour=0, minute=0),                 # Har roz raat exact 12:00 AM par trigger hoga
    },
    'check-monthly-budgets-and-send-alerts': {
        'task': 'tracker.tasks.check_budgets_and_alert',        # Task path to analyze budgets limits
        'schedule': crontab(day_of_month=1, hour=9, minute=0), # Har month ki 1st date ko subha 9:00 AM par run hoga
    }
}