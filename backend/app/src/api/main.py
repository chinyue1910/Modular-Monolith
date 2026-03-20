from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from time import time
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import configure_mappers
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from src.config.container import Container
from src.modules.alarm.infrastructure.models import *  # noqa: F403
from src.modules.identity.infrastructure.models import *  # noqa: F403
from src.modules.iot_infra.infrastructure.models import *  # noqa: F403
from src.modules.notification.application.providers import NotifyProvider, ConnectionProvider
from src.modules.notification.infrastructure import get_connection_provider, get_notify_provider
from src.modules.notification.infrastructure.models import *  # noqa: F403
from src.modules.ems.infrastructure.models import *  # noqa: F403
from src.modules.work_order.infrastructure.models import *  # noqa: F403
from src.modules.document.infrastructure.models import *  # noqa: F403
from src.seedwork.application.exceptions import ApplicationException
from src.seedwork.domain.exceptions import (
    BusinessRuleValidationException,
    DomainException,
    EntityNotFoundException,
)
from src.seedwork.infrastructure.logging import LoggerFactory
from src.seedwork.infrastructure.models import *  # noqa: F403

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
    alarm_setting_router,
    alarm_statistics_router,
    realtime_monitor_router,
    history_data_router,
    electricity_consumption_ratio_router,
    electricity_consumption_statistics_router,
    electricity_demand_trend_router,
    ems_overview_router,
    file_manage_router,
)


def get_application() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):  # pyright: ignore[reportUnusedParameter]
        LoggerFactory.configure()
        configure_mappers()
        yield

    app = FastAPI(swagger_ui_parameters={"docExpansion": "none"}, lifespan=lifespan)

    current_file_path = Path(__file__).resolve()

    app.mount(
        "/static", StaticFiles(directory=f"{current_file_path.parent.parent}/static"), name="static"
    )

    app.add_middleware(ProxyHeadersMiddleware, trusted_hosts=["*"])  # pyright: ignore[reportArgumentType]

    app.include_router(authentication_router)
    app.include_router(user_manage_router)
    app.include_router(role_setting_router)
    app.include_router(plant_setting_router)
    app.include_router(gateway_setting_router)
    app.include_router(group_node_router)
    app.include_router(device_setting_router)
    app.include_router(sensor_tag_setting_router)
    app.include_router(scada_setting_router)
    app.include_router(line_bot_setting_router)
    app.include_router(line_user_manage_router)
    app.include_router(electricity_usage_analysis_router)
    app.include_router(electricity_band_comparison_router)
    app.include_router(maintenance_review_router)
    app.include_router(routine_maintenance_router)
    app.include_router(approval_tracking_router)
    app.include_router(incident_management_router)
    app.include_router(maintenance_history_router)
    app.include_router(alarm_setting_router)
    app.include_router(alarm_statistics_router)
    app.include_router(realtime_monitor_router)
    app.include_router(history_data_router)
    app.include_router(electricity_consumption_ratio_router)
    app.include_router(electricity_consumption_statistics_router)
    app.include_router(electricity_demand_trend_router)
    app.include_router(ems_overview_router)
    app.include_router(file_manage_router)

    @app.exception_handler(DomainException)
    @app.exception_handler(EntityNotFoundException)
    @app.exception_handler(BusinessRuleValidationException)
    @app.exception_handler(ApplicationException)
    async def service_exception_handler(  # pyright: ignore[reportUnusedFunction]
        request: Request,  # pyright: ignore[reportUnusedParameter]
        exc: DomainException
        | EntityNotFoundException
        | BusinessRuleValidationException
        | ApplicationException,
    ):
        raise HTTPException(detail=exc.detail, status_code=exc.status_code)

    @app.exception_handler(ValueError)
    async def value_error_exception_handler(_: Request, exc: ValueError):  # pyright: ignore[reportUnusedFunction]
        raise HTTPException(detail=str(exc), status_code=400)

    @app.middleware("http")
    async def request_context_middleware(  # pyright: ignore[reportUnusedFunction]
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ):
        token = request.app.container.active_request.set(request)
        try:
            return await call_next(request)
        finally:
            request.app.container.active_request.reset(token)

    container = Container()
    app.container = container  # pyright: ignore[reportAttributeAccessIssue]

    return app


app = get_application()


@app.middleware("http")
async def add_process_time(request: Request, call_next: Callable[[Request], Awaitable[Response]]):
    start_time = time()
    response: Response = await call_next(request)
    process_time = time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.websocket("/ws/{access_token}")
async def websocket_endpoint(
    access_token: str,
    notify_provider: Annotated[NotifyProvider, Depends(get_notify_provider)],
    connection_provider: Annotated[ConnectionProvider, Depends(get_connection_provider)],
):
    await notify_provider.connect(connection=connection_provider, access_token=access_token)
    app.dependency_overrides[get_notify_provider] = lambda: notify_provider

    try:
        while True:
            _ = await connection_provider.receive_text()
    except WebSocketDisconnect:
        notify_provider.disconnect(connection_provider)
