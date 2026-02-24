from datetime import date, datetime, time
from typing import Any, cast, get_origin, get_args
from uuid import UUID
from types import UnionType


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

    if isinstance(value, dict):
        return {k: serialize_value(v) for k, v in cast(dict[str, Any], value).items()}

    return value


def deserialize_value(value: Any, target_type: Any) -> Any:
    from .value_objects import GenericUUID, ValueObject

    if value is None:
        return None

    if get_origin(target_type) is UnionType:
        real_type = next((a for a in get_args(target_type) if a is not type(None)), None)
        return deserialize_value(value, real_type)

    if get_origin(target_type) is list and isinstance(value, list):
        args = get_args(target_type)
        item_type = args[0] if args else Any
        return [deserialize_value(item, item_type) for item in cast(list[Any], value)]

    if get_origin(target_type) is dict and isinstance(value, dict):
        args = get_args(target_type)
        item_type = args[1] if args else Any
        return {k: deserialize_value(v, item_type) for k, v in cast(dict[str, Any], value).items()}

    if target_type is GenericUUID:
        return GenericUUID(str(value))

    if target_type is datetime:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")

    if target_type is date:
        return datetime.strptime(value, "%Y-%m-%d").date()

    if target_type is time:
        return datetime.strptime(value, "%H:%M:%S").time()

    if target_type is ValueObject:
        return ValueObject.deserialize(target_type, value)

    return value
