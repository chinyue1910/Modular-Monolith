from typing import override

from sqlalchemy import and_, select
from sqlalchemy.orm import selectinload
from sqlalchemy.sql import Select

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.iot_infra.infrastructure.models import Node as NodeModel
from src.modules.iot_infra.infrastructure.models import Plant as PlantModel
from src.seedwork.domain.exceptions import EntityNotFoundException
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Depository as DepositoryEntity
from ....domain.entities import Plant as PlantEntity
from ....domain.repositories import PlantRepository


class SqlAlchemyPlantRepository(
    PlantRepository, SqlAlchemyGenericRepository[PlantEntity, PlantModel]
):
    orm_model: type[PlantModel] = PlantModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[PlantModel]]:
        return select(PlantModel).options(
            selectinload(PlantModel.nodes).load_only(NodeModel.id, NodeModel.name)
        )

    @override
    async def get_by_depository_id(self, depository_id: GenericUUID) -> PlantEntity | None:
        stmt = self._default_stmt.where(PlantModel.nodes.any(NodeModel.id == depository_id))
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    @override
    async def get_by_user_id(self, user_id: GenericUUID) -> list[PlantEntity]:
        stmt = self._default_stmt.where(
            PlantModel.roles.any(
                and_(RoleModel.users.any(UserModel.id == user_id), RoleModel.active.is_(True))
            )
        )
        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def _entity_to_model(self, entity: PlantEntity) -> PlantModel:
        if (instance := self._session.get(PlantModel, entity.id)) is None:
            raise EntityNotFoundException(self.__class__.__name__, entity_id=entity.id)
        return instance

    @override
    async def _model_to_entity(self, model: PlantModel) -> PlantEntity:
        return PlantEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            depositories=[
                DepositoryEntity(id=GenericUUID(node.id.hex), name=node.name)
                for node in model.nodes
            ],
        )
