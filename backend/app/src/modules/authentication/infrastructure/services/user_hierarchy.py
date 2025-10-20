from ..repositories import SqlAlchemyUserRepository
from ...domain.services import UserHierarchyService
from typing import Annotated
from fastapi import Depends
from ...domain.repositories import UserRepository


class UserHierarchyServiceImpl(UserHierarchyService):
    def __init__(
        self, user_repository: Annotated[UserRepository, Depends(SqlAlchemyUserRepository)]
    ):
        super().__init__(user_repository)

