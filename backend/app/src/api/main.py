from contextlib import asynccontextmanager
from time import time
import os

from fastapi import FastAPI, HTTPException, Request, Response, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import configure_mappers

from src.modules.identity.infrastructure.models import *  # noqa: F403
from src.modules.iot_infra.infrastructure.models import *  # noqa: F403
from src.modules.shared.application.providers import NotifyProvider
from src.modules.shared.dependencies import ConnectionProviderDep
from src.modules.third_party.infrastructure.models import *  # noqa: F403
from src.seedwork.domain.exceptions import (
    BusinessRuleValidationException,
    DomainException,
    EntityNotFoundException,
)
from src.seedwork.infrastructure.logging import LoggerFactory, logger

from .dependencies import DependencyProviderDep
from .routers import (
    authentication_router,
    gateway_setting_router,
    group_node_router,
    line_bot_setting_router,
    plant_setting_router,
    role_setting_router,
    scada_setting_router,
    sensor_tag_setting_router,
    user_manage_router,
    line_user_manage_router,
    device_setting_router,
    electricity_usage_analysis_router,
    electricity_band_comparison_router,
)


def get_application() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        LoggerFactory.configure()
        configure_mappers()
        yield

    app = FastAPI(swagger_ui_parameters={"docExpansion": "none"}, lifespan=lifespan)

    app.mount("/static", StaticFiles(directory=f"{os.getcwd()}/app/src/static"), name="static")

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

    return app


app = get_application()


@app.exception_handler(DomainException)
@app.exception_handler(EntityNotFoundException)
@app.exception_handler(BusinessRuleValidationException)
async def service_exception_handler(
    request: Request,
    exc: DomainException | EntityNotFoundException | BusinessRuleValidationException,
):
    logger.error(f"Domain error occurred: {exc.detail}")
    raise HTTPException(detail=exc.detail, status_code=exc.status_code)


@app.middleware("http")
async def add_process_time(request: Request, call_next):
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
    dependency_provider: DependencyProviderDep,
    connection_provider: ConnectionProviderDep,
):
    notify_provider = dependency_provider.get_dependency(NotifyProvider)
    await notify_provider.connect(connection=connection_provider, access_token=access_token)
    try:
        while True:
            await connection_provider.receive_text()
    except WebSocketDisconnect:
        notify_provider.disconnect(connection_provider)
