from dataclasses import dataclass, field
from datetime import datetime

from src.seedwork.domain.entities import Entity

from ..value_objects import WorkOrderInfo
from .device import Device
from src.seedwork.domain.value_objects import GenericUUID


@dataclass(kw_only=True)
class MaintainRuleException(Entity):
    recurrence_at: datetime = field(metadata={"description": "預計派工時間"})
    info: WorkOrderInfo = field(metadata={"description": "工單內容"})
    device: Device = field(metadata={"description": "相關設備"})
    dispatch_at: datetime = field(metadata={"description": "實際派工時間"})
    is_cancelled: bool = field(default=False, metadata={"description": "是否取消該次任務"})

    @staticmethod
    def create(
        recurrence_at: datetime,
        info: str,
        device_id: GenericUUID,
        dispatch_at: datetime,
        is_cancelled: bool,
        remark: str | None = None,
    ) -> "MaintainRuleException":
        return MaintainRuleException(
            recurrence_at=recurrence_at,
            info=WorkOrderInfo(info=info, remark=remark),
            device=Device(id=device_id),
            dispatch_at=dispatch_at,
            is_cancelled=is_cancelled,
        )

    def update(
        self,
        info: str,
        device_id: GenericUUID,
        dispatch_at: datetime,
        is_cancelled: bool,
        remark: str | None = None,
    ) -> None:
        self.info = WorkOrderInfo(info=info, remark=remark)
        self.device = Device(id=device_id)
        self.dispatch_at = dispatch_at
        self.is_cancelled = is_cancelled
