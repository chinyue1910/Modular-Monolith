from dataclasses import dataclass, field, replace
from datetime import datetime, date
from typing import cast, final, override

from src.modules.shared.domain.value_objects import Money
from src.seedwork.domain.entities import EventSourced
from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.value_objects import GenericUUID

from ..events import (
    AssetTransferAcceptedEvent,
    AssetTransferRejectedEvent,
    AssetCreatedEvent,
    AssetDeletedEvent,
    AssetSoldEvent,
    AssetScrappedEvent,
    AssetTransferredEvent,
    AssetUpdatedEvent,
)
from ..rules import (
    AssetCannotBeTransferredToItselfRule,
    OnlyGeneralAssetCanBeTransferredRule,
    ScrappedOrSoldAssetCannotBeSoldRule,
    ScrappedOrSoldAssetCannotBeScrappedRule,
    OnlyTransferringAssetCanBeAcceptedRule,
    OnlyTransferringAssetCanBeRejectedRule,
    OnlyTransferringAssetCanBeAcceptedByCustodianRule,
    OnlyTransferringAssetCanBeRejectedByCustodianRule,
)
from ..value_objects import AssetStatus, FinancialInfo, Geolocation, Specification
from .depository import Depository
from .inventory_record import InventoryRecord


@final
@dataclass(kw_only=True)
class Asset(EventSourced):
    _active_transfer_id: GenericUUID | None = field(default=None, init=False)

    code: str = field(metadata={"description": "資產編號"})
    asset_type_id: GenericUUID = field(metadata={"description": "資產類別"})
    status: AssetStatus = field(default=AssetStatus.general, metadata={"description": "狀態"})
    name: str = field(metadata={"description": "名稱"})
    specification: Specification = field(metadata={"description": "規格"})
    financial_info: FinancialInfo = field(metadata={"description": "財務資訊"})
    geolocation: Geolocation = field(metadata={"description": "地理位置"})
    custodian_id: GenericUUID = field(metadata={"description": "保管人"})
    depository: Depository = field(metadata={"description": "存放位置"})
    remark: str | None = field(default=None, metadata={"description": "備註"})
    picture_ids: list[GenericUUID] | None = field(default=None, metadata={"description": "照片"})
    inventory_records: list[InventoryRecord] = field(
        default_factory=list, metadata={"description": "盤點紀錄"}
    )
    is_deleted: bool = field(default=False, metadata={"description": "是否已刪除"})
    audit_logs: list[DomainEvent] = field(
        default_factory=list, metadata={"description": "異動紀錄"}
    )

    @property
    def transferring_event(self) -> AssetTransferredEvent | None:
        if self._active_transfer_id is None:
            return None

        return next(
            (
                event
                for event in self.audit_logs
                if isinstance(event, AssetTransferredEvent)
                and event.transaction_id == self._active_transfer_id
            ),
            None,
        )

    @property
    def transferred_events(self) -> list[AssetTransferredEvent]:
        return [event for event in self.audit_logs if isinstance(event, AssetTransferredEvent)]

    @property
    def accepted_events(self) -> list[AssetTransferAcceptedEvent]:
        return [event for event in self.audit_logs if isinstance(event, AssetTransferAcceptedEvent)]

    @property
    def sold_event(self) -> AssetSoldEvent | None:
        return next(
            (event for event in self.audit_logs if isinstance(event, AssetSoldEvent)),
            None,
        )

    @property
    def scrapped_event(self) -> AssetScrappedEvent | None:
        return next(
            (event for event in self.audit_logs if isinstance(event, AssetScrappedEvent)),
            None,
        )

    @staticmethod
    def create(
        code: str,
        asset_type_id: GenericUUID,
        name: str,
        custodian_id: GenericUUID,
        depository_id: GenericUUID,
        useful_life: int,
        vendor: str | None = None,
        model: str | None = None,
        serial_number: str | None = None,
        manufactured_date: datetime | None = None,
        purchase_date: datetime | None = None,
        purchase_price: float | None = None,
        longitude: float | None = None,
        latitude: float | None = None,
        remark: str | None = None,
        picture_ids: list[GenericUUID] | None = None,
    ) -> "Asset":
        asset = Asset(
            code=code,
            asset_type_id=asset_type_id,
            name=name,
            specification=Specification(
                vendor=vendor,
                model=model,
                serial_number=serial_number,
            ),
            financial_info=FinancialInfo(
                manufactured_date=manufactured_date,
                purchase_date=purchase_date,
                purchase_price=purchase_price,
                useful_life=useful_life,
            ),
            geolocation=Geolocation(longitude=longitude, latitude=latitude),
            custodian_id=custodian_id,
            depository=Depository(id=depository_id),
            remark=remark,
            picture_ids=picture_ids,
        )
        event = AssetCreatedEvent(
            aggregate_id=asset.id,
            aggregate_type=Asset.__name__,
            event_type=AssetCreatedEvent.__name__,
            version=asset._version + 1,
            code=code,
            asset_type_id=asset_type_id,
            name=name,
            custodian_id=custodian_id,
            depository_id=depository_id,
            useful_life=useful_life,
            vendor=vendor,
            model=model,
            serial_number=serial_number,
            manufactured_date=manufactured_date,
            purchase_date=purchase_date,
            purchase_price=purchase_price,
            longitude=longitude,
            latitude=latitude,
            remark=remark,
            picture_ids=picture_ids,
        )
        asset.register_event(event)
        asset.apply(event)

        return asset

    def update(
        self,
        code: str,
        asset_type_id: GenericUUID,
        name: str,
        depository_id: GenericUUID,
        useful_life: int,
        vendor: str | None = None,
        model: str | None = None,
        serial_number: str | None = None,
        manufactured_date: datetime | None = None,
        purchase_date: datetime | None = None,
        purchase_price: float | None = None,
        longitude: float | None = None,
        latitude: float | None = None,
        remark: str | None = None,
        picture_ids: list[GenericUUID] | None = None,
    ) -> None:
        event = AssetUpdatedEvent(
            aggregate_id=self.id,
            aggregate_type=Asset.__name__,
            event_type=AssetUpdatedEvent.__name__,
            version=self._version + 1,
            code=code,
            asset_type_id=asset_type_id,
            name=name,
            depository_id=depository_id,
            useful_life=useful_life,
            vendor=vendor,
            model=model,
            serial_number=serial_number,
            manufactured_date=manufactured_date,
            purchase_date=purchase_date,
            purchase_price=purchase_price,
            longitude=longitude,
            latitude=latitude,
            remark=remark,
            picture_ids=picture_ids,
        )
        self.register_event(event)
        self.apply(event)

    def transfer(self, custodian_id: GenericUUID) -> None:
        self.check_rule(OnlyGeneralAssetCanBeTransferredRule(asset=self))
        self.check_rule(AssetCannotBeTransferredToItselfRule(asset=self, custodian_id=custodian_id))
        event = AssetTransferredEvent(
            aggregate_id=self.id,
            aggregate_type=Asset.__name__,
            event_type=AssetTransferredEvent.__name__,
            version=self._version + 1,
            original_custodian_id=self.custodian_id,
            new_custodian_id=custodian_id,
        )
        self.register_event(event)
        self.apply(event)

    def accept(self, current_user_id: GenericUUID) -> None:
        self.check_rule(OnlyTransferringAssetCanBeAcceptedRule(asset=self))
        assert self.transferring_event is not None
        self.check_rule(
            OnlyTransferringAssetCanBeAcceptedByCustodianRule(
                custodian_id=self.transferring_event.new_custodian_id,
                current_user_id=current_user_id,
            )
        )
        event = AssetTransferAcceptedEvent(
            aggregate_id=self.id,
            aggregate_type=Asset.__name__,
            event_type=AssetTransferAcceptedEvent.__name__,
            version=self._version + 1,
            transaction_id=self.transferring_event.transaction_id,
            created_by_id=current_user_id,
        )
        self.register_event(event)
        self.apply(event)

    def reject(self, current_user_id: GenericUUID) -> None:
        self.check_rule(OnlyTransferringAssetCanBeRejectedRule(asset=self))
        assert self.transferring_event is not None
        self.check_rule(
            OnlyTransferringAssetCanBeRejectedByCustodianRule(
                custodian_id=self.transferring_event.new_custodian_id,
                current_user_id=current_user_id,
            )
        )
        event = AssetTransferRejectedEvent(
            aggregate_id=self.id,
            aggregate_type=Asset.__name__,
            event_type=AssetTransferRejectedEvent.__name__,
            version=self._version + 1,
            transaction_id=self.transferring_event.transaction_id,
        )
        self.register_event(event)
        self.apply(event)

    def sell(self, reason: str, price: float, sale_date: date, buyer: str) -> None:
        self.check_rule(ScrappedOrSoldAssetCannotBeSoldRule(asset=self))
        event = AssetSoldEvent(
            aggregate_id=self.id,
            aggregate_type=Asset.__name__,
            event_type=AssetSoldEvent.__name__,
            version=self._version + 1,
            reason=reason,
            price=Money(price),
            sale_date=sale_date,
            buyer=buyer,
        )
        self.register_event(event)
        self.apply(event)

    def scrap(self, reason: str, scrap_date: date) -> None:
        self.check_rule(ScrappedOrSoldAssetCannotBeScrappedRule(asset=self))
        event = AssetScrappedEvent(
            aggregate_id=self.id,
            aggregate_type=Asset.__name__,
            event_type=AssetScrappedEvent.__name__,
            version=self._version + 1,
            reason=reason,
            scrap_date=scrap_date,
        )
        self.register_event(event)
        self.apply(event)

    def delete(self) -> None:
        event = AssetDeletedEvent(
            aggregate_id=self.id,
            aggregate_type=Asset.__name__,
            event_type=AssetDeletedEvent.__name__,
            version=self._version + 1,
        )
        self.register_event(event)
        self.apply(event)

    @override
    def apply(self, event: DomainEvent) -> None:
        match event.event_type:
            case AssetCreatedEvent.__name__:
                self._when_asset_created(cast(AssetCreatedEvent, event))
            case AssetUpdatedEvent.__name__:
                self._when_asset_updated(cast(AssetUpdatedEvent, event))
            case AssetTransferredEvent.__name__:
                self._when_asset_transferred(cast(AssetTransferredEvent, event))
            case AssetTransferAcceptedEvent.__name__:
                self._when_asset_transfer_accepted(cast(AssetTransferAcceptedEvent, event))
            case AssetTransferRejectedEvent.__name__:
                self._when_asset_transfer_rejected()
            case AssetSoldEvent.__name__:
                self._when_asset_sold()
            case AssetScrappedEvent.__name__:
                self._when_asset_scrapped()
            case AssetDeletedEvent.__name__:
                self._when_asset_deleted()
            case _:
                pass

        self._version = event.version

    def _when_asset_created(self, event: AssetCreatedEvent) -> None:
        self.code = event.code
        self.asset_type_id = event.asset_type_id
        self.name = event.name
        self.specification = replace(
            self.specification,
            vendor=event.vendor,
            model=event.model,
            serial_number=event.serial_number,
        )
        self.financial_info = replace(
            self.financial_info,
            manufactured_date=event.manufactured_date,
            purchase_date=event.purchase_date,
            purchase_price=event.purchase_price,
            useful_life=event.useful_life,
        )
        self.geolocation = replace(
            self.geolocation, longitude=event.longitude, latitude=event.latitude
        )
        self.custodian_id = event.custodian_id
        self.depository = Depository(id=event.depository_id)
        self.remark = event.remark
        self.picture_ids = event.picture_ids

    def _when_asset_updated(self, event: AssetUpdatedEvent) -> None:
        self.code = event.code
        self.asset_type_id = event.asset_type_id
        self.name = event.name
        self.specification = replace(
            self.specification,
            vendor=event.vendor,
            model=event.model,
            serial_number=event.serial_number,
        )
        self.financial_info = replace(
            self.financial_info,
            manufactured_date=event.manufactured_date,
            purchase_date=event.purchase_date,
            purchase_price=event.purchase_price,
            useful_life=event.useful_life,
        )
        self.geolocation = replace(
            self.geolocation,
            longitude=event.longitude,
            latitude=event.latitude,
        )
        self.depository = Depository(id=event.depository_id)
        self.remark = event.remark
        self.picture_ids = event.picture_ids

    def _when_asset_transferred(self, event: AssetTransferredEvent) -> None:
        self.status = AssetStatus.transferring
        self._active_transfer_id = event.transaction_id

    def _when_asset_transfer_accepted(self, event: AssetTransferAcceptedEvent) -> None:
        self.status = AssetStatus.general
        self._active_transfer_id = None
        if event.created_by_id is not None:
            self.custodian_id = event.created_by_id

    def _when_asset_transfer_rejected(self) -> None:
        self.status = AssetStatus.general
        self._active_transfer_id = None

    def _when_asset_sold(self) -> None:
        self.status = AssetStatus.sold

    def _when_asset_scrapped(self) -> None:
        self.status = AssetStatus.scrapped

    def _when_asset_deleted(self) -> None:
        self.is_deleted = True
