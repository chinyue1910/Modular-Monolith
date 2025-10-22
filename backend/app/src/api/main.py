from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException, Response, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from time import time

from .dependencies import DependencyProviderDep

from src.seedwork.domain.exceptions import DomainException, EntityNotFoundException
from src.seedwork.application.exceptions import ApplicationException
from src.modules.shared.application.providers import ConnectionProvider, NotifyProvider
from .routers import authentication_router, user_manage_router, role_setting_router


def get_application() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield

    app = FastAPI(swagger_ui_parameters={"docExpansion": "none"}, lifespan=lifespan)

    app.mount("/static", StaticFiles(directory="/code/app/src/static"), name="static")

    app.include_router(authentication_router)
    app.include_router(user_manage_router)
    app.include_router(role_setting_router)

    return app


app = get_application()


@app.exception_handler(ApplicationException)
@app.exception_handler(DomainException)
@app.exception_handler(EntityNotFoundException)
async def service_exception_handler(
    request: Request, exc: ApplicationException | DomainException | EntityNotFoundException
):
    raise HTTPException(detail=exc.message, status_code=exc.status_code)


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
async def websocket_endpoint(access_token: str, dependency_provider: DependencyProviderDep):
    connection_provider = dependency_provider.get_dependency(ConnectionProvider)
    notify_provider = dependency_provider.get_dependency(NotifyProvider)
    await notify_provider.connect(connection=connection_provider, access_token=access_token)
    try:
        while True:
            await connection_provider.receive_text()
    except WebSocketDisconnect:
        notify_provider.disconnect(connection_provider)
