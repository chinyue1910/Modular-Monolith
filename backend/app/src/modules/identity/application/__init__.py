import importlib
from pathlib import Path

from src.seedwork.application import ApplicationModule

identity_module = ApplicationModule(name=Path(__file__).parents[1].name)
importlib.import_module("src.modules.identity.application.commands")
importlib.import_module("src.modules.identity.application.queries")
importlib.import_module("src.modules.identity.application.events")
