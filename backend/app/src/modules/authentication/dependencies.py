from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from src.seedwork.dependencies import CoreContainer
from src.seedwork.infrastructure.database import get_session

from .application.assemblers import PermissionAssembler
from .application.providers import TokenProvider
from .domain.repositories import UserRepository
from .infrastructure.providers import (
    JwtTokenProvider,
)
from .infrastructure.repositories import SqlAlchemyUserRepository


async def get_permission_assembler() -> PermissionAssembler:
    return PermissionAssembler()


async def get_token_provider() -> JwtTokenProvider:
    return JwtTokenProvider()


async def get_user_repository(
    session: Annotated[Session, Depends(get_session)],
) -> SqlAlchemyUserRepository:
    return SqlAlchemyUserRepository(session)


class Container(CoreContainer):
    def __init__(self):
        super().__init__(
            {
                UserRepository: Annotated[UserRepository, Depends(get_user_repository)],
                PermissionAssembler: Annotated[
                    PermissionAssembler, Depends(get_permission_assembler)
                ],
                TokenProvider: Annotated[TokenProvider, Depends(get_token_provider)],
            }
        )
