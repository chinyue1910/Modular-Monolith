from contextvars import ContextVar

from celery import Celery
from fastapi import Request

from src.api.infrastructure import create_application, create_celery_app
from src.seedwork.infrastructure import Application


class Container:
    active_request: ContextVar[Request] = ContextVar("active_request")
    # celery application
    celery_app: Celery = create_celery_app()
    # Event Bus application
    application: Application = create_application(
        celery_app=celery_app, active_request=active_request
    )
