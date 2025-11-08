from ipaddress import IPv4Address

from sqlalchemy import select

from src.modules.identity.infrastructure.models import User as UserModel
from src.modules.shared.domain.value_objects import TwoFactorAuthSecret
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.database import SoftDeleteMixin
from src.seedwork.infrastructure.repositories import SqlAlchemyGenericRepository

from ....domain.entities import User as UserEntity
from ....domain.repositories import UserRepository
from ....domain.value_objects import UserProfile


class SqlAlchemyUserRepository(UserRepository, SqlAlchemyGenericRepository[UserEntity, UserModel]):
    orm_model = UserModel

    async def get_by_account(self, account: str, skip_filter: bool = False) -> UserEntity | None:
        stmt = (
            select(UserModel)
            .where(UserModel.account == account)
            .execution_options(skip_filter=skip_filter and issubclass(UserModel, SoftDeleteMixin))
        )
        instance = self._session.scalar(stmt)
        return await self._get_entity(instance) if instance else None

    async def _entity_to_model(self, entity: UserEntity) -> UserModel:
        return UserModel(
            **entity.to_dict(exclude={"profile", "permissions", "two_factor"}),
            ip=str(entity.profile.ip) if entity.profile.ip else None,
            name=entity.profile.name,
            email=entity.profile.email,
            two_factor=entity.two_factor.secret,
        )

    async def _model_to_entity(self, model: UserModel) -> UserEntity:
        return UserEntity(
            id=GenericUUID(model.id.hex),
            account=model.account,
            profile=UserProfile(
                name=model.name,
                email=model.email,
                ip=IPv4Address(model.ip) if model.ip else None,
            ),
            password=model.password,
            two_factor=TwoFactorAuthSecret(secret=model.two_factor),
            verified_at=model.verified_at,
            permissions=[
                permission_link.name
                for role in model.active_roles
                for permission_link in role.permission_links
            ],
        )
