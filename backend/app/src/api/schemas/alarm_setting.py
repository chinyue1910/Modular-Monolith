from typing import Literal

from pydantic import BaseModel, Field

from src.seedwork.domain.value_objects import GenericUUID
from src.modules.alarm.domain.value_objects import ConditionStrategy, EvaluationType


class SensorTagInfo(BaseModel):
    id: GenericUUID = Field(..., description="點位 ID")
    name: str | None = Field(None, description="點位名稱")
    data_type: str | None = Field(None, description="點位資料類型")
    topic: str = Field(..., description="點位主題")


class AlertRuleInfo(BaseModel):
    id: GenericUUID = Field(..., description="告警規則 ID")
    name: str = Field(..., description="告警規則名稱")
    alert_severity: str = Field(..., description="告警嚴重性")
    code: str = Field(..., description="告警代碼")
    description: str = Field(..., description="告警描述")
    active: bool = Field(..., description="是否啟用")


class AlertRuleFormula(BaseModel):
    sensor_tag_id: GenericUUID
    evaluation_type: EvaluationType
    operator: Literal["gt", "ge", "eq", "le", "lt"]
    value: float
    percentage: float = 0
    offset: int | None = None


class AlertRuleResponse(AlertRuleInfo):
    message: str = Field(..., description="告警訊息")
    auto_create_work_order: bool = Field(..., description="是否自動建立工單")
    condition_strategy: ConditionStrategy = Field(..., description="觸發條件策略")
    required_consecutive_occurrences: int = Field(..., description="觸發條件次數")
    delay_between_notifications: int = Field(..., description="觸發間隔")
    formulas: list[AlertRuleFormula] = Field(..., description="條件公式")


class DeviceTypeMetadata(BaseModel):
    en_name: str = Field(..., description="Device 類型英文名稱")
    zh_name: str = Field(..., description="Device 類型中文名稱")


class CreateAlertRule(BaseModel):
    name: str = Field(..., description="告警規則名稱")
    alert_severity: str = Field(..., description="告警嚴重性")
    code: str = Field(..., description="告警代碼")
    active: bool = Field(..., description="是否啟用")
    message: str = Field(..., description="告警訊息")
    auto_create_work_order: bool = Field(..., description="是否自動建立工單")
    condition_strategy: ConditionStrategy = Field(..., description="觸發條件策略")
    required_consecutive_occurrences: int = Field(..., description="觸發條件次數")
    delay_between_notifications: int = Field(..., description="觸發間隔")
    formulas: list[AlertRuleFormula] = Field(..., description="條件公式")


class UpdateAlertRule(BaseModel):
    name: str = Field(..., description="告警規則名稱")
    alert_severity: str = Field(..., description="告警嚴重性")
    code: str = Field(..., description="告警代碼")
    active: bool = Field(..., description="是否啟用")
    message: str = Field(..., description="告警訊息")
    auto_create_work_order: bool = Field(..., description="是否自動建立工單")
    condition_strategy: ConditionStrategy = Field(..., description="觸發條件策略")
    required_consecutive_occurrences: int = Field(..., description="觸發條件次數")
    delay_between_notifications: int = Field(..., description="觸發間隔")
    formulas: list[AlertRuleFormula] = Field(..., description="條件公式")


class UpdatePlantNotification(BaseModel):
    email_notify: bool = Field(..., description="email 通知")
    line_notify: bool = Field(..., description="line 通知")


class PlantNotificationResponse(UpdatePlantNotification):
    id: GenericUUID = Field(..., description="案場 ID")
