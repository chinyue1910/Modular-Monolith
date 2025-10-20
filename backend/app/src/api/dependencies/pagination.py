from typing import Annotated

from fastapi import Depends
from src.seedwork.application.queries import PaginationQuery


PaginationQueryDep = Annotated[PaginationQuery, Depends()]
