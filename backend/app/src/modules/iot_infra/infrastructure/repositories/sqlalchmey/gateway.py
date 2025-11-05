from dataclasses import asdict
from ipaddress import IPv4Address
from typing import overload

from sqlalchemy import select

from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Gateway as GatewayEntity
from ....domain.repositories import GatewayRepository
from ...models import (
    IotInfraGateway as GatewayModel,
)
from ...models import (
    IotInfraPlant as PlantModel,
)
from ...models import (
    IotInfraRole as RoleModel,
)
from ...models import (
    IotInfraTag as TagModel,
)
from ...models import (
    IotInfraUser as UserModel,
)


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

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[GatewayEntity]: ...

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[GatewayEntity]]: ...

    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[GatewayEntity] | tuple[int, list[GatewayEntity]]:
        stmt = (
            select(GatewayModel)
            .join(GatewayModel.plant)
            .join(PlantModel.roles)
            .where(
                RoleModel.users.any(UserModel.id == user_id.hex),
                RoleModel.active.is_(True),
            )
        )

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    async def get_by_client_id(self, client_id: str) -> GatewayEntity | None:
        stmt = select(GatewayModel).where(GatewayModel.client_id == client_id)
        instance = self._session.scalar(stmt)

        return await self._get_entity(instance) if instance else None

    async def _entity_to_model(self, entity: GatewayEntity) -> GatewayModel:
        stmt = select(TagModel).where(TagModel.id.in_(entity.tag_ids))
        tags = self._session.scalars(stmt).all()

        return GatewayModel(**asdict(entity), tags=tags)

    async def _model_to_entity(self, model: GatewayModel) -> GatewayEntity:
        return GatewayEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            vendor=model.vendor,
            description=model.description,
            client_id=model.client_id,
            ip=IPv4Address(model.ip),
            plant_id=GenericUUID(model.plant_id.hex),
            tag_ids=[GenericUUID(tag.id.hex) for tag in model.tags],
            timestamp=TimestampMetaData(created_at=model.created_at, updated_at=model.updated_at),
        )
