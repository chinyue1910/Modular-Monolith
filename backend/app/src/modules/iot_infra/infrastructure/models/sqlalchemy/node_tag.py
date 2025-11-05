from uuid import UUID

from sqlalchemy import ForeignKey, PrimaryKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.seedwork.infrastructure.database import Base


class NodeTag(Base):
    node_id: Mapped[UUID] = mapped_column(ForeignKey("nodes.id", ondelete="CASCADE"))
    tag_id: Mapped[UUID] = mapped_column(ForeignKey("tags.id", ondelete="CASCADE"))

    __local_table_args__ = (PrimaryKeyConstraint("node_id", "tag_id", name="uq_node_tag"),)
