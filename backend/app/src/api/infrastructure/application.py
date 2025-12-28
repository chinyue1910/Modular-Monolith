from celery import Celery
from src.seedwork.infrastructure import Application


def create_application(celery_app: Celery) -> Application:
    from src.modules.authentication.application import authentication_module
    from src.modules.identity.application import identity_module
    from src.modules.iot_infra.application import iot_infra_module
    from src.modules.notification.application import notification_module
    from src.modules.time_of_use.application import time_of_use_module
    from src.modules.work_order.application import work_order_module
    from src.modules.shared.application import shared_module

    application = Application(name="Application", celery_app=celery_app)

    application.include_module(authentication_module)
    application.include_module(identity_module)
    application.include_module(iot_infra_module)
    application.include_module(time_of_use_module)
    application.include_module(notification_module)
    application.include_module(work_order_module)
    application.include_module(shared_module)

    return application
