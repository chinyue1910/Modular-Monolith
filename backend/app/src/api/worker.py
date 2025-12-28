from fastapi import Request
import asyncio
from src.config.container import Container
from src.seedwork.infrastructure.database import get_session
from src.seedwork.domain.value_objects import GenericUUID

container = Container()

celery_app = container.celery_app


@celery_app.task(name="ddd_bridge_task")
def ddd_bridge_task(job: str, trigger_by_id: GenericUUID, **kwargs: object):
    if (loop := asyncio.get_event_loop()).is_running():
        return asyncio.run_coroutine_threadsafe(
            _ddd_bridge_task_impl(job, trigger_by_id, **kwargs), loop
        ).result()
    else:
        return loop.run_until_complete(_ddd_bridge_task_impl(job, trigger_by_id, **kwargs))


async def _ddd_bridge_task_impl(job: str, trigger_by_id: GenericUUID, **kwargs: object):
    fake_request = Request({"type": "http", "headers": [], "query_string": ""})
    with next(get_session()) as session:
        session.info["user_id"] = trigger_by_id
        container.application.set_request_session(session=session, request=fake_request)
        kwargs["trigger_by_id"] = trigger_by_id
        await container.application.run_background_jobs(job, **kwargs)
