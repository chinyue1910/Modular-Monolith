from dataclasses import asdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.modules.iot_infra.infrastructure.models import Plant as PlantModel
from src.modules.shared.domain.registries import DocumentRegistry
from src.modules.shared.domain.value_objects import PermissionName, UserId
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import Plant as PlantEntity
from ....domain.entities import Role as RoleEntity
from ....domain.entities import Scada as ScadaEntity
from ....domain.repositories import RoleRepository
from ...models import Role as RoleModel
from ...models import RoleDocument as RoleDocumentModel
from ...models import RolePermission as RolePermissionModel
from ...models import RoleScada as RoleScadaModel
from ...models import User as UserModel


class SqlAlchemyRoleRepository(RoleRepository, SqlAlchemyGenericRepository[RoleModel]):
    def __init__(self, session: Session):
        super().__init__(session, RoleModel)

    async def get_by_creator_id(
        self, entity_id: UserId, page: int | None = None, size: int | None = None
    ) -> list[RoleEntity] | tuple[int, list[RoleEntity]]:
        stmt = select(RoleModel).where(RoleModel.created_by_id == entity_id)

        if page is None and size is None:
            instances = self._session.scalars(stmt).unique().all()
            return [await self._get_entity(instance) for instance in instances]

        total, roles = await self._paginate(stmt, page, size)
        return total, [await self._get_entity(role) for role in roles]

    async def get_by_user_id(self, entity_id: UserId) -> list[RoleEntity]:
        stmt = select(RoleModel).where(
            RoleModel.users.any(UserModel.id == entity_id), RoleModel.active.is_(True)
        )
        instances = self._session.scalars(stmt).unique().all()
        return [await self.__model_to_entity(instance) for instance in instances]

    async def __entity_to_model(self, entity: RoleEntity) -> RoleModel:
        stmt = select(PlantModel).where(PlantModel.id.in_([plant.id for plant in entity.plants]))
        plants = self._session.scalars(stmt).unique().all()
        return RoleModel(
            **asdict(entity),
            permission_links=[
                RolePermissionModel(name=permission_name)
                for permission_name in entity.module_item_permission_names
            ],
            plants=plants,
            document_links=[
                RoleDocumentModel(documet_type=document.type) for document in entity.documents
            ],
            scada_links=[
                RoleScadaModel(scada_id=scada.id, local=scada.local, remote=scada.remote)
                for scada in entity.scadas
            ],
        )

    async def __model_to_entity(self, model: RoleModel) -> RoleEntity:
        return RoleEntity(
            **asdict(model),
            module_item_permission_names=[
                PermissionName(permission_link.name) for permission_link in model.permission_links
            ],
            plants=[PlantEntity(**asdict(plant)) for plant in model.plants],
            documents=[
                DocumentRegistry.get_by_type(document_link.documet_type)
                for document_link in model.document_links
            ],
            scadas=[
                ScadaEntity(
                    id=scada_link.scada_id,
                    name=scada_link.scada.name,
                    local=scada_link.local,
                    remote=scada_link.remote,
                )
                for scada_link in model.scada_links
            ],
        )
