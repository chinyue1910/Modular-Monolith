from dataclasses import dataclass

from src.seedwork.domain.rules import BusinessRule
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class LineBotMustBeAccessibleByCurrentUserRule(BusinessRule):
    _message: str = "無權限查看該 Line Bot"

    line_bot_id: GenericUUID
    line_bot_ids: list[GenericUUID]

    def is_broken(self) -> bool:
        return self.line_bot_id not in self.line_bot_ids
