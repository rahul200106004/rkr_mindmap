import pytest
from life_span import lifespan
from fastapi import FastAPI
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
@patch("life_span.httpx.AsyncClient")
@patch("life_span.azure_auth_scheme")
async def test_lifespan(mock_azure_auth_scheme, mock_async_client):
    app = FastAPI()
    mock_azure_auth_scheme.openid_config.load_config = AsyncMock()
    mock_async_client.return_value.aclose = AsyncMock()

    async with lifespan(app):
        # During lifespan, llm_http_client should be set
        assert hasattr(app, "llm_http_client")
        mock_azure_auth_scheme.openid_config.load_config.assert_awaited()

    # After lifespan, aclose should be called
    mock_async_client.return_value.aclose.assert_awaited()
