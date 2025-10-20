from pathlib import Path

from src.seedwork.application import ApplicationModule

iot_infra_module = ApplicationModule(name=Path(__file__).parents[2].name)
