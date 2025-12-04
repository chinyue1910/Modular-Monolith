import importlib
from pathlib import Path

from src.seedwork.application import ApplicationModule

work_order_module = ApplicationModule(name=Path(__file__).parents[1].name)
importlib.import_module("src.modules.work_order.application.commands")
importlib.import_module("src.modules.work_order.application.queries")
importlib.import_module("src.modules.work_order.application.events")
