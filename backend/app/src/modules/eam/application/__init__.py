import importlib
from pathlib import Path

from src.seedwork.application import ApplicationModule

eam_module = ApplicationModule(name=Path(__file__).parents[1].name)
_ = importlib.import_module("src.modules.eam.application.commands")
_ = importlib.import_module("src.modules.eam.application.queries")
_ = importlib.import_module("src.modules.eam.application.events")
