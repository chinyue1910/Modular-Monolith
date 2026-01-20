from typing import Annotated

from fastapi import Depends

from src.modules.authentication.application import authentication_module
from src.seedwork.infrastructure.database import get_generic_session, DataBaseSession

from ..application.assemblers import PermissionAssembler
from ..application.providers import TokenProvider
from ..domain.repositories import UserRepository
from .providers import JwtTokenProvider
from .repositories import SqlAlchemyUserRepository


@authentication_module.register_dependency(PermissionAssembler)
async def get_permission_assembler() -> PermissionAssembler:
    return PermissionAssembler()


@authentication_module.register_dependency(TokenProvider)
async def get_token_provider() -> JwtTokenProvider:
    return JwtTokenProvider()


@authentication_module.register_dependency(UserRepository)
async def get_user_repository(
    session: Annotated[DataBaseSession, Depends(get_generic_session)],
) -> SqlAlchemyUserRepository:
    return SqlAlchemyUserRepository(session.connection)
