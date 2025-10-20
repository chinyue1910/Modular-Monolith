import asyncio
import inspect
from typing import Annotated, Callable, Type, TypeVar, overload

from fastapi import Depends, BackgroundTasks

from src.modules.authentication.dependencies import AuthenticationModuleDep
from src.seedwork.application import ApplicationModule
from src.seedwork.application.commands import Command
from src.seedwork.application.queries import PaginationQuery, Query
from src.seedwork.domain.events import DomainEvent
from src.seedwork.domain.repositories import GenericRepository
from src.modules.shared.dependencies import SharedModuleDep

TResult = TypeVar("TResult")
TDependency = TypeVar("TDependency")


class DependencyProvider:
    def __init__(
        self,
        authentication_module_dep: AuthenticationModuleDep,
        shared_module_dep: SharedModuleDep,
    ):
        self._dependencies = {
            **authentication_module_dep.dependencies,
            **shared_module_dep.dependencies,
        }

    def get_dependency(self, annotation: Type[TDependency]) -> TDependency:
        if annotation in self._dependencies:
            return self._dependencies[annotation]

        raise Exception(f"Cannot resolve dependency: {annotation}")

    def add_dependency(self, annotation: Type[TDependency], dependency: TDependency):
        self._dependencies[annotation] = dependency


DependencyProviderDep = Annotated[DependencyProvider, Depends(DependencyProvider)]


class EventBus(ApplicationModule):
    def __init__(self, name: str, dependency_provider: DependencyProviderDep):
        super().__init__(name=name)
        self._dependency_provider = dependency_provider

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
                if param.annotation in {Command, Query, DomainEvent}
                else (
                    pagination
                    if param.annotation == PaginationQuery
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

        result = handler(**parameters)
        if asyncio.iscoroutinefunction(handler):
            result = await handler(**parameters)

        for repository_dependency in repository_dependencies:
            for domain_event in await repository_dependency.collect_events():
                await self.publish_event(domain_event)

        return result

    async def execute_command(self, command: Command):
        for handler in self.iterate_handlers(command):
            return await self.call(handler, command)

    @overload
    async def execute_query(self, query: Query[TResult], pagination: None = None) -> TResult: ...

    @overload
    async def execute_query(
        self, query: Query[TResult], pagination: PaginationQuery
    ) -> tuple[int, TResult]: ...

    async def execute_query(
        self, query: Query[TResult], pagination: PaginationQuery | None = None
    ) -> TResult | tuple[int, TResult]:
        for handler in self.iterate_handlers(query):
            return await self.call(handler, query, pagination)
        raise Exception(f"No handler found for query: {query}")

    async def publish_event(self, domain_event: DomainEvent):
        for handler in self.iterate_handlers(domain_event):
            await self.call(handler, domain_event)


ApplicationDep = Annotated[EventBus, Depends(EventBus)]
