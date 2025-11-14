import importlib
from pathlib import Path

from src.seedwork.application import ApplicationModule

iot_infra_module = ApplicationModule(name=Path(__file__).parents[1].name)
importlib.import_module("src.modules.iot_infra.application.commands")
importlib.import_module("src.modules.iot_infra.application.queries")
importlib.import_module("src.modules.iot_infra.application.events")
