import asyncio
import inspect
from contextlib import AsyncExitStack
from typing import TypeVar, overload, override
from collections.abc import Awaitable, Callable

from fastapi import HTTPException, Request, status
from fastapi.dependencies.models import Dependant
from fastapi.dependencies.utils import get_dependant, solve_dependencies
from sqlalchemy.orm import Session

from src.seedwork.application import ApplicationModule
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.repositories import GenericRepository
from src.seedwork.infrastructure.logging import logger
from src.modules.shared.application.providers import EventBus

from .annotation_provider import AnnotationProvider
from .dependency_provider import DependencyProvider

TResult = TypeVar("TResult")


class Application(ApplicationModule, EventBus):
    def __init__(
        self,
        name: str,
        annotation_provider: AnnotationProvider,
        dependency_provider: DependencyProvider,
    ):
        super().__init__(name=name)
        self._annotation_provider: AnnotationProvider = annotation_provider
        self._dependency_provider: DependencyProvider = dependency_provider
        self._session: Session | None = None

    def set_request_session(self, session: Session):
        self._session = session

    async def _proxy_handler_dependency(self, handler: Callable[..., Awaitable[TResult]]):
        sinature = inspect.signature(handler)
        new_params: list[inspect.Parameter] = []
        for param in sinature.parameters.values():
            if param.annotation in self._annotation_provider.annotations:
                new_param = param.replace(
                    annotation=self._annotation_provider.get_annotation(param.annotation)
                )
                new_params.append(new_param)
        new_sinature = sinature.replace(parameters=new_params)

        async def proxy(*args: object, **kwargs: object) -> TResult:
            return await handler(*args, **kwargs)

        proxy.__signature__ = new_sinature  # pyright: ignore[reportFunctionMemberAccess]
        return proxy

    async def _resolve_parameters(
        self,
        handler: Callable[..., Awaitable[TResult]],
        message: "Command | Query[TResult] | DomainEvent",
        pagination: PaginationQuery | None,
    ):
        proxy_handler = await self._proxy_handler_dependency(handler)
        dependant: Dependant = get_dependant(path="command", call=proxy_handler)
        if dependant.call is None or not callable(dependant.call):
            raise HTTPException(
                detail=f"Handler {proxy_handler} is not callable",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        fake_request = Request({"type": "http", "headers": [], "query_string": ""})
        async with AsyncExitStack() as stack:
            solved_result = await solve_dependencies(
                request=fake_request,
                dependant=dependant,
                async_exit_stack=stack,
                embed_body_fields=True,
            )

            if len(solved_result.errors) > 0:
                error_details = "\n".join([str(error) for error in solved_result.errors])
                logger.info(f"Dependency resolution errors: {error_details}")

            sinature = inspect.signature(handler)
            parameters: dict[str, object] = {
                name: (
                    message
                    if isinstance(param.annotation, type)
                    and issubclass(param.annotation, (Command, Query, DomainEvent))
                    else (
                        pagination
                        if param.annotation == PaginationQuery | None
                        else (
                            self._dependency_provider.get_dependency(param.annotation)
                            if param.annotation in self._dependency_provider.dependencies
                            else solved_result.values[name]
                        )
                    )
                )
                for name, param in sinature.parameters.items()
                if param.annotation != inspect.Parameter.empty
            }
            return parameters

    async def call(
        self,
        handler: Callable[..., Awaitable[TResult]],
        message: "Command | Query[TResult] | DomainEvent",
        pagination: PaginationQuery | None = None,
    ):
        if self._session is None:
            raise HTTPException(
                detail="Database session is not set in application.",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        parameters = await self._resolve_parameters(handler, message, pagination)

        repository_dependencies: list[GenericRepository] = [
            dependency
            for dependency in parameters.values()
            if isinstance(dependency, GenericRepository)
        ]

        if asyncio.iscoroutinefunction(handler):
            result = await handler(**parameters)
        else:
            result = handler(**parameters)

        for repository_dependency in repository_dependencies:
            for domain_event in await repository_dependency.collect_events():
                await self.publish_event(domain_event)

        self._session.commit()

        return result

    async def execute_command(self, command: Command) -> None:
        try:
            for handler in self.iterate_handlers(command):
                _ = await self.call(handler, command)
        except ApplicationException as ex:
            logger.error(f"Executing command {command} failed with error: {ex.detail}")
            raise HTTPException(detail=ex.detail, status_code=ex.status_code)

    @overload
    async def execute_query(self, query: Query[TResult], pagination: None = None) -> TResult: ...

    @overload
    async def execute_query(
        self, query: Query[TResult], pagination: PaginationQuery
    ) -> tuple[int, TResult]: ...

    async def execute_query(
        self, query: Query[TResult], pagination: PaginationQuery | None = None
    ) -> TResult | tuple[int, TResult]:
        try:
            for handler in self.iterate_handlers(query):
                return await self.call(handler, query, pagination)
        except ApplicationException as ex:
            logger.error(f"Executing query {query} failed with error: {ex.detail}")
            raise HTTPException(detail=ex.detail, status_code=ex.status_code)

        raise HTTPException(
            detail=f"No handler found for query: {query}",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    @override
    async def publish_event(self, domain_event: DomainEvent) -> None:
        try:
            for handler in self.iterate_handlers(domain_event):
                _ = await self.call(handler, domain_event)
        except ApplicationException as ex:
            logger.error(f"Publishing event {domain_event} failed with error: {ex.detail}")
            raise HTTPException(detail=ex.detail, status_code=ex.status_code)


def create_application(
    annotation_provider: AnnotationProvider, dependency_provider: DependencyProvider
) -> Application:
    from src.modules.authentication.application import authentication_module
    from src.modules.identity.application import identity_module
    from src.modules.iot_infra.application import iot_infra_module
    from src.modules.third_party.application import third_party_module
    from src.modules.time_of_use.application import time_of_use_module

    application = Application(
        name="Application",
        annotation_provider=annotation_provider,
        dependency_provider=dependency_provider,
    )
    dependency_provider.add_dependency(EventBus, application)

    application.include_module(authentication_module)
    application.include_module(identity_module)
    application.include_module(iot_infra_module)
    application.include_module(time_of_use_module)
    application.include_module(third_party_module)

    return application
