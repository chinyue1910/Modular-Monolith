from datetime import date, datetime, time
from typing import Any, cast, get_origin, get_args
from uuid import UUID


def serialize_value(value: Any) -> Any:
    from .value_objects import GenericUUID, ValueObject

    if value is None:
        return None

    if isinstance(value, (GenericUUID, UUID)):
        return value.hex

    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")

    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")

    if isinstance(value, time):
        return value.strftime("%H:%M:%S")

    if isinstance(value, ValueObject):
        return value.serialize()

    if isinstance(value, list):
        return [serialize_value(item) for item in cast(list[Any], value)]

    return value


def deserialize_value(value: Any, target_type: Any) -> Any:
    from .value_objects import GenericUUID, ValueObject

    if value is None:
        return None

    if target_type is GenericUUID:
        return GenericUUID(str(value))

    if target_type is datetime:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")

    if target_type is date:
        return datetime.strptime(value, "%Y-%m-%d").date()

    if target_type is time:
        return datetime.strptime(value, "%H:%M:%S").time()

    if target_type is ValueObject:
        return target_type(**value)

    origin = get_origin(target_type)
    if origin is list or target_type is list:
        if not isinstance(value, list):
            return value

        args = get_args(target_type)
        item_type = args[0] if args else Any
        return [deserialize_value(item, item_type) for item in cast(list[Any], value)]

    return value
