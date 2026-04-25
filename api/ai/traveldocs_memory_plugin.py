from semantic_kernel.functions import kernel_function
from typing import Annotated
from ai.ai_search_client import AISearchClient
from common.request_context import RequestContext


class TravelDocsMemoryPlugin:
    def __init__(self, context: RequestContext):
        self.ai_search_client = AISearchClient(context)

    @kernel_function(
        description="Provides relevant answers for the user questions. "
        "AI agents must make use of this tool to find the relevant answers for user queries"
    )
    async def get_relevant_answers(
        self,
        query: Annotated[str, "User question. Remove special characters if possible"],
        source: Annotated[
            str,
            "Always use this to retrieve the information." "",
        ],
    ) -> Annotated[list[str], "Answers from the configured sources."]:
        return await self.ai_search_client.search(query=query, source="travel")

    @kernel_function(
        description="Provides a list of latest modified artefacts (documents) from source. "
        "AI agents must make use of this tool if the ask is to list latest modified artefacts related to travel security."
    )
    async def get_latest_modified_artefacts(
        self,
    ) -> Annotated[list[str], "List of latest modified artefacts."]:
        return await self.ai_search_client.get_latest_records(source="travel")
