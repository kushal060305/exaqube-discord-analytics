from typing import Any, Literal
from pydantic import BaseModel, Field
from backend.plugins.base import Plugin, PluginContext, PluginResult


class ChartInput(BaseModel):
    result_set: dict[str, Any]
    chart_type: Literal["line", "bar", "distribution", "top_n"] = "bar"
    title: str = Field(max_length=200)
    x: str
    y: str


class ChartPlugin(Plugin):
    name = "chart"
    description = "Convert a query result_set into a portable frontend chart specification that can be pinned."
    input_model = ChartInput
    accepts_prior = {"result_set": "$result"}

    async def execute(self, context: PluginContext, arguments: ChartInput):
        rows = arguments.result_set.get("rows", [])
        if not rows:
            yield {"result": PluginResult(ok=False, error={"code": "EMPTY_RESULT", "message": "Cannot chart an empty result set"})}
            return
        if arguments.x not in rows[0] or arguments.y not in rows[0]:
            yield {"result": PluginResult(ok=False, error={"code": "INVALID_COLUMNS", "message": "Chart fields are not in the result set"})}
            return
        spec = {"type": arguments.chart_type, "title": arguments.title, "x": arguments.x, "y": arguments.y, "data": rows, "query_sql": arguments.result_set.get("sql", "")}
        yield {"event": "tool_progress", "message": "Creating responsive chart specification"}
        yield {"result": PluginResult(ok=True, data={"kind": "chart_spec", "spec": spec})}


PLUGIN = ChartPlugin
