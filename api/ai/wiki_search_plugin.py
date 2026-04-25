from semantic_kernel.functions import kernel_function
from typing import Annotated
from search.search_service import SearchService


class WikiSearchPlugin:
    def __init__(self):
        self.search_service = SearchService()

    @kernel_function(
        description="Performs a search through Wiki in ADO (Azure DevOps) repos and Github repos. "
        "AI agents must make use of this tool to search for project specific wiki contents, setting up code"
    )
    async def wiki_search(
        self,
        query: Annotated[
            str,
            "User question. Better to have key words comma separated for best results. "
            "e.g. Azure Storage account, terraform, Best practices",
        ],
    ) -> Annotated[list[str], "Wiki Search results from Github and ADO(Azure DevOps)."]:
        return await self.search_service.search_wiki(query=query, source=None)
