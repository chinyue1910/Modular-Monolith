from typing import overload, override

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.sql import Select

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Gateway as GatewayEntity
from ....domain.repositories import GatewayRepository
from ...models import Gateway as GatewayModel
from ...models import Plant as PlantModel
from ...models import SensorTag as SensorTagModel


class SqlAlchemyGatewayRepository(
    GatewayRepository, SqlAlchemyGenericRepository[GatewayEntity, GatewayModel]
):
    orm_model: type[GatewayModel] = GatewayModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[GatewayModel]]:
        return select(GatewayModel).options(
            selectinload(GatewayModel.sensor_tags).load_only(SensorTagModel.id),
        )

    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: None = None, size: None = None
    ) -> list[GatewayEntity]: ...

    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[GatewayEntity]]: ...

    @override
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[GatewayEntity] | tuple[int, list[GatewayEntity]]:
        stmt = self._default_stmt.where(GatewayModel.plant_id == plant_id)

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

    @override
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[GatewayEntity] | tuple[int, list[GatewayEntity]]:
        stmt = (
            self._default_stmt.join(GatewayModel.plant)
            .join(PlantModel.roles)
            .where(
                RoleModel.users.any(UserModel.id == user_id),
                RoleModel.active.is_(True),
            )
        )

        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def get_by_client_id(self, client_id: str) -> GatewayEntity | None:
        stmt = self._default_stmt.where(GatewayModel.client_id == client_id)
        instance = self._session.scalar(stmt)

        return await self._get_entity(instance) if instance else None

    @override
    async def _entity_to_model(self, entity: GatewayEntity) -> GatewayModel:
        stmt = select(SensorTagModel).where(SensorTagModel.id.in_(entity.sensor_tag_ids))
        sensor_tags = self._session.scalars(stmt).all()

        if (instance := self._session.get(GatewayModel, entity.id)) is None:
            instance = GatewayModel(
                id=entity.id,
                name=entity.name,
                vendor=entity.vendor,
                description=entity.description,
                client_id=entity.client_id,
                connection_status_updated_at=entity.connection_status_updated_at,
                plant_id=entity.plant_id,
                sensor_tags=sensor_tags,
            )
        else:
            instance.name = entity.name
            instance.vendor = entity.vendor
            instance.description = entity.description
            instance.client_id = entity.client_id
            instance.connection_status_updated_at = entity.connection_status_updated_at
            instance.plant_id = entity.plant_id
            instance.sensor_tags.clear()
            instance.sensor_tags.extend(sensor_tags)

        return instance

    @override
    async def _model_to_entity(self, model: GatewayModel) -> GatewayEntity:
        return GatewayEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            vendor=model.vendor,
            description=model.description,
            client_id=model.client_id,
            connection_status_updated_at=model.connection_status_updated_at,
            plant_id=GenericUUID(model.plant_id.hex),
            sensor_tag_ids=[GenericUUID(sensor_tag.id.hex) for sensor_tag in model.sensor_tags],
            timestamp=TimestampMetaData(created_at=model.created_at, updated_at=model.updated_at),
        )
