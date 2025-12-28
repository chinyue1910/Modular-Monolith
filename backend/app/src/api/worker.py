from fastapi import Request

from src.config.container import Container
from src.seedwork.infrastructure.database import get_session
from src.seedwork.domain.value_objects import GenericUUID

container = Container()


@container.celery_app.task(name="ddd_bridge_task")
async def ddd_bridge_task(job: str, trigger_by_id: GenericUUID, **kwargs: object):
    fake_request = Request({"type": "http", "headers": [], "query_string": ""})
    with next(get_session()) as session:
        session.info["user_id"] = trigger_by_id
        container.application.set_request_session(session=session, request=fake_request)
        await container.application.run_background_jobs(job, **kwargs)
