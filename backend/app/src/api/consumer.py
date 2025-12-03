from ipaddress import IPv4Address
from typing import Annotated

from faststream import Depends, FastStream
from faststream.rabbit import ExchangeType, RabbitBroker, RabbitExchange, RabbitQueue
from faststream.security import SASLPlaintext
from pydantic import BaseModel, Field
from sqlalchemy.orm import configure_mappers
from src.seedwork.infrastructure.logging import LoggerFactory, logger

from src.config.container import Container
from src.modules.iot_infra.application.commands import (
    AppendTimeSeriesCommand,
    CreateGatewayCommand,
    CreateSensorTagCommand,
)
from src.seedwork.infrastructure.database import SessionDep
from src.modules.identity.infrastructure.models import *  # noqa: F403
from src.modules.iot_infra.infrastructure.models import *  # noqa: F403
from src.modules.third_party.infrastructure.models import *  # noqa: F403
from src.modules.time_of_use.infrastructure.models import *  # noqa: F403

from .infrastructure import Application


class MqttMessage(BaseModel):
    timestamp: int = Field(..., description="時間戳記")
    client_id: str = Field(..., description="客戶端 ID")
    topic: str = Field(..., description="主題名稱")
    peerhost: IPv4Address = Field(..., description="IP 位址")
    username: str = Field(..., description="使用者名稱")
    label: str = Field(..., description="標籤")
    value: float = Field(..., description="數值")
    control: bool = Field(..., description="是否可控")


broker = RabbitBroker(
    host="rabbitmq",
    port=5672,
    security=SASLPlaintext(username="guest", password="guest"),
    virtualhost="/",
)

dlx = RabbitExchange(name="dlx", type=ExchangeType.DIRECT, durable=True)
dlq = RabbitQueue(name="dlq", durable=True, routing_key="dead_letter")
mqtt = RabbitQueue(
    name="mqtt",
    durable=True,
    arguments={
        "x-dead-letter-exchange": "dlx",
        "x-dead-letter-routing-key": "dead_letter",
    },
)


def get_application() -> FastStream:
    app = FastStream(broker)

    container = Container()
    app.container = container  # type: ignore

    return app


app = get_application()


@app.on_startup
async def startup_event():
    LoggerFactory.configure()
    configure_mappers()


def get_event_bus(session: SessionDep) -> Application:
    application: Application = app.container.application  # type: ignore
    application.set_request_session(session)
    return application


ApplicationDep = Annotated[Application, Depends(get_event_bus)]


@broker.subscriber(queue=dlq, exchange=dlx)
async def dead_letter_handler(message: MqttMessage):
    # TODO: Implement dead letter handling logic
    pass


@broker.subscriber(queue=mqtt)
async def mqtt_message_handler(message: MqttMessage, application: ApplicationDep):
    command = CreateGatewayCommand(
        client_id=message.client_id,
        username=message.username,
        peername=message.peerhost,
        topic=message.topic,
    )
    await application.execute_command(command)
    command = CreateSensorTagCommand(
        client_id=message.client_id,
        name=message.label,
        control=message.control,
        topic=message.topic,
    )
    await application.execute_command(command)
    command = AppendTimeSeriesCommand(
        timestamp=message.timestamp,
        topic=message.topic,
        value=message.value,
    )
    await application.execute_command(command)


@app.after_startup
async def declare_queue():
    await broker.declare_exchange(dlx)
    await broker.declare_queue(dlq)
    await broker.declare_queue(mqtt)
