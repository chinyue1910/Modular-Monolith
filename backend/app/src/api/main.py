from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException, Response, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from time import time

from .dependencies import NotifyDep

from src.seedwork.domain.exceptions import DomainException, EntityNotFoundException
from src.seedwork.application.exceptions import ApplicationException
from src.modules.notification.infrastructure.providers import WebSocketConnectionProvider


def get_application() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield

    app = FastAPI(swagger_ui_parameters={"docExpansion": "none"}, lifespan=lifespan)
    app.mount("/static", StaticFiles(directory="/code/app/src/static"), name="static")

    return app


app = get_application()


@app.exception_handler(ApplicationException | DomainException | EntityNotFoundException)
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
async def websocket_endpoint(websocket: WebSocket, access_token: str, notify_service: NotifyDep):
    connection = WebSocketConnectionProvider(websocket=websocket)
    await notify_service.connect(connection=connection, access_token=access_token)
    try:
        while True:
            await connection.receive_text()
    except WebSocketDisconnect:
        notify_service.disconnect(connection)
