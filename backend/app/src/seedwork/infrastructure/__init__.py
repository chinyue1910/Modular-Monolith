import inspect
from collections.abc import Awaitable, Callable, Generator
from contextlib import AsyncExitStack
from contextvars import ContextVar
from functools import partial
from logging import Logger
from types import TracebackType, UnionType
from typing import Annotated, Any, Protocol, TypeVar, cast, get_args, get_origin, overload

import pytz
from celery import Celery
from fastapi import Depends, HTTPException, status
from fastapi.dependencies.models import Dependant
from fastapi.dependencies.utils import get_dependant, solve_dependencies
from fastapi.requests import Request
from sqlalchemy.orm import Session

from ..application import ApplicationModule
from ..application.commands import Command
from ..application.exceptions import ApplicationException
from ..application.queries import PaginationQuery, Query
from ..domain.events import DomainEvent
from ..domain.value_objects import GenericUUID
from ..infrastructure.database import get_session
from ..infrastructure.logging import logger

TResult = TypeVar("TResult")


class DependencyOverridesProvider:
    def __init__(self, overrides: dict[Callable[..., Any], Callable[..., Any]]) -> None:
        self.dependency_overrides: dict[Callable[..., Any], Callable[..., Any]] = overrides


class DependencyProvider:
    def __init__(
        self,
        active_request: ContextVar[Request],
        annotations: dict[type, object],
        dependency_overrides_provider: DependencyOverridesProvider | None = None,
    ):
        self._active_request: ContextVar[Request] = active_request
        self._annotations: dict[type, object] = annotations
        self._dependency_overrides_provider: DependencyOverridesProvider | None = (
            dependency_overrides_provider
        )

        self._dependencies: dict[str | type, object] = {}
        self._dependency_cache: dict[tuple[Callable[..., Any], tuple[str]], Any] = {}

    def register_dependency(self, key: str | type, value: object) -> None:
        self._dependencies[key] = value

    def has_dependency(self, key: str | type) -> bool:
        return key in self._dependencies

    def get_dependency(self, key: str | type) -> object:
        return self._dependencies[key]

    async def _proxy_handler_dependency(
        self,
        handler: Callable[..., Awaitable[TResult | tuple[int, TResult]]]
        | Callable[..., Awaitable[None]],
    ):
        sinature = inspect.signature(handler)
        new_params: list[inspect.Parameter] = []
        for param in sinature.parameters.values():
            if param.annotation in self._annotations:
                new_param = param.replace(annotation=self._annotations[param.annotation])
                new_params.append(new_param)

        new_sinature = sinature.replace(parameters=new_params)

        async def proxy(*args: object, **kwargs: object) -> TResult | tuple[int, TResult] | None:
            return await handler(*args, **kwargs)

        proxy.__signature__ = new_sinature  # pyright: ignore[reportFunctionMemberAccess]
        return proxy

    async def resolve_parameters(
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

        async with AsyncExitStack() as stack:
            solved_result = await solve_dependencies(
                request=self._active_request.get(),
                dependant=dependant,
                dependency_overrides_provider=self._dependency_overrides_provider,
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
                    parameters[name] = message
                    continue

                if name in self._dependencies:
                    parameters[name] = self._dependencies[name]
                    continue

                if name in solved_result.values:
                    parameters[name] = solved_result.values[name]
                    continue

            return parameters


class HandlerIteratorProvider(Protocol):
    @overload
    def __call__(
        self, message: Command
    ) -> Generator[Callable[..., Awaitable[None]], None, None]: ...

    @overload
    def __call__(
        self, message: Query[Any]
    ) -> Generator[Callable[..., Awaitable[Any]], None, None]: ...

    @overload
    def __call__(
        self, message: DomainEvent
    ) -> Generator[Callable[..., Awaitable[None]], None, None]: ...


class TransactionContext:
    def __init__(
        self,
        session: Session,
        dependency_provider: DependencyProvider,
        handlers_iterator: HandlerIteratorProvider,
    ):
        self._session: Session = session
        self._dependency_provider: DependencyProvider = dependency_provider
        self._handlers_iterator: HandlerIteratorProvider = handlers_iterator

        self.correlation_id: GenericUUID = GenericUUID.next_id()
        self._on_enter_transaction_context: (
            Callable[["TransactionContext"], Awaitable[None]] | None
        ) = None
        self._on_exit_transaction_context: (
            Callable[["TransactionContext", BaseException | None], Awaitable[None]] | None
        ) = None
        self._middlewares: list[
            Callable[["TransactionContext", Callable[[], Awaitable[Any]]], Awaitable[Any]]
        ] = []

    def configure(
        self,
        on_enter_transaction_context: Callable[["TransactionContext"], Awaitable[None]]
        | None = None,
        on_exit_transaction_context: Callable[
            ["TransactionContext", BaseException | None], Awaitable[None]
        ]
        | None = None,
        middlewares: list[
            Callable[["TransactionContext", Callable[[], Awaitable[Any]]], Awaitable[Any]]
        ]
        | None = None,
    ) -> None:
        self._on_enter_transaction_context = on_enter_transaction_context
        self._on_exit_transaction_context = on_exit_transaction_context
        self._middlewares = middlewares or []

    def set_dependency(self, key: str | type, value: object) -> None:
        self._dependency_provider.register_dependency(key, value)

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    def close(self) -> None:
        self._session.close()

    async def __aenter__(self) -> "TransactionContext":
        if self._on_enter_transaction_context:
            await self._on_enter_transaction_context(self)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._on_exit_transaction_context:
            await self._on_exit_transaction_context(self, exc_val)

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
        parameters = await self._dependency_provider.resolve_parameters(
            handler, message, pagination
        )

        call_next = partial(handler, **parameters)

        for middleware in self._middlewares:
            call_next = partial(middleware, self, call_next)

        return await call_next()

    async def execute_command(self, command: Command) -> None:
        try:
            for handler in self._handlers_iterator(command):
                return await self.call(handler, command)
        except ApplicationException as ex:
            cast(Logger, self._dependency_provider.get_dependency("logger")).error(
                f"Executing command {command} failed with error: {ex.detail}"
            )
            raise

        raise ApplicationException(
            detail=f"No handler found for command: {command}", status_code=500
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
    ) -> TResult | tuple[int, TResult]:
        try:
            for handler in self._handlers_iterator(query):
                return await self.call(handler, query, pagination)
        except ApplicationException as ex:
            cast(Logger, self._dependency_provider.get_dependency("logger")).error(
                f"Executing query {query} failed with error: {ex.detail}"
            )
            raise

        raise ApplicationException(detail=f"No handler found for query: {query}", status_code=500)

    async def publish(self, message: DomainEvent) -> None:
        message.correlation_id = self.correlation_id

        try:
            for handler in self._handlers_iterator(message):
                await self.call(handler, message)
        except ApplicationException as ex:
            cast(Logger, self._dependency_provider.get_dependency("logger")).error(
                f"Publishing event {message} failed with error: {ex.detail}"
            )
            raise


class Application(ApplicationModule):
    def __init__(self, name: str, celery_app: Celery, active_request: ContextVar[Request]):
        super().__init__(name=name)
        self._celery_app: Celery = celery_app
        self._active_request: ContextVar[Request] = active_request
        self._on_enter_transaction_context: (
            Callable[[TransactionContext], Awaitable[None]] | None
        ) = None
        self._on_exit_transaction_context: (
            Callable[[TransactionContext, BaseException | None], Awaitable[None]] | None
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

    async def run_background_job(self, **kwargs: dict[str, Any]) -> None:
        try:
            message = (
                Command.deserialize(kwargs)
                if "command_type" in kwargs
                else DomainEvent.deserialize(kwargs)
            )
            async with self.transaction_context() as ctx:
                if isinstance(message, Command):
                    return await ctx.execute_command(message)
                return await ctx.publish(message)
        except ApplicationException as ex:
            logger.error(
                f"Running background job {kwargs['command_type'] if 'command_type' in kwargs else kwargs['event_type']} failed with error: {ex.detail}"
            )
            raise HTTPException(detail=ex.detail, status_code=ex.status_code)

    def on_enter_transaction_context(self, func: Callable[[TransactionContext], Awaitable[None]]):
        self._on_enter_transaction_context = func
        return func

    def on_exit_transaction_context(
        self, func: Callable[[TransactionContext, BaseException | None], Awaitable[None]]
    ):
        self._on_exit_transaction_context = func
        return func

    def transaction_middleware(
        self,
        func: Callable[[TransactionContext, Callable[[], Awaitable[Any]]], Awaitable[Any]],
    ):
        self._transaction_middleware.append(func)
        return func

    def transaction_context(self) -> TransactionContext:
        session = next(get_session())
        active_request = self._active_request.get()
        session.info["user_id"] = (
            active_request.state.current_user_id
            if hasattr(active_request.state, "current_user_id")
            else None
        )

        dependency_provider = DependencyProvider(
            active_request=self._active_request,
            annotations=self.annotations,
            dependency_overrides_provider=DependencyOverridesProvider(
                {get_session: lambda: session}
            ),
        )
        dependency_provider.register_dependency("logger", logger)

        ctx = TransactionContext(
            session=session,
            dependency_provider=dependency_provider,
            handlers_iterator=self.iterate_handlers,
        )
        ctx.configure(
            on_enter_transaction_context=self._on_enter_transaction_context,
            on_exit_transaction_context=self._on_exit_transaction_context,
            middlewares=self._transaction_middleware,
        )
        return ctx
