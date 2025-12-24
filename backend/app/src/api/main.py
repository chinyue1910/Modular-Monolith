import os
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from time import time

from fastapi import FastAPI, HTTPException, Request, Response, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import configure_mappers
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from src.config.container import Container
from src.modules.identity.infrastructure.models import *  # noqa: F403
from src.modules.iot_infra.infrastructure.models import *  # noqa: F403
from src.modules.notification.application.providers import NotifyProvider
from src.modules.notification.dependencies import ConnectionProviderDep, NotifyProviderDep
from src.modules.notification.infrastructure.models import *  # noqa: F403
from src.modules.time_of_use.infrastructure.models import *  # noqa: F403
from src.modules.work_order.infrastructure.models import *  # noqa: F403
from src.seedwork.domain.exceptions import (
    BusinessRuleValidationException,
    DomainException,
    EntityNotFoundException,
)
from src.seedwork.infrastructure.logging import LoggerFactory, logger
from src.seedwork.infrastructure.models import *  # noqa: F403

from .dependencies import DependencyProviderDep
from .routers import (
    approval_tracking_router,
    authentication_router,
    device_setting_router,
    electricity_band_comparison_router,
    electricity_usage_analysis_router,
    gateway_setting_router,
    group_node_router,
    incident_management_router,
    line_bot_setting_router,
    line_user_manage_router,
    maintenance_history_router,
    maintenance_review_router,
    plant_setting_router,
    role_setting_router,
    routine_maintenance_router,
    scada_setting_router,
    sensor_tag_setting_router,
    user_manage_router,
)


def get_application() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):  # pyright: ignore[reportUnusedParameter]
        LoggerFactory.configure()
        configure_mappers()
        yield

    app = FastAPI(swagger_ui_parameters={"docExpansion": "none"}, lifespan=lifespan)

    app.mount("/static", StaticFiles(directory=f"{os.getcwd()}/app/src/static"), name="static")

    app.add_middleware(ProxyHeadersMiddleware, trusted_hosts=["*"])  # pyright: ignore[reportArgumentType]

    app.include_router(authentication_router)
    app.include_router(user_manage_router)
    app.include_router(role_setting_router)
    app.include_router(plant_setting_router)
    app.include_router(gateway_setting_router)
    app.include_router(line_bot_setting_router)
    app.include_router(group_node_router)
    app.include_router(scada_setting_router)
    app.include_router(sensor_tag_setting_router)
    app.include_router(line_user_manage_router)
    app.include_router(device_setting_router)
    app.include_router(electricity_usage_analysis_router)
    app.include_router(electricity_band_comparison_router)
    app.include_router(maintenance_review_router)
    app.include_router(routine_maintenance_router)
    app.include_router(approval_tracking_router)
    app.include_router(incident_management_router)
    app.include_router(maintenance_history_router)

    container = Container()
    app.container = container  # pyright: ignore[reportAttributeAccessIssue]

    return app


app = get_application()


@app.exception_handler(DomainException)
@app.exception_handler(EntityNotFoundException)
@app.exception_handler(BusinessRuleValidationException)
async def service_exception_handler(
    request: Request,  # pyright: ignore[reportUnusedParameter]
    exc: DomainException | EntityNotFoundException | BusinessRuleValidationException,
):
    logger.error(f"Domain error occurred: {exc.detail}")
    raise HTTPException(detail=exc.detail, status_code=exc.status_code)


@app.middleware("http")
async def add_process_time(request: Request, call_next: Callable[[Request], Awaitable[Response]]):
    start_time = time()
    response: Response = await call_next(request)
    process_time = time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


@app.middleware("http")
async def clear_session_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
):
    container: Container = request.app.container
    response: Response = await call_next(request)
    container.clear_dependencies()
    return response


@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.websocket("/ws/{access_token}")
async def websocket_endpoint(
    access_token: str,
    notify_provider: NotifyProviderDep,
    connection_provider: ConnectionProviderDep,
    dependency_provider: DependencyProviderDep,
):
    dependency_provider.add_dependency(NotifyProvider, notify_provider)
    await notify_provider.connect(connection=connection_provider, access_token=access_token)
    try:
        while True:
            _ = await connection_provider.receive_text()
    except WebSocketDisconnect:
        notify_provider.disconnect(connection_provider)
