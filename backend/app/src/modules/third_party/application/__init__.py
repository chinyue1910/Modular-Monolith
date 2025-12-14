import importlib
from pathlib import Path

from src.seedwork.application import ApplicationModule

third_party_module = ApplicationModule(name=Path(__file__).parents[1].name)
_ = importlib.import_module("src.modules.third_party.application.commands")
_ = importlib.import_module("src.modules.third_party.application.queries")
_ = importlib.import_module("src.modules.third_party.application.events")
