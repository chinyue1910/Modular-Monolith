from collections.abc import Awaitable
from contextvars import ContextVar
from functools import partial
from importlib import import_module
from typing import Any, Callable

from celery import Celery
from fastapi import Request

from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.repositories import GenericRepository
from src.seedwork.domain.value_objects import CurrentUser
from src.seedwork.infrastructure import Application, TransactionContext
from src.seedwork.infrastructure.database import DataBaseSession


def create_application(celery_app: Celery, active_request: ContextVar[Request]) -> Application:
    from src.modules.authentication.application import authentication_module

    import_module("src.modules.authentication.infrastructure")  # pyright: ignore[reportUnusedCallResult]
    from src.modules.identity.application import identity_module

    import_module("src.modules.identity.infrastructure")  # pyright: ignore[reportUnusedCallResult]
    from src.modules.iot_infra.application import iot_infra_module

    import_module("src.modules.iot_infra.infrastructure")  # pyright: ignore[reportUnusedCallResult]
    from src.modules.notification.application import notification_module

    import_module("src.modules.notification.infrastructure")  # pyright: ignore[reportUnusedCallResult]
    from src.modules.ems.application import ems_module

    import_module("src.modules.ems.infrastructure")  # pyright: ignore[reportUnusedCallResult]
    from src.modules.work_order.application import work_order_module

    import_module("src.modules.work_order.infrastructure")  # pyright: ignore[reportUnusedCallResult]
    from src.modules.shared.application import shared_module

    import_module("src.modules.shared.infrastructure")  # pyright: ignore[reportUnusedCallResult]
    from src.modules.alarm.application import alarm_module

    import_module("src.modules.alarm.infrastructure")  # pyright: ignore[reportUnusedCallResult]
    from src.modules.document.application import document_module

    import_module("src.modules.document.infrastructure")  # pyright: ignore[reportUnusedCallResult]

    application = Application(
        name="Application", celery_app=celery_app, active_request=active_request
    )

    application.include_module(authentication_module)
    application.include_module(identity_module)
    application.include_module(iot_infra_module)
    application.include_module(ems_module)
    application.include_module(notification_module)
    application.include_module(work_order_module)
    application.include_module(alarm_module)
    application.include_module(shared_module)
    application.include_module(document_module)

    @application.on_enter_transaction_context
    async def on_enter_transaction_context(context: TransactionContext) -> None:  # pyright: ignore[reportUnusedFunction]
        context.set_dependency("publish_event", context.publish_event)

    @application.on_publish_scheduled_event
    async def on_publish_scheduled_event(message: DomainEvent) -> None:  # pyright: ignore[reportUnusedFunction]
        await application.send_task(message)

    @application.on_exit_transaction_context
    async def on_exit_transaction_context(  # pyright: ignore[reportUnusedFunction]
        context: TransactionContext, exc_val: BaseException | None
    ) -> None:
        session = context.get_dependency(DataBaseSession)
        if exc_val:
            session.rollback()
        else:
            session.commit()
        session.close()

    @application.transaction_middleware
    async def event_collector_middleware(  # pyright: ignore[reportUnusedFunction]
        context: TransactionContext, call_next: Callable[[], Awaitable[Any]]
    ) -> Any:
        result = await call_next()

        if isinstance(call_next, partial):
            repository_dependencies: list[GenericRepository[Any]] = [
                dependency
                for dependency in call_next.keywords.values()
                if isinstance(dependency, GenericRepository)
            ]

            domain_events = [
                domain_event
                for repository_dependency in repository_dependencies
                for domain_event in await repository_dependency.save_domain_events(
                    context.correlation_id
                )
            ]

            for domain_event in domain_events:
                await context.publish_event(domain_event)

        return result

    @application.register_dependency(CurrentUser)
    async def get_current_user(request: Request) -> CurrentUser:  # pyright: ignore[reportUnusedFunction]
        return CurrentUser(
            id=request.state.current_user_id, access_token=request.state.access_token
        )

    return application
