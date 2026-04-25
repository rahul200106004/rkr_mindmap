from fastapi import APIRouter, Depends
from search.schemas import SearchRequest, SearchResults
from search.github_search import GithubSearch
from search.azure_ado_search import AzureADOSearch
from life_span import lifespan
from dependencies import azure_auth_scheme
from search.search_service import SearchService

router = APIRouter(lifespan=lifespan)

search_service = SearchService()


@router.get(
    "/github/search/md",
    tags=["search in md files"],
    response_model=SearchResults,
    dependencies=[Depends(azure_auth_scheme)],
)
async def github_search_md(query: str = None):
    if query is None:
        return JSONResponse(
            status_code=400,
            content=ErrorResponse(
                message="Invalid request. Request must contain valid query"
            ).model_dump_json(),
        )

    git_results = await search_service.search_github_md_files(query=query)
    return git_results


@router.get(
    "/github/search/repo",
    tags=["search in repo"],
    response_model=SearchResults,
    dependencies=[Depends(azure_auth_scheme)],
)
async def github_search_repo(query: str = None):
    if query is None:
        return JSONResponse(
            status_code=400,
            content=ErrorResponse(
                message="Invalid request. Request must contain valid query"
            ).model_dump_json(),
        )

    git_results = await search_service.search_github_repo(query=query)
    return git_results


@router.get(
    "/azure/search/wiki",
    tags=["search in wiki pages"],
    response_model=SearchResults,
    dependencies=[Depends(azure_auth_scheme)],
)
async def azure_search_wiki(query: str = None):
    if query is None:
        return JSONResponse(
            status_code=400,
            content=ErrorResponse(
                message="Invalid request. Request must contain valid query"
            ).model_dump_json(),
        )

    azure_results = await search_service.search_ado_wiki(query=query)
    return azure_results


@router.get(
    "/azure/search/repo",
    tags=["search in azure repositories"],
    response_model=SearchResults,
    dependencies=[Depends(azure_auth_scheme)],
)
async def azure_search_repo(query: str = None):
    if query is None:
        return JSONResponse(
            status_code=400,
            content=ErrorResponse(
                message="Invalid request. Request must contain valid query"
            ).model_dump_json(),
        )

    azure_results = await search_service.search_ado_repo(query=query)
    return azure_results


@router.post(
    "/search",
    tags=["Search in Azure DevOps and Github"],
    description="Searches Azure DevOps (ADO) Wiki and Code and Github MD files and Code for the given query. Pass the query in the 'query' parameter. "
    "You can also specify the source as 'ado' or 'github' to limit the search to a specific source.",
    response_model=SearchResults,
    dependencies=[Depends(azure_auth_scheme)],
)
async def search(request: SearchRequest):
    if request.query is None:
        return JSONResponse(
            status_code=400,
            content=ErrorResponse(
                message="Invalid request. Request must contain valid query"
            ).model_dump_json(),
        )

    return await search_service.search_all(request.source, request.source)
