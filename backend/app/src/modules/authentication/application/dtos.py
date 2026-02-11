from dataclasses import dataclass
from datetime import datetime

from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class LoginOutput:
    id: GenericUUID
    account: str
    name: str
    token_type: str = "bearer"
    access_token: str
    first_login: bool
    verified_at: datetime | None


@dataclass(kw_only=True)
class PermissionDto:
    operation_en_name: str
    operation_zh_name: str
    module_item_en_name: str
    module_item_zh_name: str
    module_en_name: str
    module_zh_name: str


@dataclass(kw_only=True)
class CurrentUserDto:
    id: GenericUUID
    account: str
    name: str
    is_verified: bool
    is_root: bool
