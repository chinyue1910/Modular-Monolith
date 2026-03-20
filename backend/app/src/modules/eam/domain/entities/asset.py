from dataclasses import dataclass, field
from typing import final, override

from src.seedwork.domain.entities import EventSourced
from src.seedwork.domain.events import DomainEvent

from ..value_objects import AssetStatus, FinancialInfo, Geolocation, Specification
from .asset_type import AssetType
from .custodian import Custodian


@final
@dataclass(kw_only=True)
class Asset(EventSourced):
    asset_uid: str = field(metadata={"description": "資產編號"})
    asset_type: AssetType = field(metadata={"description": "資產類別"})
    status: AssetStatus = field(default=AssetStatus.general, metadata={"description": "狀態"})
    name: str = field(metadata={"description": "名稱"})
    specification: Specification = field(metadata={"description": "規格"})
    financial_info: FinancialInfo = field(metadata={"description": "財務資訊"})
    geolocation: Geolocation | None = field(default=None, metadata={"description": "地理位置"})
    custodian: Custodian | None = field(default=None, metadata={"description": "保管人"})
    remark: str | None = field(default=None, metadata={"description": "備註"})

    @override
    def apply(self, event: DomainEvent) -> None:
        pass
