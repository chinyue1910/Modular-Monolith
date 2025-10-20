from dataclasses import asdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.seedwork.infrastructure.database import SoftDeleteMixin
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository
from src.modules.authentication.infrastructure.models import Role as RoleModel
from src.modules.authentication.infrastructure.models import User as UserModel

from ....domain.entities import Plant as PlantEntity
from ....domain.repositories import PlantRepository
from ....domain.value_objects import Address, Geolocation, UserId
from ....infrastructure.models import Plant as PlantModel


class SqlAlchemyPlantRepository(PlantRepository, SqlAlchemyGenericRepository[PlantModel]):
    def __init__(self, session: Session):
        super().__init__(session, PlantModel)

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

    async def get_by_user_id(
        self,
        entity_id: UserId,
        page: int | None = None,
        size: int | None = None,
        skip_filter: bool = False,
    ) -> list[PlantEntity] | tuple[int, list[PlantEntity]]:
        stmt = (
            select(PlantModel)
            .where(
                PlantModel.roles.any(
                    RoleModel.users.any(UserModel.id == entity_id), RoleModel.active.is_(True)
                )
            )
            .execution_options(skip_filter=skip_filter and issubclass(PlantModel, SoftDeleteMixin))
        )
        if page is None and size is None:
            instances = self._session.scalars(stmt).all()
            return [await self._get_entity(instance) for instance in instances]

        total, items = await self._paginate(stmt, page, size)
        return total, [await self._get_entity(item) for item in items]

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
            **asdict(model),
            node_ids=[node.id for node in model.nodes],
            role_ids=[role.id for role in model.roles],
            address=Address(
                country=model.country, state=model.state, city=model.city, address=model.address
            ),
            location=Geolocation(longitude=model.longitude, latitude=model.latitude),
        )
