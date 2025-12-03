from src.api.infrastructure import AnnotationProvider, DependencyProvider, create_application


class Container:
    # modules annotation provider
    annotation_provider = AnnotationProvider()
    # instance of DependencyProvider
    dependency_provider = DependencyProvider()
    # Event Bus application
    application = create_application(annotation_provider, dependency_provider)

    def clear_dependencies(self):
        self.dependency_provider.clear_dependencies()
