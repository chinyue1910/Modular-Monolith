import asyncio
from uuid import UUID

import click
from faker import Faker
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from src.seedwork.domain.value_objects import GenericUUID
from src.config import redis_settings
from src.modules.authentication.infrastructure.providers import PwdlibPasswordProvider, TotpProvider
from src.modules.identity.infrastructure.models import (
    Role,
    RolePermission,
    RolePlant,
    RoleScada,
    User,
    UserRole,
)
from src.modules.iot_infra.infrastructure.models import (
    Gateway,
    Node,
    Plant,
    Scada,
    ScadaModule,
    ScadaModuleItem,
    SensorTag,
    TimeSeries
)
from src.modules.shared.infrastructure.providers import RedisCacheProvider
from src.modules.third_party.infrastructure.models import (
    LineAccount,
    LineBot,
    LineBotAccount,
    PlantLineBot,
    RichMenu,
)
from src.modules.time_of_use.infrastructure.models import TimeOfUse
from src.seedwork.domain.registries import PermissionRegistry, DeviceTypeRegistry
from src.seedwork.infrastructure.database import Base, engine, get_session

fake = Faker()
password_provider = PwdlibPasswordProvider()
redis_provider = RedisCacheProvider(
    host=redis_settings.REDIS_ADDRESS,
    port=redis_settings.REDIS_PORT,
    db=redis_settings.REDIS_DB,
)
otp_provider = TotpProvider()


async def init_scada_modules(session: Session):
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


async def init_platform(session: Session) -> UUID:
    await init_scada_modules(session=session)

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
    return root_user.id


async def init_admin(session: Session):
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

    await init_fake_data(user=admin_user, role=admin_role, session=session)


async def init_fake_data(user: User, role: Role, session: Session):
    await init_plants(role=role, session=session)
    await init_roles(role=role, session=session)

    session.refresh(user)
    session.add_all(
        [
            User(
                id=GenericUUID.next_id(),
                account=fake.user_name(),
                password=password_provider.hash_password("a1234567"),
                name=fake.name(),
                email=fake.email(),
                two_factor=otp_provider.create_secret(),
                roles=user.role_children,
            )
            for _ in range(3)
        ]
    )

    session.flush()


async def init_devices(plants: list[Plant], session: Session):
    session.add_all(
        [
            Node(
                id=GenericUUID.next_id(),
                name=fake.name(),
                device_type=device_category.en_name,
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


async def init_group_nodes(plants: list[Plant], session: Session):
    with session.no_autoflush:
        session.add_all(
            [
                Node(
                    id=GenericUUID.next_id(),
                    name=fake.unique.word(),
                    plant_id=plant.id,
                    children=[node for node in plant.nodes if node.is_device],
                )
                for plant in plants
                for _ in range(5)
            ]
        )

    session.flush()


async def init_plants(role: Role, session: Session):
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
                    client_id=fake.uuid4(),
                    ip=fake.ipv4_public(),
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

    await init_devices(plants=plants, session=session)
    await init_group_nodes(plants=plants, session=session)


async def init_roles(role: Role, session: Session):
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


async def link_all_to_root_role(session: Session):
    root_user = session.scalar(select(User).where(User.account == "root"))
    if not root_user:
        raise Exception("Root user not found")

    session.info["user_id"] = root_user.id

    root_role = session.scalars(select(Role).where(Role.name == "root")).first()
    if not root_role:
        raise Exception("Root role not found")

    plants = session.scalars(select(Plant)).all()

    for plant in plants:
        root_role.plants.append(plant)
        for scada in plant.scadas:
            root_role.scadas.append(scada)


async def main():
    confirm = click.confirm("Are you sure to reset the database?")
    if not confirm:
        return

    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE;"))
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS public;"))
        Base.metadata.create_all(conn)

    redis_provider.flushall()

    with next(get_session()) as session:
        root_user_id = await init_platform(session=session)
        for _ in range(3):
            session.info["user_id"] = root_user_id
            await init_admin(session=session)
        await link_all_to_root_role(session=session)

        session.commit()


if __name__ == "__main__":
    asyncio.run(main())
