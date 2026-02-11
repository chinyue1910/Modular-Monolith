from dataclasses import dataclass, field
from datetime import datetime

from src.seedwork.domain.entities import Entity
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class LineAccount(Entity):
    line_id: str = field(metadata={"description": "The Line ID of the account"})
    name: str = field(metadata={"description": "The name of the Line account"})
    active: bool = field(default=True, metadata={"description": "Whether the account is active"})
    remark: str | None = field(
        default=None, metadata={"description": "The remark for the Line account"}
    )
    user_id: GenericUUID = field(metadata={"description": "The ID of the associated user"})
    created_at: datetime | None = field(
        default=None, metadata={"description": "The creation timestamp"}
    )
