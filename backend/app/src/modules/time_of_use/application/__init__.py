import importlib
from pathlib import Path

from src.seedwork.application import ApplicationModule

time_of_use_module = ApplicationModule(name=Path(__file__).parents[1].name)
_ = importlib.import_module("src.modules.time_of_use.application.commands")
_ = importlib.import_module("src.modules.time_of_use.application.queries")
_ = importlib.import_module("src.modules.time_of_use.application.events")
