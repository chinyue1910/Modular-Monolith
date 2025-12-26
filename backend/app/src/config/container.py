from src.api.infrastructure import (
    AnnotationProvider,
    create_application,
    Application,
    create_celery_app,
)
from celery import Celery


class Container:
    # modules annotation provider
    annotation_provider: AnnotationProvider = AnnotationProvider()
    # celery application
    celery_app: Celery = create_celery_app()
    # Event Bus application
    application: Application = create_application(annotation_provider, celery_app)
