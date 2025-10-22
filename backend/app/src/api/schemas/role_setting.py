from pydantic import BaseModel

from src.seedwork.domain.value_objects import GenericUUID

from .authentication import PermissionModuleItem
from .system_setting import PlantInfo
from .scada_setting import ScadaInfo


class RoleInfo(BaseModel):
    id: GenericUUID
    name: str
    active: bool
    creator: str | None = None


class RoleResponse(RoleInfo):
    permissions: list[PermissionModuleItem]
    plants: list[PlantInfo]
    scadas: list[ScadaInfo]


class CreateRole(BaseModel):
    name: str
    active: bool = True
    permissions: list[str] = []
    plant_ids: list[GenericUUID] = []
    scada_ids: list[GenericUUID] = []


class UpdateRole(CreateRole):
    pass
