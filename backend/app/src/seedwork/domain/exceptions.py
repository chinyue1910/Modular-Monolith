from typing import override

from .rules import BusinessRule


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
        self.rule = rule
        self.detail = f"Business rule violated: {str(rule)}"
        self.status_code = 400
        super().__init__(self.detail, self.status_code)

    @override
    def __str__(self):
        return str(self.rule)


class EntityNotFoundException(DomainException):
    detail: str
    status_code: int

    def __init__(self, repository_name: str, **kwargs: object):
        self.detail = f"Entity {kwargs} not found in {repository_name}"
        self.status_code = 404
        super().__init__(self.detail, self.status_code)


class SoftDeleteException(DomainException):
    detail: str
    status_code: int

    def __init__(self, repository_name: str, **kwargs: object):
        self.detail = f"The entity's ORM model does not support soft delete in {repository_name}"
        self.status_code = 400
        super().__init__(self.detail, self.status_code)
