from typing import Any
from uuid import UUID
from pydantic import BaseModel, Field


class ChatRequest(BaseModel): message: str = Field(min_length=1, max_length=4000)
class QueryRequest(BaseModel): sql: str = Field(min_length=1, max_length=10000)
class PinRequest(BaseModel): title: str = Field(min_length=1, max_length=200); sql: str; chart_spec: dict[str, Any]; position: int = Field(ge=0)
class ReorderRequest(BaseModel): ids: list[UUID]
class ErrorBody(BaseModel): code: str; message: str; details: dict[str, Any] = {}
class ErrorEnvelope(BaseModel): error: ErrorBody; trace_id: str
