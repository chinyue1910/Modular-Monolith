import importlib
from pathlib import Path

from src.seedwork.application import ApplicationModule

document_module = ApplicationModule(name=Path(__file__).parents[1].name)
_ = importlib.import_module("src.modules.document.application.commands")
_ = importlib.import_module("src.modules.document.application.queries")
_ = importlib.import_module("src.modules.document.application.events")
