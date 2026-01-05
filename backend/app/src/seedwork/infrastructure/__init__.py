import inspect
from collections.abc import Awaitable, Callable
from contextlib import AsyncExitStack
from dataclasses import asdict, is_dataclass
from types import UnionType
from typing import Annotated, Any, TypeVar, get_args, get_origin, overload, override
from uuid import UUID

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
from ..infrastructure.logging import logger
from ..infrastructure.models import DomainEvent as DomainEventModel

TResult = TypeVar("TResult")


def _dict_factory(data: list[tuple[str, Any]]):
    result: list[tuple[str, Any]] = []
    for key, value in data:
        if isinstance(value, (UUID, GenericUUID)):
            result.append((key, value.hex))
        elif is_dataclass(value) and not isinstance(value, type):
            result.append((key, asdict(value, dict_factory=_dict_factory)))
        else:
            result.append((key, value))
    return dict(result)


class Application(ApplicationModule, EventBus):
    def __init__(
        self,
        name: str,
        celery_app: Celery,
    ):
        super().__init__(name=name)
        self._celery_app: Celery = celery_app
        self._session: Session | None = None
        self._request: Request | None = None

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

    def set_request_session(self, session: Session, request: Request):
        self._session = session
        self._request = request

    async def _proxy_handler_dependency(
        self,
        handler: Callable[..., Awaitable[TResult | tuple[int, TResult]]]
        | Callable[..., Awaitable[None]],
    ):
        sinature = inspect.signature(handler)
        new_params: list[inspect.Parameter] = []
        for param in sinature.parameters.values():
            if param.annotation in self.annotations:
                new_param = param.replace(annotation=self.annotations[param.annotation])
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
        dependant: Dependant = get_dependant(path="command", call=proxy_handler)
        if dependant.call is None or not callable(dependant.call):
            raise HTTPException(
                detail=f"Handler {proxy_handler} is not callable",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        if self._request is None:
            raise HTTPException(
                detail="Request is not set", status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        async with AsyncExitStack() as stack:
            solved_result = await solve_dependencies(
                request=self._request,
                dependant=dependant,
                async_exit_stack=stack,
                embed_body_fields=True,
            )

            if len(solved_result.errors) > 0:
                error_details = "\n".join([str(error) for error in solved_result.errors])
                logger.info(f"Dependency resolution errors: {error_details}")

            sinature = inspect.signature(handler)
            parameters: dict[str, object] = {}
            for name, param in sinature.parameters.items():
                annotation = param.annotation

                if annotation == inspect.Parameter.empty:
                    continue

                if isinstance(annotation, type) and issubclass(
                    annotation, (Command, Query, DomainEvent)
                ):
                    parameters[name] = message
                    continue

                if isinstance(annotation, type) and issubclass(annotation, EventBus):
                    parameters[name] = self
                    continue

                if get_origin(annotation) is UnionType and any(
                    issubclass(arg, PaginationQuery) for arg in get_args(annotation)
                ):
                    parameters[name] = pagination
                    continue

                if name in solved_result.values:
                    parameters[name] = solved_result.values[name]
                    continue

            return parameters

    @overload
    async def call_query(
        self,
        handler: Callable[..., Awaitable[TResult]],
        message: Query[TResult],
        pagination: None = None,
    ) -> TResult: ...

    @overload
    async def call_query(
        self,
        handler: Callable[..., Awaitable[tuple[int, TResult]]],
        message: Query[TResult],
        pagination: PaginationQuery,
    ) -> tuple[int, TResult]: ...

    async def call_query(
        self,
        handler: Callable[..., Awaitable[TResult]] | Callable[..., Awaitable[tuple[int, TResult]]],
        message: Query[TResult],
        pagination: PaginationQuery | None = None,
    ) -> TResult | tuple[int, TResult]:
        if self._session is None:
            raise HTTPException(
                detail="Database session is not set in application.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        parameters = await self._resolve_parameters(handler, message, pagination)

        result = await handler(**parameters)

        self._session.commit()

        return result

    async def call_command(self, handler: Callable[..., Awaitable[None]], message: Command) -> None:
        if self._session is None:
            raise HTTPException(
                detail="Database session is not set in application.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        parameters = await self._resolve_parameters(handler, message)

        repository_dependencies: list[GenericRepository[Any]] = [
            dependency
            for dependency in parameters.values()
            if isinstance(dependency, GenericRepository)
        ]

        result = await handler(**parameters)

        domain_events = [
            domain_event
            for repository_dependency in repository_dependencies
            for domain_event in await repository_dependency.collect_events()
        ]

        self._session.add_all(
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

        self._session.commit()

        for domain_event in domain_events:
            domain_event.correlation_id = message.id
            await self.publish_event(domain_event)

        return result

    async def call_event(
        self,
        handler: Callable[..., Awaitable[None]],
        message: DomainEvent,
    ) -> None:
        if self._session is None:
            raise HTTPException(
                detail="Database session is not set in application.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        if message.correlation_id is None:
            raise HTTPException(
                detail="Correlation ID is not set in event.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        parameters = await self._resolve_parameters(handler, message)

        repository_dependencies: list[GenericRepository[Any]] = [
            dependency
            for dependency in parameters.values()
            if isinstance(dependency, GenericRepository)
        ]

        result = await handler(**parameters)

        domain_events = [
            domain_event
            for repository_dependency in repository_dependencies
            for domain_event in await repository_dependency.collect_events()
        ]

        self._session.add_all(
            [
                DomainEventModel(
                    id=domain_event.id,
                    correlation_id=message.correlation_id,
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

        self._session.commit()

        for domain_event in domain_events:
            domain_event.correlation_id = message.correlation_id
            await self.publish_event(domain_event)

        return result

    async def _send_task(self, message: Command | DomainEvent) -> None:
        _ = self._celery_app.send_task(
            name="ddd_bridge_task",
            task_id=message.id.hex,
            kwargs={
                "job": message.__class__.__name__,
                **asdict(message, dict_factory=_dict_factory),
            },
            eta=message.eta,
        )

    @override
    async def execute_command(self, command: Command) -> None:
        if self._session:
            command.trigger_by_id = self._session.info.get("user_id", None)

        if command.eta is not None:
            await self._send_task(command)
        else:
            try:
                for handler in self.iterate_handlers(command):
                    _ = await self.call_command(handler, command)
                    break
            except ApplicationException as ex:
                logger.error(f"Executing command {command} failed with error: {ex.detail}")
                raise HTTPException(detail=ex.detail, status_code=ex.status_code)

    @overload
    async def execute_query(self, query: Query[TResult], pagination: None = None) -> TResult: ...

    @overload
    async def execute_query(
        self, query: Query[TResult], pagination: PaginationQuery
    ) -> tuple[int, TResult]: ...

    @override
    async def execute_query(
        self, query: Query[TResult], pagination: PaginationQuery | None = None
    ) -> TResult | tuple[int, TResult]:
        if self._session:
            query.trigger_by_id = self._session.info.get("user_id", None)

        try:
            for handler in self.iterate_handlers(query):
                return await self.call_query(handler, query, pagination)
        except ApplicationException as ex:
            logger.error(f"Executing query {query} failed with error: {ex.detail}")
            raise HTTPException(detail=ex.detail, status_code=ex.status_code)

        raise HTTPException(
            detail=f"No handler found for query: {query}",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    @override
    async def publish_event(self, domain_event: DomainEvent) -> None:
        if self._session:
            domain_event.trigger_by_id = self._session.info.get("user_id", None)

        if domain_event.correlation_id is None:
            raise ValueError("Correlation ID is not set in event.")

        if domain_event.eta is not None:
            await self._send_task(domain_event)
        else:
            try:
                for handler in self.iterate_handlers(domain_event):
                    _ = await self.call_event(handler, domain_event)
            except ApplicationException as ex:
                logger.error(f"Publishing event {domain_event} failed with error: {ex.detail}")
                raise HTTPException(detail=ex.detail, status_code=ex.status_code)

    @override
    async def run_background_job(self, job: str, **kwargs: object) -> None:
        try:
            message = next(self.iterate_message(job, **kwargs))
            for handler in self.iterate_handlers(message):
                if isinstance(message, DomainEvent):
                    _ = await self.call_event(handler, message)

                if isinstance(message, Command):
                    _ = await self.call_command(handler, message)
                    break
        except ApplicationException as ex:
            logger.error(f"Running background job {job} failed with error: {ex.detail}")
            raise HTTPException(detail=ex.detail, status_code=ex.status_code)

    @override
    async def cancel_background_job(self, task_id: str) -> None:
        try:
            _ = self._celery_app.control.terminate(task_id)
        except ApplicationException as ex:
            logger.error(f"Canceling background job {task_id} failed with error: {ex.detail}")
            raise HTTPException(detail=ex.detail, status_code=ex.status_code)
