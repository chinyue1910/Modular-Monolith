from src.api.infrastructure import AnnotationProvider, create_application, Application


class Container:
    # modules annotation provider
    annotation_provider: AnnotationProvider = AnnotationProvider()
    # Event Bus application
    application: Application = create_application(annotation_provider)
