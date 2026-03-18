from enum import StrEnum


class DocumentStatus(StrEnum):
    pending = "pending"
    processing = "processing"
    success = "success"
    failed = "failed"
