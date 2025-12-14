import importlib
from pathlib import Path

from src.seedwork.application import ApplicationModule

authentication_module = ApplicationModule(name=Path(__file__).parents[1].name)
_ = importlib.import_module("src.modules.authentication.application.commands")
_ = importlib.import_module("src.modules.authentication.application.queries")
_ = importlib.import_module("src.modules.authentication.application.events")
