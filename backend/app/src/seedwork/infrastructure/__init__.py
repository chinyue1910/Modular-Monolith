import inspect
from collections.abc import Awaitable, Callable
from contextlib import AsyncExitStack
from types import TracebackType, UnionType
from typing import Annotated, Any, TypeVar, get_args, get_origin, overload, override

import pytz
from celery import Celery
from fastapi import Depends, HTTPException, Request, status
from fastapi.dependencies.models import Dependant
from fastapi.dependencies.utils import get_dependant, solve_dependencies
from sqlalchemy.orm import Session

from ..application import ApplicationModule
from ..application.commands import Command
from ..application.event_bus import EventBus
from ..application.exceptions import ApplicationException
from ..application.queries import PaginationQuery, Query
from ..domain.events import DomainEvent
from ..domain.repositories import GenericRepository
from ..domain.value_objects import GenericUUID
from ..infrastructure.database import get_session
from ..infrastructure.logging import logger
from ..infrastructure.models import DomainEvent as DomainEventModel


TResult = TypeVar("TResult")


class TransactionContext:
    def __init__(self, _app: "Application", session: Session):
        self._app: "Application" = _app
        self._session: Session = session
        self._dependency_cache: dict[tuple[Callable[..., Any], tuple[str]], Any] = {}

    async def __aenter__(self) -> "TransactionContext":
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if exc_type is None:
            self._session.commit()
        else:
            self._session.rollback()

    async def _proxy_handler_dependency(
        self,
        handler: Callable[..., Awaitable[TResult | tuple[int, TResult]]]
        | Callable[..., Awaitable[None]],
    ):
        sinature = inspect.signature(handler)
        new_params: list[inspect.Parameter] = []
        for param in sinature.parameters.values():
            if param.annotation in self._app.annotations:
                new_param = param.replace(annotation=self._app.annotations[param.annotation])
                new_params.append(new_param)

        new_sinature = sinature.replace(parameters=new_params)

        async def proxy(*args: object, **kwargs: object) -> TResult | tuple[int, TResult] | None:
            return await handler(*args, **kwargs)

        proxy.__signature__ = new_sinature  # pyright: ignore[reportFunctionMemberAccess]
        return proxy

    async def _resolve_parameters(
        self,
        handler: Callable[..., Awaitable[TResult]]
        | Callable[..., Awaitable[tuple[int, TResult]]]
        | Callable[..., Awaitable[None]],
        message: Command | Query[TResult] | DomainEvent,
        pagination: PaginationQuery | None = None,
    ) -> dict[str, object]:
        proxy_handler = await self._proxy_handler_dependency(handler)
        dependant: Dependant = get_dependant(path="message", call=proxy_handler)
        if dependant.call is None or not callable(dependant.call):
            raise HTTPException(
                detail=f"Handler {proxy_handler} is not callable",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        class DependencyOverridesProvider:
            def __init__(self, overrides: dict[Callable[..., Any], Callable[..., Any]]) -> None:
                self.dependency_overrides: dict[Callable[..., Any], Callable[..., Any]] = overrides

        async with AsyncExitStack() as stack:
            solved_result = await solve_dependencies(
                request=Request({"type": "http", "headers": [], "query_string": ""}),
                dependant=dependant,
                dependency_overrides_provider=DependencyOverridesProvider(
                    {get_session: lambda: self._session}
                ),
                dependency_cache=self._dependency_cache,
                async_exit_stack=stack,
                embed_body_fields=True,
            )

            self._dependency_cache = solved_result.dependency_cache

            if len(solved_result.errors) > 0:
                error_details = "\n".join([str(error) for error in solved_result.errors])
                logger.info(f"Dependency resolution errors: {error_details}")

            sinature = inspect.signature(handler)
            parameters: dict[str, object] = {}
            for name, param in sinature.parameters.items():
                annotation = param.annotation

                if annotation == inspect.Parameter.empty:
                    continue

                if get_origin(annotation) is UnionType and any(
                    issubclass(arg, PaginationQuery) for arg in get_args(annotation)
                ):
                    parameters[name] = pagination
                    continue

                if issubclass(annotation, (Command, Query, DomainEvent)):
                    message.trigger_by_id = self._session.info.get("user_id", None)
                    parameters[name] = message
                    continue

                if issubclass(annotation, EventBus):
                    parameters[name] = self
                    continue

                if name in solved_result.values:
                    parameters[name] = solved_result.values[name]
                    continue

            return parameters

    @overload
    async def call(
        self,
        handler: Callable[..., Awaitable[None]],
        message: Command,
        pagination: None = None,
    ) -> None: ...

    @overload
    async def call(
        self,
        handler: Callable[..., Awaitable[TResult]],
        message: Query[TResult],
        pagination: None = None,
    ) -> TResult: ...

    @overload
    async def call(
        self,
        handler: Callable[..., Awaitable[tuple[int, TResult]]],
        message: Query[TResult],
        pagination: PaginationQuery,
    ) -> tuple[int, TResult]: ...

    @overload
    async def call(
        self,
        handler: Callable[..., Awaitable[None]],
        message: DomainEvent,
        pagination: None = None,
    ) -> None: ...

    async def call(
        self,
        handler: Callable[..., Awaitable[None]]
        | Callable[..., Awaitable[TResult]]
        | Callable[..., Awaitable[tuple[int, TResult]]],
        message: Command | Query[TResult] | DomainEvent,
        pagination: PaginationQuery | None = None,
    ) -> TResult | tuple[int, TResult] | None:
        parameters = await self._resolve_parameters(handler, message, pagination)

        result = await handler(**parameters)

        if isinstance(message, Query):
            return result

        repository_dependencies: list[GenericRepository[Any]] = [
            dependency
            for dependency in parameters.values()
            if isinstance(dependency, GenericRepository)
        ]

        domain_events = [
            domain_event
            for repository_dependency in repository_dependencies
            for domain_event in await repository_dependency.collect_events()
        ]

        self.session.add_all(
            [
                DomainEventModel(
                    id=domain_event.id,
                    correlation_id=message.id,
                    aggregate_id=domain_event.aggregate_id,
                    aggregate_type=domain_event.aggregate_type,
                    event_type=domain_event.event_type,
                    occurred_on=domain_event.occurred_on,
                    version=domain_event.version,
                    payload=domain_event.payload,
                )
                for domain_event in domain_events
            ]
        )

        self.session.commit()

        for domain_event in domain_events:
            await self.publish(domain_event, message.id)

    async def execute_command(self, command: Command) -> None:
        try:
            for handler in self._app.iterate_handlers(command):
                return await self.call(handler, command)
        except ApplicationException as ex:
            logger.error(f"Executing command {command} failed with error: {ex.detail}")
            raise HTTPException(detail=ex.detail, status_code=ex.status_code)

        raise HTTPException(
            detail=f"No handler found for command: {command}",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    @overload
    async def execute_query(self, query: Query[TResult], pagination: None = None) -> TResult: ...

    @overload
    async def execute_query(
        self, query: Query[TResult], pagination: PaginationQuery
    ) -> tuple[int, TResult]: ...

    async def execute_query(
        self,
        query: Query[TResult],
        pagination: PaginationQuery | None = None,
    ) -> TResult | tuple[int, TResult] | None:
        try:
            for handler in self._app.iterate_handlers(query):
                return await handler(query, pagination)
        except ApplicationException as ex:
            logger.error(f"Executing query {query} failed with error: {ex.detail}")
            raise HTTPException(detail=ex.detail, status_code=ex.status_code)

        raise HTTPException(
            detail=f"No handler found for query: {query}",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    async def publish(self, message: DomainEvent, correlation_id: GenericUUID) -> None:
        message.correlation_id = correlation_id

        try:
            for handler in self._app.iterate_handlers(message):
                return await self.call(handler, message)
        except ApplicationException as ex:
            logger.error(f"Publishing event {message} failed with error: {ex.detail}")
            raise HTTPException(detail=ex.detail, status_code=ex.status_code)


class Application(ApplicationModule, EventBus):
    def __init__(self, name: str, celery_app: Celery):
        super().__init__(name=name)
        self._celery_app: Celery = celery_app
        self._on_create_transaction_context: (
            Callable[[TransactionContext], Awaitable[None]] | None
        ) = None
        self._on_enter_transaction_context: (
            Callable[[TransactionContext], Awaitable[None]] | None
        ) = None
        self._on_exit_transaction_context: (
            Callable[[TransactionContext], Awaitable[None]] | None
        ) = None
        self._transaction_middleware: list[
            Callable[[TransactionContext, Callable[[], Awaitable[Any]]], Awaitable[Any]]
        ] = []

    @property
    def annotations(self) -> dict[type, object]:
        def collect_recursive(module: ApplicationModule) -> dict[type, object]:
            annotations: dict[type, object] = {
                annotation: Annotated[annotation, Depends(func)]
                for annotation, func in module._injectables.items()
            }
            for sub_module in module._sub_modules:
                annotations.update(collect_recursive(sub_module))

            return annotations

        return collect_recursive(self)

    async def _send_task(self, message: Command | DomainEvent) -> None:
        assert message.eta is not None

        tz = pytz.timezone("Asia/Taipei")

        _ = self._celery_app.send_task(
            name="ddd_bridge_task", kwargs=message.serialize(), eta=tz.localize(message.eta)
        )

    @overload
    async def execute(self, message: Command, pagination: None = None) -> None: ...

    @overload
    async def execute(self, message: Query[TResult], pagination: None = None) -> TResult: ...

    @overload
    async def execute(
        self, message: Query[TResult], pagination: PaginationQuery
    ) -> tuple[int, TResult]: ...

    @override
    async def execute(
        self,
        message: Command | Query[TResult],
        pagination: PaginationQuery | None = None,
    ) -> TResult | tuple[int, TResult] | None:
        if isinstance(message, Command) and message.eta is not None:
            return await self._send_task(message)

        async with self.transaction_context() as ctx:
            if isinstance(message, Command):
                return await ctx.execute_command(message)

            return await ctx.execute_query(message, pagination)

    @override
    async def run_background_job(self, **kwargs: dict[str, Any]) -> None:
        try:
            message = (
                Command.deserialize(kwargs)
                if "command_type" in kwargs
                else DomainEvent.deserialize(kwargs)
            )
            logger.info(f"Running background job {message}")
            for handler in self.iterate_handlers(message):
                return await self.call(handler, message)
        except ApplicationException as ex:
            logger.error(
                f"Running background job {kwargs['command_type'] if 'command_type' in kwargs else kwargs['event_type']} failed with error: {ex.detail}"
            )
            raise HTTPException(detail=ex.detail, status_code=ex.status_code)

    def on_create_transaction_context(self, func: Callable[[TransactionContext], Awaitable[None]]):
        self._on_create_transaction_context = func
        return func

    def on_enter_transaction_context(self, func: Callable[[TransactionContext], Awaitable[None]]):
        self._on_enter_transaction_context = func
        return func

    def on_exit_transaction_context(self, func: Callable[[TransactionContext], Awaitable[None]]):
        self._on_exit_transaction_context = func
        return func

    def transaction_middleware(
        self,
        func: Callable[[TransactionContext, Callable[[], Awaitable[Any]]], Awaitable[Any]],
    ):
        self._transaction_middleware.append(func)
        return func

    def transaction_context(self) -> TransactionContext:
        with next(get_session()) as session:
            return TransactionContext(self, session)
