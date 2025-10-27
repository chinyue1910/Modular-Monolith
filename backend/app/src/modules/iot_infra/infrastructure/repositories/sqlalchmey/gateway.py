from dataclasses import asdict
from typing import overload

from ipaddress import IPv4Address
from sqlalchemy import select

from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Gateway as GatewayEntity
from ....domain.repositories import GatewayRepository
from ...models import Gateway as GatewayModel


class SqlAlchemyGatewayRepository(
    GatewayRepository, SqlAlchemyGenericRepository[GatewayEntity, GatewayModel]
):
    orm_model = GatewayModel

    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: None = None, size: None = None
    ) -> list[GatewayEntity]: ...

    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[GatewayEntity]]: ...

    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[GatewayEntity] | tuple[int, list[GatewayEntity]]:
        stmt = select(GatewayModel).where(GatewayModel.plant_id == plant_id)

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    async def __entity_to_model(self, entity: GatewayEntity) -> GatewayModel:
        return GatewayModel(**asdict(entity))

    async def __model_to_entity(self, model: GatewayModel) -> GatewayEntity:
        return GatewayEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            vendor=model.vendor,
            description=model.description,
            client_id=model.client_id,
            ip=IPv4Address(model.ip),
            plant_id=GenericUUID(model.plant_id.hex),
            created_at=model.created_at,
            tag_ids=[GenericUUID(tag.id.hex) for tag in model.tags],
        )
