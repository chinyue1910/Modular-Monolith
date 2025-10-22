from typing import Annotated

from fastapi import Depends

from ...domain.repositories import UserRepository
from ...domain.services import UserRoleAssignmentService
from ..repositories import SqlAlchemyUserRepository


class UserRoleAssignment(UserRoleAssignmentService):
    def __init__(
        self, user_repository: Annotated[UserRepository, Depends(SqlAlchemyUserRepository)]
    ):
        super().__init__(user_repository)
