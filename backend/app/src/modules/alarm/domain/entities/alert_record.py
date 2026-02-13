from dataclasses import dataclass, field
from datetime import datetime

from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from ..value_objects import Acknowledgment, AlertSeverity
from .device import Device
from .work_order import WorkOrder
from ..events import IncidentWorkOrderRequestedEvent


@dataclass(kw_only=True)
class AlertRecord(AggregateRoot):
    plant_id: GenericUUID = field(metadata={"description": "廠區"})
    device: Device = field(metadata={"description": "設備"})
    timestamp: datetime = field(metadata={"description": "觸發時間"})
    code: str = field(metadata={"description": "告警代號"})
    message: str = field(metadata={"description": "告警訊息"})
    alert_severity: AlertSeverity = field(metadata={"description": "警報等級"})
    value: float = field(metadata={"description": "數值"})
    ack: Acknowledgment | None = field(default=None, metadata={"description": "確認資訊"})
    work_order: WorkOrder | None = field(default=None, metadata={"description": "事故工單"})

    @classmethod
    def create(
        cls,
        plant_id: GenericUUID,
        device_id: GenericUUID,
        timestamp: datetime,
        code: str,
        message: str,
        alert_severity: AlertSeverity,
        value: float,
    ) -> "AlertRecord":
        return AlertRecord(
            plant_id=plant_id,
            device=Device(id=device_id),
            timestamp=timestamp,
            code=code,
            message=message,
            alert_severity=alert_severity,
            value=value,
        )

    def acknowledge(self, ack_by_id: GenericUUID) -> None:
        self.ack = Acknowledgment(timestamp=datetime.now(), ack_by_id=ack_by_id)

    def create_work_order(self) -> None:
        self.register_event(
            IncidentWorkOrderRequestedEvent(
                aggregate_id=self.id,
                aggregate_type=AlertRecord.__name__,
                event_type=IncidentWorkOrderRequestedEvent.__name__,
                device_id=self.device.id,
                code=self.code,
                message=self.message,
            )
        )
