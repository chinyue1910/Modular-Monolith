import asyncio
from datetime import date, datetime, timedelta

import click
from faker import Faker
from sqlalchemy import insert, select, text
from sqlalchemy.orm import Session
from src.config import redis_settings
from src.modules.alarm.infrastructure.models import (
    AlarmNotification,  # type: ignore  # noqa: F401
    AlertRecord,  # type: ignore  # noqa: F401
    AlertRule,  # type: ignore  # noqa: F401
    Condition,  # type: ignore  # noqa: F401
    ObservedValue,  # type: ignore  # noqa: F401
)
from src.modules.document.infrastructure.models import Document  # type: ignore  # noqa: F401
from src.modules.ems.infrastructure.models import (
    ContractedDemand,  # type: ignore  # noqa: F401
    Tariff,
    TimeOfUse,
)
from src.modules.identity.infrastructure.models import (
    Role,
    RolePermission,
    RolePlant,  # type: ignore  # noqa: F401
    RoleScada,  # type: ignore  # noqa: F401
    User,
    UserRole,  # type: ignore  # noqa: F401
)
from src.modules.iot_infra.infrastructure.models import (
    Device,
    EmissionFactor,  # type: ignore  # noqa: F401
    Gateway,
    Node,
    Plant,
    Scada,
    ScadaModule,
    ScadaModuleItem,
    SensorTag,
    TimeSeries,
)
from src.modules.notification.infrastructure.models import (
    LineAccount,  # type: ignore  # noqa: F401
    LineBot,  # type: ignore  # noqa: F401
    LineBotAccount,  # type: ignore  # noqa: F401
    PlantLineBot,  # type: ignore  # noqa: F401
    RichMenu,  # type: ignore  # noqa: F401
)
from src.modules.shared.infrastructure.providers import (
    PwdlibPasswordProvider,
    RedisCacheProvider,
    TotpProvider,
)
from src.modules.work_order.infrastructure.models import (
    MaintenanceRule,  # type: ignore  # noqa: F401
    MaintenanceRuleException,  # type: ignore  # noqa: F401
    WorkOrder,  # type: ignore  # noqa: F401
    WorkOrderNotification,  # type: ignore  # noqa: F401
    WorkOrderPicture,  # type: ignore  # noqa: F401
)
from src.seedwork.domain.registries import DeviceTypeRegistry, PermissionRegistry
from src.seedwork.domain.value_objects import DeviceTypeEnum, GenericUUID
from src.seedwork.infrastructure.database import Base, engine

fake = Faker()
password_provider = PwdlibPasswordProvider()
redis_provider = RedisCacheProvider(
    host=redis_settings.REDIS_ADDRESS,
    port=redis_settings.REDIS_PORT,
    db=redis_settings.REDIS_DB,
)
otp_provider = TotpProvider()


async def _init_time_of_use(session: Session):
    session.add(
        TimeOfUse(
            id=GenericUUID.next_id(),
            version="v1.0",
            currency="TWD",
            start_date=date(2025, 10, 1),
            summer_start="05-16",
            summer_end="10-15",
            tariffs=[
                Tariff(
                    id=GenericUUID.next_id(),
                    name="特高壓供電電力電價 二段式時間電價",
                    config={
                        "time_range": {
                            "summer": {
                                "weekday": {
                                    "peak": [{"start": "09:00", "end": "24:00"}],
                                    "shoulder": [],
                                    "off_peak": [{"start": "00:00", "end": "09:00"}],
                                },
                                "saturday": {
                                    "peak": [],
                                    "shoulder": [{"start": "09:00", "end": "24:00"}],
                                    "off_peak": [{"start": "00:00", "end": "09:00"}],
                                },
                            },
                            "non_summer": {
                                "weekday": {
                                    "peak": [
                                        {"start": "06:00", "end": "11:00"},
                                        {"start": "14:00", "end": "24:00"},
                                    ],
                                    "off_peak": [
                                        {"start": "00:00", "end": "06:00"},
                                        {"start": "11:00", "end": "14:00"},
                                    ],
                                },
                                "saturday": {
                                    "shoulder": [
                                        {"start": "06:00", "end": "11:00"},
                                        {"start": "14:00", "end": "24:00"},
                                    ],
                                    "off_peak": [
                                        {"start": "00:00", "end": "06:00"},
                                        {"start": "11:00", "end": "14:00"},
                                    ],
                                },
                            },
                        },
                        "energy_rate": {
                            "summer": {
                                "weekday": {"peak": 6.17, "shoulder": 0, "off_peak": 2.55},
                                "saturday": {"peak": 0, "shoulder": 2.73, "off_peak": 2.55},
                            },
                            "non_summer": {
                                "weekday": {"peak": 6.37, "shoulder": 2.54, "off_peak": 2.46},
                                "saturday": {"peak": 0, "shoulder": 2.54, "off_peak": 2.46},
                            },
                        },
                        "demand_rate": {
                            "summer": {"contract": 217.3},
                            "non_summer": {"contract": 160.7},
                        },
                    },
                ),
                Tariff(
                    id=GenericUUID.next_id(),
                    name="特高壓供電電力電價 三段式時間電價",
                    config={
                        "time_range": {
                            "summer": {
                                "weekday": {
                                    "peak": [{"start": "16:00", "end": "22:00"}],
                                    "shoulder": [
                                        {"start": "09:00", "end": "16:00"},
                                        {"start": "22:00", "end": "24:00"},
                                    ],
                                    "off_peak": [{"start": "00:00", "end": "09:00"}],
                                },
                                "saturday": {
                                    "peak": [],
                                    "shoulder": [{"start": "09:00", "end": "24:00"}],
                                    "off_peak": [{"start": "00:00", "end": "09:00"}],
                                },
                            },
                            "non_summer": {
                                "weekday": {
                                    "peak": [],
                                    "shoulder": [
                                        {"start": "06:00", "end": "11:00"},
                                        {"start": "14:00", "end": "24:00"},
                                    ],
                                    "off_peak": [
                                        {"start": "00:00", "end": "06:00"},
                                        {"start": "11:00", "end": "14:00"},
                                    ],
                                },
                                "saturday": {
                                    "peak": [],
                                    "shoulder": [
                                        {"start": "06:00", "end": "11:00"},
                                        {"start": "14:00", "end": "24:00"},
                                    ],
                                    "off_peak": [
                                        {"start": "00:00", "end": "06:00"},
                                        {"start": "11:00", "end": "14:00"},
                                    ],
                                },
                            },
                        },
                        "energy_rate": {
                            "summer": {
                                "weekday": {"peak": 8.69, "shoulder": 5.38, "off_peak": 2.4},
                                "saturday": {"peak": 0, "shoulder": 2.5, "off_peak": 2.4},
                            },
                            "non_summer": {
                                "weekday": {"peak": 0, "shoulder": 5.03, "off_peak": 2.18},
                                "saturday": {"peak": 0, "shoulder": 2.31, "off_peak": 2.18},
                            },
                        },
                        "demand_rate": {
                            "summer": {"contract": 217.30},
                            "non_summer": {"contract": 160.70},
                        },
                    },
                ),
                Tariff(
                    id=GenericUUID.next_id(),
                    name="標準用電時間電價 二段式時間電價",
                    config={
                        "basic_fee": {"single": 129.10, "three": 262.50},
                        "time_range": {
                            "summer": {
                                "weekday": {
                                    "peak": [{"start": "09:00", "end": "24:00"}],
                                    "shoulder": [],
                                    "off_peak": [{"start": "00:00", "end": "09:00"}],
                                },
                                "saturday": {
                                    "peak": [],
                                    "shoulder": [{"start": "09:00", "end": "24:00"}],
                                    "off_peak": [{"start": "00:00", "end": "09:00"}],
                                },
                            },
                            "non_summer": {
                                "weekday": {
                                    "peak": [
                                        {"start": "06:00", "end": "11:00"},
                                        {"start": "14:00", "end": "24:00"},
                                    ],
                                    "off_peak": [
                                        {"start": "00:00", "end": "06:00"},
                                        {"start": "11:00", "end": "14:00"},
                                    ],
                                },
                                "saturday": {
                                    "shoulder": [
                                        {"start": "06:00", "end": "11:00"},
                                        {"start": "14:00", "end": "24:00"},
                                    ],
                                    "off_peak": [
                                        {"start": "00:00", "end": "06:00"},
                                        {"start": "11:00", "end": "14:00"},
                                    ],
                                },
                            },
                        },
                        "energy_rate": {
                            "summer": {
                                "weekday": {"peak": 5.54, "shoulder": 0, "off_peak": 2.27},
                                "saturday": {"peak": 0, "shoulder": 2.76, "off_peak": 2.27},
                            },
                            "non_summer": {
                                "weekday": {"peak": 5.39, "shoulder": 0, "off_peak": 2.15},
                                "saturday": {"peak": 0, "shoulder": 2.65, "off_peak": 2.15},
                            },
                        },
                        "demand_rate": {
                            "summer": {"contract": 236.2},
                            "non_summer": {"contract": 173.2},
                        },
                    },
                ),
                Tariff(
                    id=GenericUUID.next_id(),
                    name="標準用電時間電價 三段式時間電價",
                    config={
                        "basic_fee": {"single": 129.10, "three": 262.50},
                        "time_range": {
                            "summer": {
                                "weekday": {
                                    "peak": [{"start": "16:00", "end": "22:00"}],
                                    "shoulder": [
                                        {"start": "09:00", "end": "16:00"},
                                        {"start": "22:00", "end": "24:00"},
                                    ],
                                    "off_peak": [{"start": "00:00", "end": "09:00"}],
                                },
                                "saturday": {
                                    "peak": [],
                                    "shoulder": [{"start": "09:00", "end": "24:00"}],
                                    "off_peak": [{"start": "00:00", "end": "09:00"}],
                                },
                            },
                            "non_summer": {
                                "weekday": {
                                    "peak": [],
                                    "shoulder": [
                                        {"start": "06:00", "end": "11:00"},
                                        {"start": "14:00", "end": "24:00"},
                                    ],
                                    "off_peak": [
                                        {"start": "00:00", "end": "06:00"},
                                        {"start": "11:00", "end": "14:00"},
                                    ],
                                },
                                "saturday": {
                                    "peak": [],
                                    "shoulder": [
                                        {"start": "06:00", "end": "11:00"},
                                        {"start": "14:00", "end": "24:00"},
                                    ],
                                    "off_peak": [
                                        {"start": "00:00", "end": "06:00"},
                                        {"start": "11:00", "end": "14:00"},
                                    ],
                                },
                            },
                        },
                        "energy_rate": {
                            "summer": {
                                "weekday": {"peak": 8.12, "shoulder": 5.02, "off_peak": 2.23},
                                "saturday": {"peak": 0, "shoulder": 2.50, "off_peak": 2.23},
                            },
                            "non_summer": {
                                "weekday": {"peak": 0, "shoulder": 4.86, "off_peak": 2.12},
                                "saturday": {"peak": 0, "shoulder": 2.40, "off_peak": 2.12},
                            },
                        },
                        "demand_rate": {
                            "summer": {"contract": 236.20},
                            "non_summer": {"contract": 173.20},
                        },
                    },
                ),
            ],
        )
    )


async def _init_scada_modules(session: Session):
    session.add_all(
        [
            ScadaModule(
                id=GenericUUID.next_id(),
                module_en_name="sewage",
                module_zh_name="污水處理",
                scada_module_items=[
                    ScadaModuleItem(
                        id=GenericUUID.next_id(),
                        item_en_name="Pump",
                        item_zh_name="泵浦",
                        image_name="泵浦.png",
                    ),
                    ScadaModuleItem(
                        id=GenericUUID.next_id(),
                        item_en_name="Blower",
                        item_zh_name="鼓風機",
                        image_name="鼓風機.png",
                    ),
                    ScadaModuleItem(
                        id=GenericUUID.next_id(),
                        item_en_name="Mixer",
                        item_zh_name="攪拌機",
                        image_name="攪拌機.png",
                    ),
                    ScadaModuleItem(
                        id=GenericUUID.next_id(),
                        item_en_name="Aerator",
                        item_zh_name="曝氣機",
                        image_name="曝氣機.png",
                    ),
                    ScadaModuleItem(
                        id=GenericUUID.next_id(),
                        item_en_name="VFD",
                        item_zh_name="變頻器",
                        image_name="變頻器.png",
                    ),
                ],
            )
        ]
    )


async def init_platform(session: Session) -> None:
    await _init_time_of_use(session=session)
    await _init_scada_modules(session=session)

    root_role = Role(
        id=GenericUUID.next_id(),
        name="root",
        permission_links=[
            RolePermission(name=f"{permission.module_item.en_name}:{permission.en_name}")
            for permission in PermissionRegistry.get_all_permissions()
        ],
    )

    root_user = User(
        id=GenericUUID.next_id(),
        account="root",
        password=password_provider.hash_password("a1234567"),
        name="Root User",
        email=fake.email(),
        two_factor=otp_provider.create_secret(),
        verified_at=fake.date_time_this_decade(),
        roles=[root_role],
    )
    session.add(root_user)
    session.flush()
    session.info["user_id"] = root_user.id


async def _init_devices(plants: list[Plant], session: Session):
    session.add_all(
        [
            Device(
                id=GenericUUID.next_id(),
                name=fake.name(),
                device_type=DeviceTypeEnum(device_category.en_name),
                plant_id=plant.id,
                sensor_tags=[
                    SensorTag(
                        id=GenericUUID.next_id(),
                        name=fake.name(),
                        data_type=required_attribute,
                        topic=f"{plant.plant_uid}/{plant.plant_uid}{slaver_id}{str(modicom_id).zfill(3)}/{fake.word()}",
                        control=fake.boolean(),
                        gateway_id=plant.gateways[0].id,
                    )
                    for modicom_id, required_attribute in enumerate(
                        device_category.required_attributes.keys(), start=1
                    )
                ],
            )
            for plant in plants
            for slaver_id, device_category in enumerate(
                DeviceTypeRegistry.get_all_device_types(), start=1
            )
        ]
    )

    session.flush()


async def _init_group_nodes(plants: list[Plant], session: Session):
    with session.no_autoflush:
        session.add_all(
            [
                Node(
                    id=GenericUUID.next_id(),
                    name=fake.unique.word(),
                    plant_id=plant.id,
                    devices=[device for device in plant.devices],
                )
                for plant in plants
                for _ in range(5)
            ]
        )

    session.flush()


async def _init_plants(role: Role, session: Session):
    plants = [
        Plant(
            id=GenericUUID.next_id(),
            plant_uid=fake.unique.word().upper(),
            name=fake.company(),
            country=fake.country(),
            state=fake.state(),
            city=fake.city(),
            address=fake.address(),
            longitude=fake.longitude(),
            latitude=fake.latitude(),
            scadas=[
                Scada(
                    id=GenericUUID.next_id(),
                    name=fake.company(),
                    active=fake.boolean(),
                    json_setting=fake.json(),
                    page=fake.uri_page(),
                    path=fake.uri_path(),
                )
                for _ in range(3)
            ],
            gateways=[
                Gateway(
                    id=GenericUUID.next_id(),
                    name=fake.company(),
                    vendor=fake.company(),
                    client_id=fake.uuid4(),
                    connection_status_updated_at=fake.date_time(),
                )
            ],
        )
        for _ in range(5)
    ]
    session.add_all(plants)

    session.flush()

    for plant in plants:
        role.plants.append(plant)
        for scada in plant.scadas:
            role.scadas.append(scada)

    await _init_devices(plants=plants, session=session)
    await _init_group_nodes(plants=plants, session=session)


async def _init_roles(role: Role, session: Session):
    session.add_all(
        [
            Role(
                id=GenericUUID.next_id(),
                name=name,
                permission_links=[
                    RolePermission(name=permission_link.name)
                    for permission_link in role.permission_links
                ],
                plants=role.plants,
                scadas=role.scadas,
            )
            for name in [fake.unique.job() for _ in range(5)]
        ]
    )

    session.flush()


async def _link_all_to_root_role(session: Session):
    root_user = session.scalar(select(User).where(User.account == "root"))
    if not root_user:
        raise Exception("Root user not found")

    session.info["user_id"] = root_user.id

    if (root_role := session.scalars(select(Role).where(Role.name == "root")).first()) is None:
        raise Exception("Root role not found")

    plants = session.scalars(select(Plant)).all()

    for plant in plants:
        root_role.plants.append(plant)
        for scada in plant.scadas:
            root_role.scadas.append(scada)


async def init_tenant(session: Session) -> None:
    admin_role = Role(
        id=GenericUUID.next_id(),
        name=fake.user_name(),
        permission_links=[
            RolePermission(name=f"{permission.module_item.en_name}:{permission.en_name}")
            for permission in PermissionRegistry.get_all_permissions()
        ],
    )

    admin_user = User(
        id=GenericUUID.next_id(),
        account=fake.user_name(),
        password=password_provider.hash_password("a1234567"),
        name=fake.name(),
        email=fake.email(),
        two_factor=otp_provider.create_secret(),
        roles=[admin_role],
    )

    session.add(admin_user)
    session.flush()
    session.info["user_id"] = admin_user.id

    await _init_plants(role=admin_role, session=session)
    await _init_roles(role=admin_role, session=session)

    session.refresh(admin_user)
    session.add_all(
        [
            User(
                id=GenericUUID.next_id(),
                account=fake.user_name(),
                password=password_provider.hash_password("a1234567"),
                name=fake.name(),
                email=fake.email(),
                two_factor=otp_provider.create_secret(),
                roles=admin_user.role_children,
            )
            for _ in range(3)
        ]
    )

    session.flush()


async def init_time_series(session: Session):
    for sensor_tag in session.scalars(select(SensorTag)).all():
        for day in range(5):
            print(f"Init time series for sensor tag {sensor_tag.id} - day {day + 1}")
            stmt = insert(TimeSeries).values(
                [
                    {
                        "sensor_tag_id": sensor_tag.id,
                        "value": fake.pyfloat(left_digits=2, right_digits=2, positive=True),
                        "timestamp": datetime.now().replace(second=0, microsecond=0)
                        - timedelta(days=day, minutes=i),
                    }
                    for i in range(60 * 24 - 1)
                ]
            )
            _ = session.execute(stmt)
            session.commit()


async def main():
    confirm = click.confirm("Are you sure to reset the database?")
    if not confirm:
        return

    fake_confirm = click.confirm("Are you sure to reset the fake data?")

    with engine.begin() as conn:
        _ = conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE;"))
        _ = conn.execute(text("CREATE SCHEMA IF NOT EXISTS public;"))
        _ = conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector SCHEMA public;"))
        Base.metadata.create_all(conn)

    redis_provider.flushall()

    with Session(engine, expire_on_commit=False) as session:
        await init_platform(session=session)
        for _ in range(3):
            await init_tenant(session=session)
        await _link_all_to_root_role(session=session)
        session.commit()

        if fake_confirm:
            await init_time_series(session=session)


if __name__ == "__main__":
    asyncio.run(main())
