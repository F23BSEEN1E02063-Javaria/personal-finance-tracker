# Yeh file load hote hi Celery app automatically load ho jayegi
from .celery import app as celery_app

__all__ = ('celery_app',)