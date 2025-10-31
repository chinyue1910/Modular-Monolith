from pathlib import Path

from src.seedwork.application import ApplicationModule

identity_module = ApplicationModule(name=Path(__file__).parents[2].name)
