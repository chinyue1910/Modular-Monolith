from pathlib import Path

from src.seedwork.application import ApplicationModule

third_party_module = ApplicationModule(name=Path(__file__).parents[2].name)
