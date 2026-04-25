import asyncio
from typing import List, Coroutine, Union, Any
from search.schemas import SearchResults
from search.github_search import GithubSearch
from search.azure_ado_search import AzureADOSearch


class SearchService:
    def __init__(self):
        self.git_search = GithubSearch()
        self.ado_search = AzureADOSearch()

    async def search_github_md_files(self, query: str) -> SearchResults:
        return await self.git_search.search_md_files(query=query)

    async def search_github_repo(self, query: str) -> SearchResults:
        return await self.git_search.search_repo(query=query)

    async def search_ado_wiki(self, query: str) -> SearchResults:
        return await self.ado_search.search_ado_wiki(query=query)

    async def search_ado_repo(self, query: str) -> SearchResults:
        return await self.ado_search.search_ado_repo(query=query)

    async def search_wiki(self, query: str, source: str | None) -> SearchResults:
        routines = []
        if source == "ado" or not source:
            routines.append(self.ado_search.search_ado_wiki(query))
        if source == "github" or not source:
            routines.append(self.git_search.search_md_files(query))
        return await self.search_internal(routines)

    async def search_code(self, query: str, source: str | None) -> SearchResults:
        routines = []
        if source == "ado" or not source:
            routines.append(self.ado_search.search_ado_repo(query))
        if source == "github" or not source:
            routines.append(self.git_search.search_repo(query))
        return await self.search_internal(routines)

    async def search_all(self, query: str, source: str | None) -> SearchResults:
        routines = []
        if source == "ado" or not source:
            routines.append(self.ado_search.search_ado_wiki(query))
            routines.append(self.ado_search.search_ado_repo(query))
        if source == "github" or not source:
            routines.append(self.git_search.search_md_files(query))
            routines.append(self.git_search.search_repo(query))
        return await self.search_internal(routines)

    async def search_internal(self, routines: list[Any]) -> SearchResults:
        tasks: List[Coroutine[None, None, SearchResults]] = []
        results: dict[str, Union[SearchResults, Exception]] = {}
        try:
            for routine in routines:
                tasks.append(routine)

            completed_tasks = await asyncio.gather(*tasks, return_exceptions=True)

            for task, method_name in zip(
                completed_tasks,
                [
                    "search_ado_repo",
                    "search_ado_wiki",
                    "search_md_files",
                    "search_repo",
                ],
            ):
                if isinstance(task, BaseException):
                    results[method_name] = Exception(str(task))
                else:
                    results[method_name] = task
        except Exception as e:
            results["error"] = Exception(str(e))
        final_results = SearchResults(results=[])
        for key, value in results.items():
            if isinstance(value, SearchResults):
                final_results.results.extend(value.results)

        return final_results
