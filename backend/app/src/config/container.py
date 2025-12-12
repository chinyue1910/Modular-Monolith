from src.api.infrastructure import (
    AnnotationProvider,
    DependencyProvider,
    create_application,
    Application,
)


class Container:
    # modules annotation provider
    annotation_provider: AnnotationProvider = AnnotationProvider()
    # instance of DependencyProvider
    dependency_provider: DependencyProvider = DependencyProvider()
    # Event Bus application
    application: Application = create_application(annotation_provider, dependency_provider)

    def clear_dependencies(self):
        self.dependency_provider.clear_dependencies()
