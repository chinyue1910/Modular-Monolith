from pydantic import BaseModel, field_validator

from src.modules.scada.domain.value_objects import ScadaPermission
from src.seedwork.domain.value_objects import GenericUUID

from .authentication import PermissionModuleItem
from .system_setting import PlantInfo


class RoleInfo(BaseModel):
    id: GenericUUID
    name: str
    active: bool
    creator: str | None = None


class CreateRoleScadaPermission(BaseModel):
    id: GenericUUID
    local: ScadaPermission
    remote: ScadaPermission

    @field_validator("remote")
    def check_remote_permission(cls, value):
        if value == ScadaPermission.READWRITE:
            raise ValueError("remote permission can not be control")
        return value


class RoleScadaPermissionInfo(CreateRoleScadaPermission):
    name: str


class RoleResponse(RoleInfo):
    permissions: list[PermissionModuleItem]
    plants: list[PlantInfo]
    scadas: list[RoleScadaPermissionInfo]


class CreateRole(BaseModel):
    name: str
    active: bool = True
    permissions: list[str] = []
    plants: list[GenericUUID] = []
    scadas: list[CreateRoleScadaPermission] = []


class UpdateRole(CreateRole):
    pass
