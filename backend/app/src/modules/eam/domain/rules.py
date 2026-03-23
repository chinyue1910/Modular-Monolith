from dataclasses import dataclass, field
from typing import TYPE_CHECKING, override

from src.seedwork.domain.rules import BusinessRule
from src.seedwork.domain.value_objects import GenericUUID

from .value_objects import AssetStatus

if TYPE_CHECKING:
    from .entities import Asset, Inventory


@dataclass(kw_only=True)
class OnlyGeneralAssetCanBeTransferredRule(BusinessRule):
    _message: str = "僅有一般資產能被轉移"

    asset: "Asset" = field(metadata={"description": "The status of the asset to check"})

    @override
    def is_broken(self) -> bool:
        return self.asset.status != AssetStatus.general


@dataclass(kw_only=True)
class AssetCannotBeTransferredToItselfRule(BusinessRule):
    _message: str = "資產不能轉移給自己"

    asset: "Asset" = field(metadata={"description": "The status of the asset to check"})
    custodian_id: GenericUUID = field(
        metadata={"description": "The custodian of the asset to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.asset.custodian_id == self.custodian_id


@dataclass(kw_only=True)
class ScrappedOrSoldAssetCannotBeSoldRule(BusinessRule):
    _message: str = "報廢或售出資產不能被出售"

    asset: "Asset" = field(metadata={"description": "The status of the asset to check"})

    @override
    def is_broken(self) -> bool:
        return self.asset.status in (AssetStatus.scrapped, AssetStatus.sold)


@dataclass(kw_only=True)
class ScrappedOrSoldAssetCannotBeScrappedRule(ScrappedOrSoldAssetCannotBeSoldRule):
    _message: str = "報廢或售出資產不能被報廢"


@dataclass(kw_only=True)
class OnlyTransferringAssetCanBeAcceptedRule(BusinessRule):
    _message: str = "僅有轉移中的資產能被接受"

    asset: "Asset" = field(metadata={"description": "The status of the asset to check"})

    @override
    def is_broken(self) -> bool:
        return self.asset.status != AssetStatus.transferring


@dataclass(kw_only=True)
class OnlyTransferringAssetCanBeAcceptedByCustodianRule(BusinessRule):
    _message: str = "僅有指定的資產接收者能接受轉移"

    custodian_id: GenericUUID | None = field(
        metadata={"description": "The custodian of the asset to check"}
    )
    current_user_id: GenericUUID = field(
        metadata={"description": "The current user of the asset to check"}
    )

    @override
    def is_broken(self) -> bool:
        return self.custodian_id is None or self.custodian_id != self.current_user_id


@dataclass(kw_only=True)
class OnlyTransferringAssetCanBeRejectedRule(OnlyTransferringAssetCanBeAcceptedRule):
    _message: str = "僅有轉移中的資產能被拒絕"


@dataclass(kw_only=True)
class OnlyTransferringAssetCanBeRejectedByCustodianRule(
    OnlyTransferringAssetCanBeAcceptedByCustodianRule
):
    _message: str = "僅有指定的資產接收者能拒絕轉移"


@dataclass(kw_only=True)
class OnlyPendingInventoryCanBeUpdatedRule(BusinessRule):
    _message: str = "僅有未處理的盤點能被更新"

    inventory: "Inventory" = field(metadata={"description": "The inventory to check"})

    @override
    def is_broken(self) -> bool:
        return self.inventory.is_processing or self.inventory.is_completed
