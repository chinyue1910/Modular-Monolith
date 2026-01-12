import asyncio
from typing import cast

from celery import Celery
from celery.schedules import crontab
from fastapi import Request

from src.config.container import Container
from src.modules.work_order.application.commands import (
    CheckRunningHoursRulesCommand,
    CheckIntervalDaysRulesCommand,
)
from src.seedwork.domain.value_objects import GenericUUID
from src.seedwork.infrastructure.database import get_session

container = Container()

celery_app = container.celery_app


@celery_app.on_after_configure.connect
def setup_periodic_tasks(sender: Celery, **kwargs: object):
    _ = sender.add_periodic_task(
        5 * 60,
        ddd_bridge_task.s(job=CheckRunningHoursRulesCommand.__name__, id=GenericUUID.next_id()),
        name="check_running_hours_rules",
    )
    _ = sender.add_periodic_task(
        crontab(hour=0, minute=0),
        ddd_bridge_task.s(
            job=CheckIntervalDaysRulesCommand.__name__,
            id=GenericUUID.next_id(),
        ),
        name="check_interval_day_rules",
    )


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
        await container.application.run_background_job(job, **kwargs)
