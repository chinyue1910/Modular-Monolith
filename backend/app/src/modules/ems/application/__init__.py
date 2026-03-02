import importlib
from pathlib import Path

from src.seedwork.application import ApplicationModule

ems_module = ApplicationModule(name=Path(__file__).parents[1].name)
_ = importlib.import_module("src.modules.ems.application.commands")
_ = importlib.import_module("src.modules.ems.application.queries")
_ = importlib.import_module("src.modules.ems.application.events")
