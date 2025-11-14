import importlib
from pathlib import Path

from src.seedwork.application import ApplicationModule

authentication_module = ApplicationModule(name=Path(__file__).parents[1].name)
importlib.import_module("src.modules.authentication.application.commands")
importlib.import_module("src.modules.authentication.application.queries")
importlib.import_module("src.modules.authentication.application.events")
