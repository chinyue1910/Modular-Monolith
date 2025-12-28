from celery import Celery

from src.api.infrastructure import create_application, create_celery_app
from src.seedwork.infrastructure import Application


class Container:
    # celery application
    celery_app: Celery = create_celery_app()
    # Event Bus application
    application: Application = create_application(celery_app=celery_app)
