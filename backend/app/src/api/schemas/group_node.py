from pydantic import BaseModel, Field

from src.seedwork.domain.value_objects import GenericUUID


class DeviceInfo(BaseModel):
    id: GenericUUID = Field(..., description="設備 ID")
    name: str = Field(..., description="設備名稱")


class NodeInfo(BaseModel):
    id: GenericUUID = Field(..., description="群組 ID")
    name: str = Field(..., description="群組名稱")
    plant_id: GenericUUID = Field(..., description="案場 ID")
    plant_name: str = Field(..., description="案場名稱")
    creator: str | None = Field(None, description="建立者")


class NodeResponse(NodeInfo):
    nodes: list["NodeInfo"] = Field(..., description="節點列表")
    devices: list[DeviceInfo] = Field(..., description="設備 ID 列表")


class CreateNode(BaseModel):
    name: str = Field(..., description="群組名稱")
    node_ids: list[GenericUUID] = Field(..., description="節點 ID 列表")
    device_ids: list[GenericUUID] = Field(..., description="設備 ID 列表")


class UpdateNode(CreateNode): ...
