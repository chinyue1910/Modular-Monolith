from dataclasses import asdict
from typing import overload

from sqlalchemy import select, and_

from src.modules.authentication.infrastructure.models import Role as RoleModel
from src.modules.authentication.infrastructure.models import User as UserModel
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.database import SoftDeleteMixin
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Plant as PlantEntity
from ....domain.repositories import PlantRepository
from ....domain.value_objects import Address, Geolocation
from ....infrastructure.models import Plant as PlantModel


class SqlAlchemyPlantRepository(
    PlantRepository, SqlAlchemyGenericRepository[PlantEntity, PlantModel]
):
    async def get_by_plant_uid(
        self, plant_uid: str, skip_filter: bool = False
    ) -> PlantEntity | None:
        stmt = (
            select(PlantModel)
            .where(PlantModel.plant_uid == plant_uid)
            .execution_options(skip_filter=skip_filter and issubclass(PlantModel, SoftDeleteMixin))
        )
        instance = self._session.scalar(stmt)
        if instance is None:
            return None
        return await self._get_entity(instance)

    @overload
    async def get_by_user_id(
        self,
        entity_id: GenericUUID,
        page: None = None,
        size: None = None,
        skip_filter: bool = False,
    ) -> list[PlantEntity]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        entity_id: GenericUUID,
        page: int = 1,
        size: int = 10,
        skip_filter: bool = False,
    ) -> tuple[int, list[PlantEntity]]:
        raise NotImplementedError()

    async def get_by_user_id(
        self,
        entity_id: GenericUUID,
        page: int | None = None,
        size: int | None = None,
        skip_filter: bool = False,
    ) -> list[PlantEntity] | tuple[int, list[PlantEntity]]:
        stmt = (
            select(PlantModel)
            .where(
                PlantModel.roles.any(
                    and_(RoleModel.users.any(UserModel.id == entity_id), RoleModel.active.is_(True))
                )
            )
            .execution_options(skip_filter=skip_filter and issubclass(PlantModel, SoftDeleteMixin))
        )
        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    async def __entity_to_model(self, entity: PlantEntity) -> PlantModel:
        stmt = select(RoleModel).where(RoleModel.id.in_(entity.role_ids))
        roles = self._session.scalars(stmt).all()
        return PlantModel(
            **asdict(entity),
            country=entity.address.country,
            state=entity.address.state,
            city=entity.address.city,
            address=entity.address.address,
            longitude=entity.location.longitude,
            latitude=entity.location.latitude,
            roles=roles,
        )

    async def __model_to_entity(self, model: PlantModel) -> PlantEntity:
        return PlantEntity(
            **model.__dict__,
            node_ids=[GenericUUID(node.id.hex) for node in model.nodes],
            role_ids=[GenericUUID(role.id.hex) for role in model.roles],
            address=Address(
                country=model.country, state=model.state, city=model.city, address=model.address
            ),
            location=Geolocation(longitude=model.longitude, latitude=model.latitude),
        )
