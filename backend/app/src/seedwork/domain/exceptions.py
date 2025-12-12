from typing import TypeVar, override

from .entities import Entity as DomainEntity
from .repositories import GenericRepository
from .rules import BusinessRule

TEntity = TypeVar("TEntity", bound=DomainEntity)


class DomainException(Exception):
    detail: str
    status_code: int

    def __init__(self, detail: str, status_code: int = 400):
        super().__init__()
        self.detail = detail
        self.status_code = status_code


class BusinessRuleValidationException(DomainException):
    rule: BusinessRule
    detail: str
    status_code: int

    def __init__(self, rule: BusinessRule):
        super().__init__(self.detail, self.status_code)
        self.rule = rule
        self.detail = f"Business rule violated: {str(rule)}"
        self.status_code = 400

    @override
    def __str__(self):
        return str(self.rule)


class EntityNotFoundException(DomainException):
    detail: str
    status_code: int

    def __init__(self, repository: GenericRepository[TEntity], **kwargs: object):
        super().__init__(self.detail, self.status_code)
        self.detail = f"Entity {kwargs} not found in {repository.__class__.__name__}"
        self.status_code = 404


class SoftDeleteException(DomainException):
    detail: str
    status_code: int

    def __init__(self, repository: GenericRepository[TEntity], **kwargs: object):
        super().__init__(self.detail, self.status_code)
        self.detail = f"The entity's ORM model does not support soft delete in {repository.__class__.__name__}"
        self.status_code = 400
