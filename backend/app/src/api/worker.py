import asyncio
from typing import cast

from fastapi import Request

from src.config.container import Container
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.database import get_session

container = Container()

celery_app = container.celery_app


@celery_app.task(name="ddd_bridge_task")
def ddd_bridge_task(job: str, **kwargs: object):
    if (loop := asyncio.get_event_loop()).is_running():
        return asyncio.run_coroutine_threadsafe(_ddd_bridge_task_impl(job, **kwargs), loop).result()
    else:
        return loop.run_until_complete(_ddd_bridge_task_impl(job, **kwargs))


async def _ddd_bridge_task_impl(job: str, **kwargs: object):
    fake_request = Request({"type": "http", "headers": [], "query_string": ""})
    with next(get_session()) as session:
        if trigger_by_id := cast(str | None, kwargs.get("trigger_by_id")):
            session.info["user_id"] = GenericUUID(trigger_by_id)
        container.application.set_request_session(session=session, request=fake_request)
        await container.application.run_background_jobs(job, **kwargs)
