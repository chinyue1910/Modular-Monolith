import asyncio
from typing import Any

from celery import Celery
from celery.schedules import crontab
from fastapi import Request

from src.config import default_settings
from src.config.container import Container
from src.modules.work_order.application.commands import (
    CheckRunningHoursRulesCommand,
    CheckIntervalDaysRulesCommand,
)
from src.modules.alarm.application.commands import CheckAlertRulesCommand

container = Container()

celery_app = container.celery_app


@celery_app.on_after_configure.connect
def setup_periodic_tasks(sender: Celery, **kwargs: object):
    if default_settings.ENVIRONMENT == "production":
        _ = sender.add_periodic_task(
            5 * 60,
            ddd_bridge_task.s(**CheckRunningHoursRulesCommand().serialize()),
            name="check_running_hours_rules",
        )
        _ = sender.add_periodic_task(
            crontab(hour=0, minute=0),
            ddd_bridge_task.s(**CheckIntervalDaysRulesCommand().serialize()),
            name="check_interval_day_rules",
        )
        _ = sender.add_periodic_task(
            60,
            ddd_bridge_task.s(**CheckAlertRulesCommand().serialize()),
            name="check_alert_rules",
        )


@celery_app.task(name="ddd_bridge_task")
def ddd_bridge_task(**kwargs: dict[str, Any]):
    if (loop := asyncio.get_event_loop()).is_running():
        return asyncio.run_coroutine_threadsafe(_ddd_bridge_task_impl(**kwargs), loop).result()
    else:
        return loop.run_until_complete(_ddd_bridge_task_impl(**kwargs))


async def _ddd_bridge_task_impl(**kwargs: dict[str, Any]):
    fake_request = Request({"type": "http", "headers": [], "query_string": ""})
    token = container.active_request.set(fake_request)
    await container.application.run_background_job(**kwargs)
    container.active_request.reset(token)
