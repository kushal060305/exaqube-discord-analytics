from __future__ import annotations
from collections.abc import AsyncIterator
from uuid import uuid4
from pydantic import ValidationError
from backend.agent.provider import LLMProvider, configured_provider
from backend.plugins.base import PluginContext, PluginResult
from backend.plugins.registry import PluginRegistry, registry


class Agent:
    def __init__(self, plugin_registry: PluginRegistry = registry, provider: LLMProvider | None = None) -> None:
        self.registry = plugin_registry; self.provider = provider or configured_provider()

    async def run(self, message: str) -> AsyncIterator[dict]:
        trace_id = str(uuid4()); yield {"event": "agent_started", "trace_id": trace_id}
        try:
            plan = await self.provider.plan(message, self.registry.definitions(), [])
        except Exception:
            yield {"event": "error", "code": "PROVIDER_FAILED", "message": "The language-model provider is unavailable"}; return
        if not plan:
            yield {"event": "final_response", "message": "I can't answer that from this dataset.", "results": {}}; return
        results: dict[str, PluginResult] = {}
        for call in plan:
            name = call.get("name")
            if name not in self.registry.names:
                yield {"event": "error", "code": "UNKNOWN_PLUGIN", "message": "Provider chose unavailable plugin"}; return
            plugin_type = self.registry.get(name); raw = dict(call.get("arguments", {})); source = raw.pop("from", None)
            if source:
                source_result = results.get(source)
                if source_result is None:
                    yield {"event": "error", "code": "MISSING_PRIOR_RESULT", "message": "Plan referenced an unavailable plugin result"}; return
                for argument, result_key in plugin_type.accepts_prior.items():
                    value = source_result.data if result_key == "$result" else source_result.data.get(result_key)
                    raw[argument] = [value] if argument.endswith("s") else value
            try: arguments = plugin_type.input_model.model_validate(raw)
            except ValidationError as exc:
                yield {"event": "error", "code": "INVALID_PLUGIN_ARGUMENTS", "message": "Provider produced invalid plugin arguments", "details": exc.errors()}; return
            yield {"event": "tool_selected", "plugin": name, "arguments": arguments.model_dump(exclude={"result_set", "result_sets"})}
            yield {"event": "tool_started", "plugin": name}
            async for update in plugin_type().execute(PluginContext(trace_id=trace_id, prior_results=results), arguments):
                result = update.pop("result", None)
                if result:
                    results[name] = result
                    yield {"event": "tool_completed", "plugin": name, "ok": result.ok, "data": result.data, "error": result.error.model_dump() if result.error else None}
                    if not result.ok: return
                    if result.data.get("kind") == "result_set":
                        yield {"event": "query_result", "plugin": name, "row_count": result.data.get("row_count", 0)}
                    if result.data.get("kind") == "artifact":
                        yield {"event": "artifact_completed", "plugin": name, "artifact_id": result.data.get("artifact_id")}
                else: yield {"plugin": name, **update}
        yield {"event": "final_response", "message": "Completed requested analytics workflow.", "results": {key: value.data for key, value in results.items()}}
