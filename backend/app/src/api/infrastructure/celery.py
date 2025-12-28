from celery import Celery

from src.config import celery_settings

from .application import Application


def create_celery_app(application: Application) -> Celery:
    celery_app = Celery(
        main="Celery",
        broker=celery_settings.BROKER_ADDRESS,
        backend=celery_settings.BACKEND_ADDRESS,
    )

    @celery_app.task(name="ddd_bridge_task")
    async def ddd_bridge_task(job: str, **kwargs: object):
        await application.run_background_jobs(job=job, **kwargs)

    return celery_app
