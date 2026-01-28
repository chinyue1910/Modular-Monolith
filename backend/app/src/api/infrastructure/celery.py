from celery import Celery

from src.config import celery_settings


def create_celery_app() -> Celery:
    celery_app = Celery(
        main="Celery",
        broker=celery_settings.BROKER_ADDRESS,
        backend=celery_settings.BACKEND_ADDRESS,
    )

    celery_app.conf.update(timezone="Asia/Taipei", enable_utc=False)

    return celery_app
