from pydantic import BaseModel, ConfigDict
from typing import List, Union
from enum import Enum, IntEnum
from datetime import datetime


class NotifyType(IntEnum):
    ALARM = 1
    DOCUMENT = 2
    PERMISSION = 3


class NotifyTypeMapper(str, Enum):
    ALARM = "alarm"
    DOCUMENT = "document"
    PERMISSION = "permission"


class PermissionMessage(BaseModel):
    type: NotifyType = NotifyType.PERMISSION
    message: str = "你的權限已被更新，請重新登入以獲取最新權限。"


class DonwloadMessage(BaseModel):
    type: NotifyType = NotifyType.DOCUMENT
    access_token: str
    success: bool
    filename: str | None = None
    message: str | None = None


class AlarmMessage(BaseModel):
    type: NotifyType = NotifyType.ALARM
    id: int
    # severe_degree: alarm_schema.SevereDegree
    event_msg: str
    time_to_interval: Union[datetime, str]
    plant_id: int
    plant_name: str
    confirmed: Union[datetime, None]

    model_config = ConfigDict(
        json_encoders={
            datetime: lambda value: value.strftime("%Y-%m-%d %H:%M:%S") if value else None
        }
    )


class Notification(BaseModel):
    accounts: List[str]
    message: AlarmMessage
