from semantic_kernel.functions import kernel_function
from typing import Annotated
from ai.ai_search_client import AISearchClient
from common.request_context import RequestContext
from configuration import DEFAULT_AI_SOURCES


class MemoryPlugin:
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
            "Specific source to retrieve the information from. If not sure pass as empty value or 'NA'"
            f"If a source is known, then specify one of {', '.join(DEFAULT_AI_SOURCES.split(';'))}, 'github', 'ado'",
        ],
    ) -> Annotated[list[str], "Answers from the configured sources."]:
        return await self.ai_search_client.search(query=query, source=source)

    @kernel_function(
        description="Provides a list of latest modified artefacts (documents) from source. "
        "AI agents must make use of this tool if the ask is to list latest modified artefacts/ documents/ articles."
    )
    async def get_latest_modified_artefacts(
        self,
        source: Annotated[
            str,
            "Specific source to get the list of modified artefacts/documents/articles from. If not sure pass as empty value or 'NA'"
            f"If a source is known, then specify one of {', '.join(DEFAULT_AI_SOURCES.split(';'))}. Only supports these sources for now.",
        ],
    ) -> Annotated[
        list[str], "List of latest modified artefacts."
    ]:
        return await self.ai_search_client.get_latest_records(source=source)
