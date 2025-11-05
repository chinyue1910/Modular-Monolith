import asyncio

import click
import random
from datetime import date, time, datetime
from faker import Faker
from sqlalchemy import select
from sqlalchemy.orm import Session
from src.seedwork.infrastructure.database import engine, Base, get_session
from src.modules.shared.infrastructure.providers import RedisCacheProvider
from src.config import redis_settings
from src.modules.iot_infra.infrastructure.models import ScadaModule, ScadaModuleItem

fake = Faker()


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
    await init_scada_modules(session=session)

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
    redis_provider = RedisCacheProvider(
        host=redis_settings.REDIS_ADDRESS,
        port=redis_settings.REDIS_PORT,
        db=redis_settings.REDIS_DB,
    )
    redis_provider.flushall()

    with next(get_session()) as session:
        root_user_id = await init_platform(session=session)
        for _ in range(3):
            session.info["user_id"] = root_user_id
            await init_tenant(session=session)
        await link_all_plants_to_root_role(session=session)

        session.commit()


if __name__ == "__main__":
    asyncio.run(main())
