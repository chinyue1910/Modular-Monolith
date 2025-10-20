from typing import Annotated

from fastapi import Depends, Request

from src.modules.notification.application.providers import NotifyProvider


def get_notify(request: Request) -> NotifyProvider:
    return request.app.container.notification_container.services.notify_provider()


NotifyDep = Annotated[NotifyProvider, Depends(get_notify)]
