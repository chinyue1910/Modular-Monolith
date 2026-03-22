from dataclasses import dataclass, field
from typing import TYPE_CHECKING, override

from src.seedwork.domain.rules import BusinessRule
from src.seedwork.domain.value_objects import GenericUUID

from .value_objects import AssetStatus

if TYPE_CHECKING:
    from .entities import Asset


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
