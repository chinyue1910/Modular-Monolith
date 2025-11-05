import asyncio
from uuid import UUID

import click
from faker import Faker
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from src.config import redis_settings
from src.modules.authentication.infrastructure.providers import PwdlibPasswordProvider, TotpProvider
from src.modules.shared.infrastructure.providers import RedisCacheProvider
from src.seedwork.domain.registries import PermissionRegistry
from src.seedwork.infrastructure.database import Base, engine, get_session
from src.seedwork.infrastructure.logging import logger
from src.modules.authentication.infrastructure.database import AuthenticationBase
from src.modules.identity.infrastructure.database import IdentityBase
from src.modules.iot_infra.infrastructure.database import IotInfraBase
from src.modules.third_party.infrastructure.database import ThirdPartyBase

fake = Faker()
password_provider = PwdlibPasswordProvider()
redis_provider = RedisCacheProvider(
    host=redis_settings.REDIS_ADDRESS,
    port=redis_settings.REDIS_PORT,
    db=redis_settings.REDIS_DB,
)
otp_provider = TotpProvider()


async def init_scada_modules(session: Session):
    from src.modules.iot_infra.infrastructure.models import ScadaModule as ScadaModule
    from src.modules.iot_infra.infrastructure.models import (
        ScadaModuleItem as ScadaModuleItem,
    )

    logger.info("Initializing scada modules...")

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


async def init_platform(session: Session) -> UUID:
    from src.modules.identity.infrastructure.models import Role as Role
    from src.modules.identity.infrastructure.models import RolePermission as RolePermission
    from src.modules.identity.infrastructure.models import User as User

    await init_scada_modules(session=session)

    logger.info("Initializing platform with root user...")

    root_role = Role(
        name="root",
        permissions=[
            RolePermission(name=permission.en_name)
            for permission in PermissionRegistry.get_all_permissions()
        ],
    )

    root_user = User(
        account="root",
        password=password_provider.hash_password("a1234567"),
        name="Root User",
        email=fake.email(),
        two_factor=otp_provider.create_secret(),
        roles=[root_role],
    )
    session.add(root_user)
    session.flush()
    return root_user.id


async def init_admin(session: Session):
    from src.modules.identity.infrastructure.models import Role as Role
    from src.modules.identity.infrastructure.models import RolePermission as RolePermission
    from src.modules.identity.infrastructure.models import User as User

    logger.info("Initializing admin user...")

    admin_role = Role(
        name=fake.user_name(),
        permissions=[
            RolePermission(name=permission.en_name)
            for permission in PermissionRegistry.get_all_permissions()
        ],
    )

    admin_user = User(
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

    await init_fake_data(user_id=admin_user.id, role_id=admin_role.id, session=session)


async def init_fake_data(user_id: UUID, role_id: UUID, session: Session):
    from src.modules.identity.infrastructure.models import Role as Role
    from src.modules.identity.infrastructure.models import User as User

    user = session.get(User, user_id)
    role = session.get(Role, role_id)
    if not user or not role:
        raise Exception("User or Role not found")

    await init_plants(role_id=role.id, session=session)
    await init_roles(role_id=role.id, session=session)

    session.refresh(user)
    session.add_all(
        [
            User(
                account=fake.user_name(),
                password=password_provider.hash_password("a1234567"),
                name=fake.name(),
                email=fake.email(),
                roles=user.role_children,
            )
            for _ in range(3)
        ]
    )

    session.flush()


async def init_plants(role_id: UUID, session: Session):
    from src.modules.iot_infra.infrastructure.models import Plant as Plant
    from src.modules.iot_infra.infrastructure.models import Scada as Scada
    from src.modules.iot_infra.infrastructure.models import Role as Role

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

    role = session.get(Role, role_id)
    if not role:
        raise Exception("Role not found")

    plants = session.scalars(select(Plant)).all()
    for plant in plants:
        role.plants.append(plant)
        for scada in plant.scadas:
            role.scadas.append(scada)


async def init_roles(role_id: UUID, session: Session):
    from src.modules.identity.infrastructure.models import Role as Role

    role = session.get(Role, role_id)
    if not role:
        raise Exception("Role not found")

    session.add_all(
        [
            Role(
                name=name,
                permissions=role.permission_links,
                plants=role.plants,
                scadas=role.scadas,
            )
            for name in [fake.unique.job() for _ in range(5)]
        ]
    )

    session.flush()


async def link_all_plants_to_root_role(session: Session):
    from src.modules.identity.infrastructure.models import Role as Role
    from src.modules.identity.infrastructure.models import User as User
    from src.modules.identity.infrastructure.models import Plant as Plant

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


async def main():
    confirm = click.confirm("Are you sure to reset the database?")
    if not confirm:
        return

    with engine.begin() as conn:
        from src.modules.authentication.infrastructure.models import (
            Role as AuthenticationRole,
            User as AuthenticationUser,
            RolePermission as AuthenticationRolePermission,
            UserRole as AuthenticationUserRole,
        )
        from src.modules.identity.infrastructure.models import (
            Plant as IdentityPlant,
            Role as IdentityRole,
            RolePermission as IdentityRolePermission,
            User as IdentityUser,
            UserRole as IdentityUserRole,
            Scada as IdentityScada,
            RolePlant as IdentityRolePlant,
            RoleScada as IdentityRoleScada,
        )
        from src.modules.iot_infra.infrastructure.models import (
            Gateway as IotInfraGateway,
            Node as IotInfraNode,
            Plant as IotInfraPlant,
            Scada as IotInfraScada,
            ScadaModule as IotInfraScadaModule,
            ScadaModuleItem as IotInfraScadaModuleItem,
            Tag as IotInfraTag,
            NodeTag as IotInfraNodeTag,
            Role as IotInfraRole,
            RolePlant as IotInfraRolePlant,
            RoleScada as IotInfraRoleScada,
            RolePermission as IotInfraRolePermission,
            User as IotInfraUser,
            UserRole as IotInfraUserRole,
        )
        from src.modules.third_party.infrastructure.models import (
            LineAccount as ThirdPartyLineAccount,
            LineBot as ThirdPartyLineBot,
            LineBotAccount as ThirdPartyLineBotAccount,
            Plant as ThirdPartyPlant,
            PlantLineBot as ThirdPartyPlantLineBot,
            RichMenu as ThirdPartyRichMenu,
            Role as ThirdPartyRole,
            RolePlant as ThirdPartyRolePlant,
            User as ThirdPartyUser,
            UserRole as ThirdPartyUserRole,
        )

        conn.execute(text("DROP SCHEMA IF EXISTS authentication CASCADE;"))
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS authentication;"))
        AuthenticationBase.metadata.create_all(conn)
        conn.execute(text("DROP SCHEMA IF EXISTS identity CASCADE;"))
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS identity;"))
        IdentityBase.metadata.create_all(conn)
        conn.execute(text("DROP SCHEMA IF EXISTS iot_infra CASCADE;"))
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS iot_infra;"))
        IotInfraBase.metadata.create_all(conn)
        conn.execute(text("DROP SCHEMA IF EXISTS third_party CASCADE;"))
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS third_party;"))
        ThirdPartyBase.metadata.create_all(conn)

    redis_provider.flushall()

    # with next(get_session()) as session:
    #     root_user_id = await init_platform(session=session)
    #     for _ in range(3):
    #         session.info["user_id"] = root_user_id
    #         await init_admin(session=session)
    #     await link_all_plants_to_root_role(session=session)

    #     session.commit()


if __name__ == "__main__":
    asyncio.run(main())
