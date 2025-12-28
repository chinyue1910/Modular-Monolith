from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from src.modules.authentication.application import authentication_module
from src.seedwork.infrastructure.database import get_session

from ..application.assemblers import PermissionAssembler
from ..application.providers import TokenProvider
from ..domain.repositories import UserRepository
from .providers import JwtTokenProvider
from .repositories import SqlAlchemyUserRepository


@authentication_module.injectable(PermissionAssembler)
async def get_permission_assembler() -> PermissionAssembler:
    return PermissionAssembler()


@authentication_module.injectable(TokenProvider)
async def get_token_provider() -> JwtTokenProvider:
    return JwtTokenProvider()


@authentication_module.injectable(UserRepository)
async def get_user_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyUserRepository:
    return SqlAlchemyUserRepository(session)
