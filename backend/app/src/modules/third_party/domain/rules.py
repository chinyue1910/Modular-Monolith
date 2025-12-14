from dataclasses import dataclass, field
from typing import override

from src.seedwork.domain.rules import BusinessRule
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class LineBotMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該 Line Bot"

    line_bot_id: GenericUUID = field(metadata={"description": "The ID of the Line Bot to check"})
    line_bot_ids: list[GenericUUID] = field(
        metadata={"description": "The list of Line Bot IDs accessible by the current user"}
    )

    @override
    def is_broken(self) -> bool:
        return self.line_bot_id not in self.line_bot_ids
