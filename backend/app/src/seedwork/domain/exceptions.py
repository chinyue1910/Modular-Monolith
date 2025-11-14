class DomainException(Exception):
    def __init__(self, detail: str, status_code: int = 400):
        self.detail = detail
        self.status_code = status_code


class BusinessRuleValidationException(DomainException):
    def __init__(self, rule):
        self.rule = rule
        self.detail = f"Business rule violated: {str(rule)}"
        self.status_code = 400

    def __str__(self):
        return str(self.rule)


class EntityNotFoundException(Exception):
    def __init__(self, repository, **kwargs):
        self.detail = f"Entity {kwargs} not found in {repository.__class__.__name__}"
        self.status_code = 404


class SoftDeleteException(Exception):
    def __init__(self, repository, **kwargs):
        self.message = f"The entity's ORM model does not support soft delete in {repository.__class__.__name__}"
        self.status_code = 400
