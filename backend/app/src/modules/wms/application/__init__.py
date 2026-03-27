import importlib
from pathlib import Path

from src.seedwork.application import ApplicationModule

wms_module = ApplicationModule(name=Path(__file__).parents[1].name)
_ = importlib.import_module("src.modules.wms.application.commands")
_ = importlib.import_module("src.modules.wms.application.queries")
_ = importlib.import_module("src.modules.wms.application.events")
