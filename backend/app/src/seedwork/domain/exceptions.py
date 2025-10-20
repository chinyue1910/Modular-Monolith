class DomainException(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code


class BusinessRuleValidationException(DomainException):
    def __init__(self, rule):
        self.rule = rule

    def __str__(self):
        return str(self.rule)


class EntityNotFoundException(Exception):
    def __init__(self, repository, **kwargs):
        self.message = f"Entity {kwargs} not found in {repository.__class__.__name__}"
        self.status_code = 404


class SoftDeleteException(Exception):
    def __init__(self, repository, **kwargs):
        self.message = f"The entity's ORM model does not support soft delete in {repository.__class__.__name__}"
        self.status_code = 400
