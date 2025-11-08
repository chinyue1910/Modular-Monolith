from pydantic import BaseModel, Field

from src.seedwork.domain.value_objects import GenericUUID


class TagInfo(BaseModel):
    id: GenericUUID = Field(..., description="點位 ID")
    name: str | None = Field(None, description="點位名稱")
    topic: str = Field(..., description="點位主題")


class NodeInfo(BaseModel):
    id: GenericUUID = Field(..., description="群組 ID")
    name: str = Field(..., description="群組名稱")
    plant_id: GenericUUID = Field(..., description="案場 ID")
    plant_name: str = Field(..., description="案場名稱")
    creator: str | None = Field(None, description="建立者")
    remark: str | None = Field(None, description="備註")


class NodeResponse(NodeInfo):
    tags: list["TagInfo"] = Field(..., description="標籤列表")
    nodes: list["NodeInfo"] = Field(..., description="節點列表")


class CreateNode(BaseModel):
    name: str = Field(..., description="群組名稱")
    remark: str | None = Field(None, description="備註")
    tag_ids: list[GenericUUID] = Field(..., description="標籤 ID 列表")
    node_ids: list[GenericUUID] = Field(..., description="節點 ID 列表")


class UpdateNode(CreateNode): ...
