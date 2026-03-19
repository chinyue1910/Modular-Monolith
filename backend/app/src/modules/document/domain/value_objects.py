from enum import StrEnum


class DocumentStatus(StrEnum):
    pending = "pending"
    success = "success"
    failed = "failed"
