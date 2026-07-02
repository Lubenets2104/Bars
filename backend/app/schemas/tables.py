from pydantic import BaseModel
from typing import Any


class TableDescription(BaseModel):
    table: str
    purpose: str


class MvpSchemaResponse(BaseModel):
    storage: str
    tables: list[TableDescription]
    roles: list[dict[str, Any]]
    departments: list[dict[str, Any]]
