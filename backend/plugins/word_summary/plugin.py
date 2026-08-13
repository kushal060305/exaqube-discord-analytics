from pydantic import BaseModel, Field
from backend.plugins.base import Plugin, PluginContext, PluginResult


class WordSummaryInput(BaseModel):
    text: str = Field(min_length=1, max_length=10_000)


class WordSummaryPlugin(Plugin):
    name = "word_summary"
    description = "Count words in supplied text; example independently added fifth plugin."
    input_model = WordSummaryInput

    async def execute(self, context: PluginContext, arguments: WordSummaryInput):
        yield {"result": PluginResult(ok=True, data={"word_count": len(arguments.text.split())})}


PLUGIN = WordSummaryPlugin
