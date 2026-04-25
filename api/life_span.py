from contextlib import asynccontextmanager
import httpx
from dependencies import azure_auth_scheme
from fastapi import FastAPI
from typing import AsyncGenerator

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    # Load OpenID config on startup.
    app.llm_http_client = httpx.AsyncClient()
    app.eam_http_client = httpx.AsyncClient()
    await azure_auth_scheme.openid_config.load_config() 
    yield
    await app.llm_http_client.aclose()
    await app.eam_http_client.aclose()