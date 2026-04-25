from httpx import AsyncClient
from dataclasses import dataclass


@dataclass
class RequestContext:
    user_id: str | None
    llm_http_client: AsyncClient
    eam_http_client: AsyncClient
    user_access_token: str | None

