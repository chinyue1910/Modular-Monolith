from dataclasses import dataclass, field
from datetime import datetime

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from .device import Device


@dataclass(kw_only=True)
class InstantCache(AggregateRoot):
    recurrence_at: datetime = field(metadata={"description": "原始排程時間"})
    device: Device = field(metadata={"description": "相關設備"})
    dispatched_at: datetime = field(metadata={"description": "派工時間"})
    info: str = field(metadata={"description": "派工說明"})
    remark: str | None = field(metadata={"description": "備註"})
    maintenance_rule_id: GenericUUID = field(metadata={"description": "維護規則 ID"})
    created_by_id: GenericUUID | None = field(default=None, metadata={"description": "建立者 ID"})
    timestamp: TimestampMetaData = field(
        default_factory=TimestampMetaData, metadata={"description": "時間戳記"}
    )
    reminder_version: int = field(default=0, metadata={"description": "提醒版本"})
    is_deleted: bool = field(default=False, metadata={"description": "是否已刪除"})

    @staticmethod
    def create(
        recurrence_at: datetime,
        device_id: GenericUUID,
        dispatched_at: datetime,
        info: str,
        maintenance_rule_id: GenericUUID,
        remark: str | None = None,
    ) -> "InstantCache":
        instant_cache = InstantCache(
            recurrence_at=recurrence_at,
            device=Device(id=device_id),
            dispatched_at=dispatched_at,
            info=info,
            maintenance_rule_id=maintenance_rule_id,
            remark=remark,
            reminder_version=1,
        )
        return instant_cache

    def update(
        self, device_id: GenericUUID, dispatched_at: datetime, info: str, remark: str | None = None
    ) -> None:
        self.device = Device(id=device_id)
        self.dispatched_at = dispatched_at
        self.info = info
        self.remark = remark
        self.timestamp = TimestampMetaData(
            created_at=self.timestamp.created_at, updated_at=datetime.now()
        )
        self.reminder_version += 1
