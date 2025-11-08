from pydantic import BaseModel, Field

from src.seedwork.domain.value_objects import GenericUUID

from .authentication import PermissionModuleItem


class ScadaInfo(BaseModel):
    id: GenericUUID = Field(..., description="SCADA ID")
    name: str = Field(..., description="SCADA 名稱")


class PlantInfo(BaseModel):
    id: GenericUUID = Field(..., description="案場 ID")
    name: str = Field(..., description="案場名稱")


class RoleInfo(BaseModel):
    id: GenericUUID = Field(..., description="角色 ID")
    name: str = Field(..., description="角色名稱")
    active: bool = Field(..., description="是否啟用")
    creator: str | None = Field(None, description="建立者")


class RoleResponse(RoleInfo):
    permissions: list[PermissionModuleItem] = Field(..., description="權限列表")
    plants: list[PlantInfo] = Field(..., description="關聯案場列表")
    scadas: list[ScadaInfo] = Field(..., description="關聯 SCADA 列表")


class CreateRole(BaseModel):
    name: str = Field(..., description="角色名稱")
    active: bool = Field(True, description="是否啟用")
    permissions: list[str] = Field([], description="權限代碼列表")
    plant_ids: list[GenericUUID] = Field([], description="關聯案場 ID 列表")
    scada_ids: list[GenericUUID] = Field([], description="關聯 SCADA ID 列表")


class UpdateRole(CreateRole):
    pass
