from enum import StrEnum


class InventoryItemStatus(StrEnum):
    general = "general"
    transferring = "transferring"
    scrapped = "scrapped"
    sold = "sold"


class InventoryRecordStatus(StrEnum):
    pending = "pending"
    missing = "missing"
    completed = "completed"


class InventoryType(StrEnum):
    routine = "routine"
    emergency = "emergency"
