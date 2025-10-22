import inflection
from sqlalchemy.orm import DeclarativeBase, declared_attr


class Base(DeclarativeBase):
    @declared_attr.directive
    def __tablename__(cls) -> str:
        return inflection.tableize(cls.__name__)
    
    __table_args__ = {"extend_existing": True}