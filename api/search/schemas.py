from pydantic import BaseModel, Field
from typing import List

class SearchResult(BaseModel):
    source: str = Field(default=None, description="source name. e.g. github, ado")
    content: str = Field(default=None, description="Search result text content.")
    web_url: str = Field(default=None, description="Original web url of the artefact.")


class SearchRequest(BaseModel):
    query: str = Field(default=None, description="query to search. Try to keep it short and have keywords")
    source: str | None = Field(
        default=None,
        description="An optional source to search in. Supported sources: github, ado. Leave empty to search in all sources",
    )

class SearchResults(BaseModel):
    results: List[SearchResult] | None = Field(
        default=None, description="Search Results"
    )
