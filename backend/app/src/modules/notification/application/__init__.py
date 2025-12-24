import importlib
from pathlib import Path

from src.seedwork.application import ApplicationModule

notification_module = ApplicationModule(name=Path(__file__).parents[1].name)
_ = importlib.import_module("src.modules.notification.application.commands")
_ = importlib.import_module("src.modules.notification.application.queries")
_ = importlib.import_module("src.modules.notification.application.events")
