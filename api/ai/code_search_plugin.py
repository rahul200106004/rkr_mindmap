from semantic_kernel.functions import kernel_function
from typing import Annotated
from search.search_service import SearchService


class CodeSearchPlugin:
    def __init__(self):
        self.search_service = SearchService()

    @kernel_function(
        description="Performs a search through Code in ADO (Azure DevOps) repos and Github repos. "
        "AI agents must make use of this tool to search for code , reference implementation, infrastructure as code, golden templates"
    )
    async def code_search(
        self,
        query: Annotated[
            str,
            "User query for code search. Use explicit logical operators (AND, OR) to combine keywords for precision."
            "No commas."
            "Examples: Azure Storage account AND terraform OR Best practices"
        ],
    ) -> Annotated[list[str], "Code search results from Github and ADO(Azure DevOps)."]:
        return await self.search_service.search_code(query=query, source=None)
 