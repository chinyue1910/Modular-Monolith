from pydantic import BaseModel, Field
from src.seedwork.domain.value_objects import GenericUUID


class NodeInfo(BaseModel):
    id: GenericUUID = Field(..., description="群組 ID")
    name: str = Field(..., description="群組名稱")
