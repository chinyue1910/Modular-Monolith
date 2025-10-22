from typing import Annotated, Type, TypeVar

from fastapi import Depends

from src.modules.authentication.dependencies import AuthenticationModuleDep
from src.modules.shared.dependencies import SharedModuleDep

TResult = TypeVar("TResult")
TDependency = TypeVar("TDependency")


class DependencyProvider:
    def __init__(
        self,
        authentication_module_dep: AuthenticationModuleDep,
        shared_module_dep: SharedModuleDep,
    ):
        self._dependencies = {
            **authentication_module_dep.dependencies,
            **shared_module_dep.dependencies,
        }

    def get_dependency(self, annotation: Type[TDependency]) -> TDependency:
        if annotation in self._dependencies:
            return self._dependencies[annotation]
            

        raise Exception(f"Cannot resolve dependency: {annotation}")

    def add_dependency(self, annotation: Type[TDependency], dependency: TDependency):
        self._dependencies[annotation] = dependency


DependencyProviderDep = Annotated[DependencyProvider, Depends(DependencyProvider)]
