from typing import Type, TypeVar

TDependency = TypeVar("TDependency")


class DependencyProvider:
    def __init__(self):
        self._dependencies = {}

    @property
    def dependencies(self):
        return self._dependencies

    def get_dependency(self, annotation: Type[TDependency]) -> TDependency:
        if annotation in self._dependencies:
            return self._dependencies[annotation]

        raise Exception(f"Cannot resolve dependency: {annotation}")

    def add_dependency(self, annotation: Type[TDependency], dependency: TDependency):
        self._dependencies[annotation] = dependency

    def clear_dependencies(self):
        self._dependencies = {}
