from typing import overload, override

from sqlalchemy import select
from sqlalchemy.orm import joinedload
from sqlalchemy.sql import Select

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Creator as CreatorEntity
from ....domain.entities import Scada as ScadaEntity
from ....domain.repositories import ScadaRepository
from ....domain.value_objects import UiRoute
from ...models import Plant as PlantModel
from ...models import Scada as ScadaModel


class SqlAlchemyScadaRepository(
    ScadaRepository, SqlAlchemyGenericRepository[ScadaEntity, ScadaModel]
):
    orm_model: type[ScadaModel] = ScadaModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[ScadaModel]]:
        return select(ScadaModel).options(
            joinedload(ScadaModel.created_by).load_only(UserModel.id, UserModel.name),
        )

    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: None = None, size: None = None
    ) -> list[ScadaEntity]: ...

    @overload
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[ScadaEntity]]: ...

    @override
    async def get_by_plant_id(
        self, plant_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[ScadaEntity] | tuple[int, list[ScadaEntity]]:
        stmt = self._default_stmt.where(ScadaModel.plant_id == plant_id)

        if page is not None and size is not None:
            total, scadas = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(scada) for scada in scadas]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: None = None, size: None = None
    ) -> list[ScadaEntity]: ...

    @overload
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int = 1, size: int = 10
    ) -> tuple[int, list[ScadaEntity]]: ...

    @override
    async def get_by_user_id(
        self, user_id: GenericUUID, page: int | None = None, size: int | None = None
    ) -> list[ScadaEntity] | tuple[int, list[ScadaEntity]]:
        stmt = (
            self._default_stmt.join(ScadaModel.plant)
            .join(PlantModel.roles)
            .where(
                RoleModel.users.any(UserModel.id == user_id),
                RoleModel.active.is_(True),
            )
        )

        if page is not None and size is not None:
            total, scadas = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(scada) for scada in scadas]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def _entity_to_model(self, entity: ScadaEntity) -> ScadaModel:
        if (instance := self._session.get(ScadaModel, entity.id)) is None:
            instance = ScadaModel(
                id=entity.id,
                name=entity.name,
                active=entity.active,
                json_setting=entity.json_setting,
                page=entity.route.page,
                path=entity.route.path,
                plant_id=entity.plant_id,
            )
        else:
            instance.name = entity.name
            instance.active = entity.active
            instance.json_setting = entity.json_setting
            instance.page = entity.route.page
            instance.path = entity.route.path
            instance.plant_id = entity.plant_id
        return instance

    @override
    async def _model_to_entity(self, model: ScadaModel) -> ScadaEntity:
        return ScadaEntity(
            id=GenericUUID(model.id.hex),
            name=model.name,
            active=model.active,
            json_setting=model.json_setting,
            route=UiRoute(page=model.page, path=model.path),
            plant_id=GenericUUID(model.plant_id.hex),
            creator=(
                CreatorEntity(id=GenericUUID(model.created_by_id.hex), name=model.creator)
                if model.created_by and model.created_by_id
                else None
            ),
            timestamp=TimestampMetaData(created_at=model.created_at, updated_at=model.updated_at),
        )
