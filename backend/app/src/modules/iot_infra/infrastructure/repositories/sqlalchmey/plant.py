from dataclasses import asdict
from typing import overload

from sqlalchemy import and_, select

from src.modules.authentication.infrastructure.models import Role as RoleModel
from src.modules.authentication.infrastructure.models import User as UserModel
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.database import SoftDeleteMixin
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Plant as PlantEntity
from ....domain.entities import Role as RoleEntity
from ....domain.entities import Tag as TagEntity
from ....domain.repositories import PlantRepository
from ....domain.value_objects import Address, Geolocation
from ....infrastructure.models import (
    Gateway as GatewayModel,
)
from ....infrastructure.models import (
    Node as NodeModel,
)
from ....infrastructure.models import (
    Plant as PlantModel,
)


class SqlAlchemyPlantRepository(
    PlantRepository, SqlAlchemyGenericRepository[PlantEntity, PlantModel]
):
    orm_model = PlantModel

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
        user_id: GenericUUID,
        page: None = None,
        size: None = None,
        skip_filter: bool = False,
    ) -> list[PlantEntity]:
        raise NotImplementedError()

    @overload
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        page: int = 1,
        size: int = 10,
        skip_filter: bool = False,
    ) -> tuple[int, list[PlantEntity]]:
        raise NotImplementedError()

    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        page: int | None = None,
        size: int | None = None,
        skip_filter: bool = False,
    ) -> list[PlantEntity] | tuple[int, list[PlantEntity]]:
        stmt = (
            select(PlantModel)
            .where(
                PlantModel.roles.any(
                    and_(RoleModel.users.any(UserModel.id == user_id), RoleModel.active.is_(True))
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
        stmt = select(NodeModel).where(NodeModel.id.in_(entity.node_ids))
        nodes = self._session.scalars(stmt).all()
        stmt = select(RoleModel).where(RoleModel.id.in_([role.id.hex for role in entity.roles]))
        roles = self._session.scalars(stmt).all()
        stmt = select(GatewayModel).where(GatewayModel.id.in_(entity.gateway_ids))
        gateways = self._session.scalars(stmt).all()
        return PlantModel(
            **asdict(entity),
            country=entity.address.country,
            state=entity.address.state,
            city=entity.address.city,
            address=entity.address.address,
            longitude=entity.location.longitude,
            latitude=entity.location.latitude,
            roles=roles,
            nodes=nodes,
            gateways=gateways,
        )

    async def __model_to_entity(self, model: PlantModel) -> PlantEntity:
        return PlantEntity(
            id=GenericUUID(model.id.hex),
            plant_uid=model.plant_uid,
            tenant_id=GenericUUID(model.tenant_id.hex),
            name=model.name,
            address=Address(
                country=model.country, state=model.state, city=model.city, address=model.address
            ),
            location=Geolocation(longitude=model.longitude, latitude=model.latitude),
            created_at=model.created_at,
            created_by_id=GenericUUID(model.created_by_id.hex) if model.created_by_id else None,
            roles=[
                RoleEntity(
                    id=GenericUUID(role.id.hex),
                    module_item_permission_names=[
                        permission.name for permission in role.permission_links
                    ],
                )
                for role in model.roles
            ],
            node_ids=[GenericUUID(node.id.hex) for node in model.nodes],
            gateway_ids=[GenericUUID(gateway.id.hex) for gateway in model.gateways],
            tag_ids=[GenericUUID(tag.id.hex) for tag in model.tags],
            remark=model.remark,
        )
