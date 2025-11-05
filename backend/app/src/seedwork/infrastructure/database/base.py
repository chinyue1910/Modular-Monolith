from sqlalchemy.orm import DeclarativeBase, declared_attr
from typing import Any, Tuple, Union

BASE_TABLE_KWARGS: dict[str, Any] = {"extend_existing": True}


class Base(DeclarativeBase):
    __local_table_args__: Tuple[Union[Any, dict[str, Any]], ...] = ()

    @declared_attr.directive
    def __table_args__(cls):
        local_args = getattr(cls, "__local_table_args__", ())
        base_kwargs = BASE_TABLE_KWARGS.copy()

        if local_args and isinstance(local_args[-1], dict):
            local_args, local_kwargs = local_args[:-1], local_args[-1].copy()
        else:
            local_kwargs = {}

        # 合併 dict
        merged_kwargs = {**base_kwargs, **local_kwargs}
        return (*local_args, merged_kwargs)


class TestBase(DeclarativeBase):
    __local_table_args__: Tuple[Union[Any, dict[str, Any]], ...] = ()

    @declared_attr.directive
    def __table_args__(cls):
        local_args = getattr(cls, "__local_table_args__", ())
        base_kwargs = BASE_TABLE_KWARGS.copy()

        if local_args and isinstance(local_args[-1], dict):
            local_args, local_kwargs = local_args[:-1], local_args[-1].copy()
        else:
            local_kwargs = {}

        # 合併 dict
        merged_kwargs = {**base_kwargs, **local_kwargs}
        return (*local_args, merged_kwargs)
