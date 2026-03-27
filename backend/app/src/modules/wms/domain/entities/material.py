from dataclasses import dataclass, field
from decimal import Decimal

from src.seedwork.domain.entities import AggregateRoot
from src.seedwork.domain.value_objects import GenericUUID

from ..value_objects import InventoryLevel
from .depository import Depository


@dataclass(kw_only=True)
class Material(AggregateRoot):
    code: str = field(metadata={"description": "料號"})
    name: str = field(metadata={"description": "名稱"})
    specification: str | None = field(default=None, metadata={"description": "規格"})
    material_type_id: GenericUUID = field(metadata={"description": "類別"})
    inventory_level: InventoryLevel = field(
        default_factory=InventoryLevel, metadata={"description": "庫存"}
    )
    depository: Depository = field(metadata={"description": "倉庫"})
    remark: str | None = field(default=None, metadata={"description": "備註"})

    @staticmethod
    def create(
        code: str,
        name: str,
        specification: str | None,
        material_type_id: GenericUUID,
        quantity: Decimal,
        safety_stock: Decimal,
        depository_id: GenericUUID,
        remark: str | None,
    ) -> "Material":
        return Material(
            code=code,
            name=name,
            specification=specification,
            material_type_id=material_type_id,
            inventory_level=InventoryLevel(quantity=quantity, safety_stock=safety_stock),
            depository=Depository(id=depository_id),
            remark=remark,
        )
