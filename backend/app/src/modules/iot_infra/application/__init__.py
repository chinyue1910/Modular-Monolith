import importlib
from pathlib import Path

from src.seedwork.application import ApplicationModule

iot_infra_module = ApplicationModule(name=Path(__file__).parents[1].name)
_ = importlib.import_module("src.modules.iot_infra.application.commands")
_ = importlib.import_module("src.modules.iot_infra.application.queries")
_ = importlib.import_module("src.modules.iot_infra.application.events")
