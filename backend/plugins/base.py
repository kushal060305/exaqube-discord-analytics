from __future__ import annotations
from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from typing import Any, ClassVar
from pydantic import BaseModel, Field


class PluginError(BaseModel):
    code: str
    message: str
    retryable: bool = False
    details: dict[str, Any] = Field(default_factory=dict)


class PluginResult(BaseModel):
    ok: bool
    data: dict[str, Any] = Field(default_factory=dict)
    error: PluginError | None = None


class PluginContext(BaseModel):
    trace_id: str
    prior_results: dict[str, PluginResult] = Field(default_factory=dict)


class Plugin(ABC):
    """Self-contained capability. Only subclass and place in backend/plugins/<name>/plugin.py."""
    name: ClassVar[str]
    description: ClassVar[str]
    input_model: ClassVar[type[BaseModel]]
    output_model: ClassVar[type[BaseModel] | None] = None
    # Maps an argument field to a key in a prior PluginResult. This keeps chaining
    # declarative; agent core never needs to know individual plugin argument names.
    accepts_prior: ClassVar[dict[str, str]] = {}

    @classmethod
    def tool_definition(cls) -> dict[str, Any]:
        return {"name": cls.name, "description": cls.description, "parameters": cls.input_model.model_json_schema()}

    @abstractmethod
    async def execute(self, context: PluginContext, arguments: BaseModel) -> AsyncIterator[dict[str, Any]]:
        """Yield safe operational progress dictionaries; final item must contain `result`."""
        yield {}
