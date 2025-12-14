import importlib
from pathlib import Path

from src.seedwork.application import ApplicationModule

work_order_module = ApplicationModule(name=Path(__file__).parents[1].name)
_ = importlib.import_module("src.modules.work_order.application.commands")
_ = importlib.import_module("src.modules.work_order.application.queries")
_ = importlib.import_module("src.modules.work_order.application.events")
