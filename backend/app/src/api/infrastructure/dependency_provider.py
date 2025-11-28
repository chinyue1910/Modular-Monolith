from typing import Type, TypeVar

from src.modules.authentication.dependencies import AuthenticationModuleDep
from src.modules.identity.dependencies import IdentityModuleDep
from src.modules.iot_infra.dependencies import IotInfraModuleDep
from src.modules.third_party.dependencies import ThirdPartyModuleDep
from src.modules.time_of_use.dependencies import TimeOfUseModuleDep
from src.modules.shared.dependencies import SharedModuleDep

TDependency = TypeVar("TDependency")


class DependencyProvider:
    def __init__(
        self,
        authentication_module_dep: AuthenticationModuleDep,
        identity_module_dep: IdentityModuleDep,
        iot_infra_module_dep: IotInfraModuleDep,
        third_party_module_dep: ThirdPartyModuleDep,
        time_of_use_module_dep: TimeOfUseModuleDep,
        shared_module_dep: SharedModuleDep,
    ):
        self._dependencies = {
            **authentication_module_dep.dependencies,
            **identity_module_dep.dependencies,
            **iot_infra_module_dep.dependencies,
            **third_party_module_dep.dependencies,
            **time_of_use_module_dep.dependencies,
            **shared_module_dep.dependencies,
        }

    def get_dependency(self, annotation: Type[TDependency]) -> TDependency:
        if annotation in self._dependencies:
            return self._dependencies[annotation]

        raise Exception(f"Cannot resolve dependency: {annotation}")

    def add_dependency(self, annotation: Type[TDependency], dependency: TDependency):
        self._dependencies[annotation] = dependency
