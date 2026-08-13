from backend.plugins.registry import PluginRegistry
from backend.agent.orchestrator import Agent
from backend.agent.provider import LLMProvider


class FifthPluginProvider(LLMProvider):
    async def plan(self, request, tools, prior):
        return [{"name": "word_summary", "arguments": {"text": request}}]


def test_required_plugins_discover_without_central_registration() -> None:
    discovered = PluginRegistry(); discovered.discover()
    assert {"query", "chart", "excel", "powerpoint", "word_summary"} <= discovered.names


async def test_independently_added_fifth_plugin_is_discovered_and_executed() -> None:
    discovered = PluginRegistry(); discovered.discover()
    agent = Agent(discovered, FifthPluginProvider())
    events = [event async for event in agent.run("one two three")]
    assert any(event.get("plugin") == "word_summary" and event.get("ok") for event in events)
