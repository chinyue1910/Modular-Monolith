import asyncio

import click
import random
from datetime import date, time, datetime
from faker import Faker
from sqlalchemy import select
from sqlalchemy.orm import Session
from src.database import engine, Base
from src.model import (
    Tenant,
    Permission,
    Role,
    User,
    Plant,
    ElectricType,
    ElectricTypeBasic,
    ElectricTypeRule,
    Scada,
    ScadaModule,
    ScadaModuleItem,
    RoleDocument,
    RoleScada,
)
from src.utils import RedisManager, module_manager
from src.config import security_settings
from src.model.electric_type_rule import PeakType, WeekType
from src.constant import documents
from backend.app.src.modules.role_setting.infrastructure.models.role_scada import Permission as ScadaPermission

fake = Faker()


async def init_electric_types(session: Session):
    session.add_all(
        [
            ElectricType(
                title="表燈(住商)電價-非時間電價-住宅用",
                is_time_electric=False,
                summer_start=date.today().replace(month=6, day=1),
                summer_end=date.today().replace(month=9, day=30),
                basics=[
                    ElectricTypeBasic(is_summer=True, price=1.63, cumulative_kwh=0),
                    ElectricTypeBasic(is_summer=True, price=2.38, cumulative_kwh=120),
                    ElectricTypeBasic(is_summer=True, price=3.52, cumulative_kwh=330),
                    ElectricTypeBasic(is_summer=True, price=4.8, cumulative_kwh=500),
                    ElectricTypeBasic(is_summer=True, price=5.83, cumulative_kwh=700),
                    ElectricTypeBasic(is_summer=True, price=7.69, cumulative_kwh=1000),
                    ElectricTypeBasic(is_summer=False, price=1.63, cumulative_kwh=0),
                    ElectricTypeBasic(is_summer=False, price=2.1, cumulative_kwh=120),
                    ElectricTypeBasic(is_summer=False, price=2.89, cumulative_kwh=330),
                    ElectricTypeBasic(is_summer=False, price=3.94, cumulative_kwh=500),
                    ElectricTypeBasic(is_summer=False, price=4.74, cumulative_kwh=700),
                    ElectricTypeBasic(is_summer=False, price=6.03, cumulative_kwh=1000),
                ],
            ),
            ElectricType(
                title="表燈(住商)電價-非時間電價-住宅以外非營業用",
                is_time_electric=False,
                summer_start=date.today().replace(month=6, day=1),
                summer_end=date.today().replace(month=9, day=30),
                basics=[
                    ElectricTypeBasic(is_summer=True, price=1.63, cumulative_kwh=0),
                    ElectricTypeBasic(is_summer=True, price=2.38, cumulative_kwh=120),
                    ElectricTypeBasic(is_summer=True, price=3.52, cumulative_kwh=330),
                    ElectricTypeBasic(is_summer=True, price=4.8, cumulative_kwh=500),
                    ElectricTypeBasic(is_summer=True, price=5.83, cumulative_kwh=700),
                    ElectricTypeBasic(is_summer=True, price=7.69, cumulative_kwh=1000),
                    ElectricTypeBasic(is_summer=False, price=1.63, cumulative_kwh=0),
                    ElectricTypeBasic(is_summer=False, price=2.1, cumulative_kwh=120),
                    ElectricTypeBasic(is_summer=False, price=2.89, cumulative_kwh=330),
                    ElectricTypeBasic(is_summer=False, price=3.94, cumulative_kwh=500),
                    ElectricTypeBasic(is_summer=False, price=4.74, cumulative_kwh=700),
                    ElectricTypeBasic(is_summer=False, price=6.03, cumulative_kwh=1000),
                ],
            ),
            ElectricType(
                title="表燈(住商)電價-非時間電價-營業用",
                is_time_electric=False,
                summer_start=date.today().replace(month=6, day=1),
                summer_end=date.today().replace(month=9, day=30),
                basics=[
                    ElectricTypeBasic(is_summer=True, price=2.53, cumulative_kwh=0),
                    ElectricTypeBasic(is_summer=True, price=3.55, cumulative_kwh=330),
                    ElectricTypeBasic(is_summer=True, price=4.25, cumulative_kwh=700),
                    ElectricTypeBasic(is_summer=True, price=6.62, cumulative_kwh=1500),
                    ElectricTypeBasic(is_summer=True, price=6.75, cumulative_kwh=3000),
                    ElectricTypeBasic(is_summer=False, price=2.12, cumulative_kwh=0),
                    ElectricTypeBasic(is_summer=False, price=2.91, cumulative_kwh=330),
                    ElectricTypeBasic(is_summer=False, price=3.44, cumulative_kwh=700),
                    ElectricTypeBasic(is_summer=False, price=5.2, cumulative_kwh=1500),
                    ElectricTypeBasic(is_summer=False, price=5.3, cumulative_kwh=3000),
                ],
            ),
            ElectricType(
                title="表燈(住商)電價-時間電價-簡易型二段式",
                is_time_electric=True,
                summer_start=date.today().replace(month=6, day=1),
                summer_end=date.today().replace(month=9, day=30),
                rules=[
                    # 尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=4.71,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=4.48,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=4.48,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=1.85,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.78,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.78,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.85,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.78,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.85,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.78,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                ],
            ),
            ElectricType(
                title="表燈(住商)電價-時間電價-簡易型三段式",
                is_time_electric=True,
                summer_start=date.today().replace(month=6, day=1),
                summer_end=date.today().replace(month=9, day=30),
                rules=[
                    # 尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(16, 00),
                        end_time=time(22, 00),
                        price=6.49,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 半尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=time(16, 0),
                        price=4.26,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(22, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=4.26,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=4.06,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=4.06,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=1.85,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.78,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.78,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.85,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.78,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.85,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.78,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                ],
            ),
            ElectricType(
                title="表燈(住商)電價-時間電價-標準型二段式",
                is_time_electric=True,
                summer_start=date.today().replace(month=6, day=1),
                summer_end=date.today().replace(month=9, day=30),
                rules=[
                    # 尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=4.02,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=3.92,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=3.92,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=1.66,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.58,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.58,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 半尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.14,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=2.06,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.06,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=1.66,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.58,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.58,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.66,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.58,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                ],
            ),
            ElectricType(
                title="表燈(住商)電價-時間電價-標準型三段式",
                is_time_electric=True,
                summer_start=date.today().replace(month=6, day=1),
                summer_end=date.today().replace(month=9, day=30),
                rules=[
                    # 尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(16, 00),
                        end_time=time(22, 00),
                        price=5.93,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 半尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=time(16, 0),
                        price=3.67,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(22, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=3.67,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=3.56,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=3.56,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=1.64,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.56,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.56,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 半尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.94,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=1.86,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.86,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=1.64,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.56,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.56,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.64,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.56,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                ],
            ),
            ElectricType(
                title="低壓電力電價-非時間電價",
                is_time_electric=False,
                summer_start=date.today().replace(month=6, day=1),
                summer_end=date.today().replace(month=9, day=30),
                basics=[
                    ElectricTypeBasic(is_summer=True, price=2.95, cumulative_kwh=0),
                    ElectricTypeBasic(is_summer=False, price=2.8, cumulative_kwh=0),
                ],
            ),
            ElectricType(
                title="低壓電力電價-時間電價-二段式",
                is_time_electric=True,
                summer_start=date.today().replace(month=6, day=1),
                summer_end=date.today().replace(month=9, day=30),
                rules=[
                    # 尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=4.02,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=3.92,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=3.92,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=1.66,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.58,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.58,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 半尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.14,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=2.06,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.06,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=1.66,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.58,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.58,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.66,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.58,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                ],
            ),
            ElectricType(
                title="低壓電力電價-時間電價-三段式",
                is_time_electric=True,
                summer_start=date.today().replace(month=6, day=1),
                summer_end=date.today().replace(month=9, day=30),
                rules=[
                    # 尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(16, 00),
                        end_time=time(22, 00),
                        price=5.93,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 半尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=time(16, 0),
                        price=3.67,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(22, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=3.67,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=3.56,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=3.56,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=1.64,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.56,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.56,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 半尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.94,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=1.86,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.86,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=1.64,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.56,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.56,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.64,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.56,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                ],
            ),
            ElectricType(
                title="低壓電力電價-時間電價-電動車充換電設施電價",
                is_time_electric=True,
                summer_start=date.today().replace(month=6, day=1),
                summer_end=date.today().replace(month=9, day=30),
                rules=[
                    # 尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(16, 0),
                        end_time=time(22, 0),
                        price=9.34,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(15, 0),
                        end_time=time(21, 0),
                        price=9.1,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(16, 0),
                        price=2.29,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(22, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.29,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(15, 0),
                        price=2.18,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(21, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.18,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.29,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.18,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.29,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.18,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                ],
            ),
            ElectricType(
                title="高壓電力電價-時間電價-二段式",
                is_time_electric=True,
                summer_start=date.today().replace(month=5, day=16),
                summer_end=date.today().replace(month=10, day=15),
                rules=[
                    # 尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=5.05,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=4.77,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=4.77,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=2.03,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.85,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.85,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 半尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.18,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=2,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=2.03,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.85,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.85,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.03,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.85,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                ],
            ),
            ElectricType(
                title="高壓電力電價-時間電價-三段式",
                is_time_electric=True,
                summer_start=date.today().replace(month=5, day=16),
                summer_end=date.today().replace(month=10, day=15),
                rules=[
                    # 尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(16, 00),
                        end_time=time(22, 00),
                        price=7.03,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 半尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=time(16, 0),
                        price=4.39,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(22, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=4.39,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=4.11,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=4.11,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=1.91,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.75,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.75,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 半尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.04,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=1.89,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.89,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=1.91,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.75,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.75,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.91,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.75,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                ],
            ),
            ElectricType(
                title="高壓電力電價-時間電價-批次生產",
                is_time_electric=True,
                summer_start=date.today().replace(month=5, day=16),
                summer_end=date.today().replace(month=10, day=15),
                rules=[
                    # 尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(15, 30),
                        end_time=time(21, 30),
                        price=9.29,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(15, 30),
                        end_time=time(21, 30),
                        price=8.78,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(15, 30),
                        price=2.37,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(21, 30),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.37,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(15, 30),
                        price=2.16,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(21, 30),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.16,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 半尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(15, 30),
                        end_time=time(21, 30),
                        price=2.54,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(15, 30),
                        end_time=time(21, 30),
                        price=2.34,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(15, 30),
                        price=2.37,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(21, 30),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.37,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(15, 30),
                        price=2.16,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(21, 30),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.16,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.37,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.16,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                ],
            ),
            ElectricType(
                title="特高壓電力電價-時間電價-二段式",
                is_time_electric=True,
                summer_start=date.today().replace(month=5, day=16),
                summer_end=date.today().replace(month=10, day=15),
                rules=[
                    # 尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=4.68,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=4.39,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=4.39,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=1.94,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.74,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.74,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 半尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.16,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=1.96,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.96,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=1.94,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.74,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.74,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.94,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.74,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                ],
            ),
            ElectricType(
                title="特高壓電力電價-時間電價-三段式",
                is_time_electric=True,
                summer_start=date.today().replace(month=5, day=16),
                summer_end=date.today().replace(month=10, day=15),
                rules=[
                    # 尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(16, 00),
                        end_time=time(22, 00),
                        price=6.58,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 半尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=time(16, 0),
                        price=4.08,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(22, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=4.08,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=3.82,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=3.82,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=1.83,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.66,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.66,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 半尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(9, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.98,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(6, 0),
                        end_time=time(11, 0),
                        price=1.83,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(14, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.83,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(9, 0),
                        price=1.83,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(6, 0),
                        price=1.66,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(11, 0),
                        end_time=time(14, 0),
                        price=1.66,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.83,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=1.66,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                ],
            ),
            ElectricType(
                title="特高壓電力電價-時間電價-批次生產",
                is_time_electric=True,
                summer_start=date.today().replace(month=5, day=16),
                summer_end=date.today().replace(month=10, day=15),
                rules=[
                    # 尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(15, 30),
                        end_time=time(21, 30),
                        price=8.63,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(15, 30),
                        end_time=time(21, 30),
                        price=8.15,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(15, 30),
                        price=2.26,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(21, 30),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.26,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(15, 30),
                        price=2.03,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(21, 30),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.03,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 半尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(15, 30),
                        end_time=time(21, 30),
                        price=2.52,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(15, 30),
                        end_time=time(21, 30),
                        price=2.28,
                        peak_type=PeakType.HALF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(15, 30),
                        price=2.26,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(21, 30),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.26,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(15, 30),
                        price=2.03,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(21, 30),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.03,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.26,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.03,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                ],
            ),
            ElectricType(
                title="高壓及特高壓電力電價-時間電價-電動車充換電設施電價",
                is_time_electric=True,
                summer_start=date.today().replace(month=6, day=1),
                summer_end=date.today().replace(month=9, day=30),
                rules=[
                    # 尖峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(16, 0),
                        end_time=time(22, 0),
                        price=9.34 * 0.95,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(15, 0),
                        end_time=time(21, 0),
                        price=9.1 * 0.95,
                        peak_type=PeakType.PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    # 離峰
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=time(16, 0),
                        price=2.29 * 0.95,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(22, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.29 * 0.95,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=time(15, 0),
                        price=2.18 * 0.95,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(21, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.18 * 0.95,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.WORKING_DAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.29 * 0.95,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.18 * 0.95,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SATURDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=True,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.29 * 0.95,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                    ElectricTypeRule(
                        is_summer=False,
                        start_time=time(0, 0),
                        end_time=datetime.max.time().isoformat(timespec="seconds"),
                        price=2.18 * 0.95,
                        peak_type=PeakType.OFF_PEAK,
                        week_type=WeekType.SUNDAY,
                    ),
                ],
            ),
        ]
    )


async def init_scada_modules(session: Session):
    session.add_all(
        [
            ScadaModule(
                module_en_name="sewage",
                module_zh_name="污水處理",
                scada_module_items=[
                    ScadaModuleItem(
                        item_en_name="Pump",
                        item_zh_name="泵浦",
                        image_name="泵浦.png",
                    ),
                    ScadaModuleItem(
                        item_en_name="Blower",
                        item_zh_name="鼓風機",
                        image_name="鼓風機.png",
                    ),
                    ScadaModuleItem(
                        item_en_name="Mixer",
                        item_zh_name="攪拌機",
                        image_name="攪拌機.png",
                    ),
                    ScadaModuleItem(
                        item_en_name="Aerator",
                        item_zh_name="曝氣機",
                        image_name="曝氣機.png",
                    ),
                    ScadaModuleItem(
                        item_en_name="VFD",
                        item_zh_name="變頻器",
                        image_name="變頻器.png",
                    ),
                ],
            )
        ]
    )


async def init_platform(session: Session) -> int:
    await init_electric_types(session=session)
    await init_permissions(session=session)
    await init_scada_modules(session=session)

    permissions = session.scalars(select(Permission)).all()

    root_role = Role(name="root", permissions=permissions)

    root_user = User(
        account="root",
        password=security_settings.pwd_context.hash("a1234567"),
        name="Root User",
        email=fake.email(),
        roles=[root_role],
    )
    session.add(root_user)
    session.flush()
    return root_user.id


async def init_tenant(session: Session):
    permissions = session.scalars(select(Permission)).all()

    admin_role = Role(
        name=fake.user_name(),
        permissions=permissions,
        document_links=[RoleDocument(documet_type=document.type) for document in documents],
    )

    admin_user = User(
        account=fake.user_name(),
        password=security_settings.pwd_context.hash("a1234567"),
        name=fake.name(),
        email=fake.email(),
        roles=[admin_role],
    )

    company = Tenant(name=fake.company(), users=[admin_user])
    session.add(company)
    session.flush()

    session.info["user_id"] = admin_user.id
    await init_fake_data(user=admin_user, role=admin_role, session=session)


async def init_fake_data(user: User, role: Role, session: Session):
    await init_plants(user=user, role=role, session=session)
    await init_roles(role=role, session=session)

    session.refresh(user)
    session.add_all(
        [
            User(
                account=fake.user_name(),
                password=security_settings.pwd_context.hash("a1234567"),
                name=fake.name(),
                email=fake.email(),
                roles=user.role_children,
                tenant_id=user.tenant_id,
            )
            for _ in range(3)
        ]
    )

    session.flush()


async def init_plants(user: User, role: Role, session: Session):
    electric_types = session.scalars(select(ElectricType)).all()

    session.add_all(
        [
            Plant(
                plant_uid=fake.uuid4(),
                name=fake.company(),
                country=fake.country(),
                state=fake.state(),
                city=fake.city(),
                address=fake.address(),
                longitude=fake.longitude(),
                latitude=fake.latitude(),
                electric_id=random.choice(electric_types).id,
                tenant_id=user.tenant_id,
                scadas=[
                    Scada(
                        name=fake.company(),
                        active=fake.boolean(),
                        json_setting=fake.json(),
                        page=fake.uri_page(),
                        path=fake.uri_path(),
                    )
                    for _ in range(3)
                ],
            )
            for _ in range(5)
        ]
    )

    session.flush()

    plants = session.scalars(select(Plant)).all()
    for plant in plants:
        role.plants.append(plant)
        for scada in plant.scadas:
            role.scada_links.append(
                RoleScada(
                    local=ScadaPermission.READWRITE,
                    remote=ScadaPermission.READWRITE,
                    scada_id=scada.id,
                )
            )


async def init_roles(role: Role, session: Session):
    session.add_all(
        [
            Role(
                name=name,
                permissions=role.permissions,
                plants=role.plants,
                document_links=[
                    RoleDocument(documet_type=document_link.documet_type)
                    for document_link in role.document_links
                ],
                scada_links=[
                    RoleScada(
                        local=ScadaPermission.READWRITE,
                        remote=ScadaPermission.READWRITE,
                        scada_id=scada.id,
                    )
                    for plant in role.plants
                    for scada in plant.scadas
                ],
            )
            for name in [fake.unique.job() for _ in range(5)]
        ]
    )

    session.flush()


async def link_all_plants_to_root_role(session: Session):
    root_user = session.scalar(select(User).where(User.account == "root"))

    session.info["user_id"] = root_user.id

    root_role = session.scalars(select(Role).where(Role.name == "root")).first()

    plants = session.scalars(select(Plant)).all()

    for plant in plants:
        root_role.plants.append(plant)


async def main():
    confirm = click.confirm("Are you sure to reset the database?")
    if not confirm:
        return
    


    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    with RedisManager() as redis_manager:
        redis_manager.flushdb()

    with Session(expire_on_commit=False, bind=engine) as session:
        root_user_id = await init_platform(session=session)
        for _ in range(3):
            session.info["user_id"] = root_user_id
            await init_tenant(session=session)
        await link_all_plants_to_root_role(session=session)

        session.commit()


if __name__ == "__main__":
    asyncio.run(main())
