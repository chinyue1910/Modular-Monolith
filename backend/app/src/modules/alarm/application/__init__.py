import importlib
from pathlib import Path

from src.seedwork.application import ApplicationModule

alarm_module = ApplicationModule(name=Path(__file__).parents[1].name)
_ = importlib.import_module("src.modules.alarm.application.commands")
_ = importlib.import_module("src.modules.alarm.application.queries")
_ = importlib.import_module("src.modules.alarm.application.events")
