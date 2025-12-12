from datetime import datetime
from typing import cast
from sqlalchemy import event, true
from sqlalchemy.orm import ORMExecuteState, with_loader_criteria, UOWTransaction, Session
from sqlalchemy.sql import ColumnElement

from .mixin import OperationMixin, SoftDeleteMixin


@event.listens_for(Session, "before_flush", propagate=True)
def before_flush(session: Session, flush_context: UOWTransaction, instances):  # pyright: ignore[reportUnusedParameter, reportUnknownParameterType, reportMissingParameterType]
    for obj in session.deleted:  # pyright: ignore[reportAny]
        if isinstance(obj, SoftDeleteMixin):
            session.expunge(obj)
            obj.deleted_at = datetime.now()
            session.add(obj)

    for obj in session.new:  # pyright: ignore[reportAny]
        if isinstance(obj, OperationMixin):
            user_id = session.info.get("user_id", None)
            obj.created_by_id = user_id if user_id else obj.created_by_id
            obj.updated_by_id = user_id if user_id else obj.updated_by_id

    for obj in session.dirty:  # pyright: ignore[reportAny]
        if isinstance(obj, OperationMixin):
            user_id = session.info.get("user_id", None)
            obj.updated_by_id = user_id if user_id else obj.updated_by_id


@event.listens_for(Session, "do_orm_execute")
def do_orm_execute(orm_execute_state: ORMExecuteState):
    skip_filter = cast(bool, orm_execute_state.execution_options.get("skip_filter", False))

    def _soft_delete_criteria(cls: type) -> ColumnElement[bool]:
        if issubclass(cls, SoftDeleteMixin):
            return cls.deleted_at.is_(None)
        return true()

    if orm_execute_state.is_select and not skip_filter:
        orm_execute_state.statement = orm_execute_state.statement.options(
            with_loader_criteria(
                entity_or_base=SoftDeleteMixin,
                where_criteria=_soft_delete_criteria,
                include_aliases=True,
                propagate_to_loaders=True,
            ),
        )
