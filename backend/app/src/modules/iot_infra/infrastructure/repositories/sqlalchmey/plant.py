from typing import overload, override

from sqlalchemy import and_, select
from sqlalchemy.orm import joinedload, selectinload
from sqlalchemy.sql import Select

from src.modules.identity.infrastructure.models import Role as RoleModel
from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.shared.domain.value_objects import TimestampMetaData
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Creator as CreatorEntity
from ....domain.entities import Plant as PlantEntity
from ....domain.repositories import PlantRepository
from ....domain.value_objects import Address, Geolocation
from ....infrastructure.models import Device as DeviceModel
from ....infrastructure.models import Gateway as GatewayModel
from ....infrastructure.models import Node as NodeModel
from ....infrastructure.models import Plant as PlantModel
from ....infrastructure.models import SensorTag as SensorTagModel


class SqlAlchemyPlantRepository(
    PlantRepository, SqlAlchemyGenericRepository[PlantEntity, PlantModel]
):
    orm_model: type[PlantModel] = PlantModel

    @property
    @override
    def _default_stmt(self) -> Select[tuple[PlantModel]]:
        return select(PlantModel).options(
            selectinload(PlantModel.nodes).load_only(NodeModel.id),
            selectinload(PlantModel.devices).load_only(DeviceModel.id),
            selectinload(PlantModel.gateways).load_only(GatewayModel.id),
            selectinload(PlantModel.sensor_tags).load_only(SensorTagModel.id),
            joinedload(PlantModel.created_by).load_only(UserModel.id, UserModel.name),
        )

    @override
    async def get_by_plant_uid(
        self, plant_uid: str, skip_filter: bool = False
    ) -> PlantEntity | None:
        stmt = self._default_stmt.where(PlantModel.plant_uid == plant_uid).execution_options(
            skip_filter=skip_filter
        )
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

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

    @override
    async def get_by_user_id(
        self,
        user_id: GenericUUID,
        page: int | None = None,
        size: int | None = None,
        skip_filter: bool = False,
    ) -> list[PlantEntity] | tuple[int, list[PlantEntity]]:
        stmt = self._default_stmt.where(
            PlantModel.roles.any(
                and_(RoleModel.users.any(UserModel.id == user_id), RoleModel.active.is_(True))
            )
        ).execution_options(skip_filter=skip_filter)
        if page is not None and size is not None:
            total, items = await self._paginate(stmt, page, size)
            return total, [await self._get_entity(item) for item in items]

        instances = self._session.scalars(stmt).all()
        return [await self._get_entity(instance) for instance in instances]

    @override
    async def _entity_to_model(self, entity: PlantEntity) -> PlantModel:
        stmt = select(NodeModel).where(NodeModel.id.in_(entity.node_ids))
        nodes = self._session.scalars(stmt).all()
        stmt = select(GatewayModel).where(GatewayModel.id.in_(entity.gateway_ids))
        gateways = self._session.scalars(stmt).all()
        stmt = select(DeviceModel).where(DeviceModel.id.in_(entity.device_ids))
        devices = self._session.scalars(stmt).all()

        if (instance := self._session.get(PlantModel, entity.id)) is None:
            instance = PlantModel(
                id=entity.id,
                plant_uid=entity.plant_uid,
                name=entity.name,
                country=entity.address.country,
                state=entity.address.state,
                city=entity.address.city,
                address=entity.address.address,
                longitude=entity.location.longitude,
                latitude=entity.location.latitude,
                nodes=nodes,
                gateways=gateways,
                devices=devices,
            )
        else:
            instance.name = entity.name
            instance.country = entity.address.country
            instance.state = entity.address.state
            instance.city = entity.address.city
            instance.address = entity.address.address
            instance.longitude = entity.location.longitude
            instance.latitude = entity.location.latitude
            instance.nodes.clear()
            instance.nodes.extend(nodes)
            instance.gateways.clear()
            instance.gateways.extend(gateways)
            instance.devices.clear()
            instance.devices.extend(devices)

        return instance

    @override
    async def _model_to_entity(self, model: PlantModel) -> PlantEntity:
        return PlantEntity(
            id=GenericUUID(model.id.hex),
            plant_uid=model.plant_uid,
            name=model.name,
            address=Address(
                country=model.country, state=model.state, city=model.city, address=model.address
            ),
            location=Geolocation(longitude=model.longitude, latitude=model.latitude),
            node_ids=[GenericUUID(node.id.hex) for node in model.nodes],
            device_ids=[GenericUUID(device.id.hex) for device in model.devices],
            gateway_ids=[GenericUUID(gateway.id.hex) for gateway in model.gateways],
            sensor_tag_ids=[GenericUUID(sensor_tag.id.hex) for sensor_tag in model.sensor_tags],
            creator=(
                CreatorEntity(id=GenericUUID(model.created_by_id.hex), name=model.creator)
                if model.created_by and model.created_by_id
                else None
            ),
            timestamp=TimestampMetaData(created_at=model.created_at, updated_at=model.updated_at),
        )
