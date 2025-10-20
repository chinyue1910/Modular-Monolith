from pydantic import BaseModel, ConfigDict
from datetime import datetime

from src.seedwork.domain.value_objects import DocumentType, DocumentTypeMapper


class DocumentInfo(BaseModel):
    type: DocumentType
    title: DocumentTypeMapper


class PlantInterval(BaseModel):
    min: datetime
    max: datetime

    model_config = ConfigDict(
        json_encoders={
            datetime: lambda v: v.strftime("%Y-%m-%d %H:%M:%S"),
        }
    )
