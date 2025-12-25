class ApplicationException(Exception):
    detail: str
    status_code: int

    def __init__(self, detail: str, status_code: int = 400):
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


class AuthenticationException(ApplicationException):
    def __init__(self, detail: str = "權限不足", status_code: int = 401):
        super().__init__(detail, status_code)


class NotFoundException(ApplicationException):
    def __init__(self, detail: str = "資源不存在", status_code: int = 404):
        super().__init__(detail, status_code)
