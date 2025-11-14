import asyncio
import inspect
from typing import Callable, TypeVar, overload

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from src.modules.shared.application.providers import EventBus
from src.seedwork.application import ApplicationModule
from src.seedwork.application.commands import Command
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.repositories import GenericRepository
from src.seedwork.infrastructure.logging import logger

from ..infrastructure.dependency_provider import DependencyProvider

TResult = TypeVar("TResult")


class Application(ApplicationModule, EventBus):
    def __init__(self, name: str, dependency_provider: DependencyProvider, session: Session):
        super().__init__(name=name)
        self._dependency_provider = dependency_provider
        self._session = session

    def _resolve_parameters(
        self,
        handler: Callable,
        message: "Command | Query | DomainEvent",
        pagination: PaginationQuery | None,
    ):
        sinature = inspect.signature(handler)
        parameters = {
            name: (
                message
                if isinstance(param.annotation, type)
                and issubclass(param.annotation, (Command, Query, DomainEvent))
                else (
                    pagination
                    if param.annotation == PaginationQuery | None
                    else self._dependency_provider.get_dependency(param.annotation)
                )
            )
            for name, param in sinature.parameters.items()
            if param.annotation != inspect.Parameter.empty
        }
        return parameters

    async def call(
        self,
        handler: Callable,
        message: "Command | Query | DomainEvent",
        pagination: PaginationQuery | None = None,
    ):
        parameters = self._resolve_parameters(handler, message, pagination)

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
                return await self.call(handler, command)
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

    async def publish_event(self, domain_event: DomainEvent):
        try:
            for handler in self.iterate_handlers(domain_event):
                await self.call(handler, domain_event)
        except ApplicationException as ex:
            logger.error(f"Publishing event {domain_event} failed with error: {ex.detail}")
            raise HTTPException(detail=ex.detail, status_code=ex.status_code)
