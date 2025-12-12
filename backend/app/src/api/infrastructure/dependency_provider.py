class DependencyProvider:
    def __init__(self):
        self._dependencies: dict[type, object] = {}

    @property
    def dependencies(self):
        return self._dependencies

    def get_dependency(self, annotation: type) -> object:
        if annotation in self._dependencies:
            return self._dependencies[annotation]

        raise Exception(f"Cannot resolve dependency: {annotation}")

    def add_dependency(self, annotation: type, dependency: object):
        self._dependencies[annotation] = dependency

    def clear_dependencies(self):
        self._dependencies = {}
