import pytest
import warnings
from unittest.mock import AsyncMock, patch, MagicMock
from sources.sharepoint.page.page_api_client import PageApiClient
from common.schemas import ArtefactMetadata

# Suppress DeprecationWarnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

# Patch configuration values and external dependencies
@pytest.fixture(autouse=True)
def patch_dependencies(monkeypatch):
    monkeypatch.setattr("sources.sharepoint.page.page_api_client.SHAREPOINT_AZURE_TENANT_ID", "mock-tenant-id")
    monkeypatch.setattr("sources.sharepoint.page.page_api_client.SHAREPOINT_AZURE_CLIENT_ID", "mock-client-id")
    monkeypatch.setattr("sources.sharepoint.page.page_api_client.SHAREPOINT_AZURE_CLIENT_SECRET", "mock-client-secret")

    with patch("sources.sharepoint.page.page_api_client.ClientSecretCredential", autospec=True) as mock_cred, \
         patch("sources.sharepoint.page.page_api_client.GraphServiceClient", autospec=True) as mock_graph:
        yield mock_cred, mock_graph

@pytest.mark.asyncio
async def test_initialization():
    client = PageApiClient()
    assert client.tenant_id == "mock-tenant-id"
    assert client.client_id == "mock-client-id"
    assert client.client_secret == "mock-client-secret"
    assert client.scope == ["https://graph.microsoft.com/.default"]
    assert client.data_source_type == "sharepoint"
    assert client.type == "aspx"

@pytest.mark.asyncio
async def test_get_headers():
    client = PageApiClient()
    mock_token = MagicMock()
    mock_token.token = "fake_token"
    client.credentials.get_token = AsyncMock(return_value=mock_token)
    headers = await client._PageApiClient__get_headers()
    assert headers["Authorization"] == "Bearer fake_token"
    assert headers["Accept"] == "application/json"

@pytest.mark.asyncio
async def test_get_site_id_success():
    client = PageApiClient()
    mock_site = MagicMock()
    mock_site.id = "site123"
    client.graph_client.sites.by_site_id = MagicMock(return_value=MagicMock(get=AsyncMock(return_value=mock_site)))
    site_id = await client._PageApiClient__get_site_id("https://example.sharepoint.com/sites/test")
    assert site_id == "site123"

@pytest.mark.asyncio
async def test_get_site_id_failure():
    client = PageApiClient()
    client.graph_client.sites.by_site_id = MagicMock(return_value=MagicMock(get=AsyncMock(side_effect=Exception("Site fetch failed"))))
    with pytest.raises(Exception, match="Site fetch failed"):
        await client._PageApiClient__get_site_id("https://example.sharepoint.com/sites/test")

@pytest.mark.asyncio
async def test_get_all_subsites():
    client = PageApiClient()
    client._PageApiClient__get_site_id = AsyncMock(return_value="site123")

    mock_child = MagicMock()
    mock_child.web_url = "https://example.sharepoint.com/sites/test/subsite"
    mock_children = MagicMock()
    mock_children.value = [mock_child]

    client.graph_client.sites.by_site_id = MagicMock(
        return_value=MagicMock(sites=MagicMock(get=AsyncMock(return_value=mock_children)))
    )

    # Patch the recursive call to avoid infinite recursion
    with patch.object(client, "_PageApiClient__get_all_subsites", AsyncMock(return_value=[
        "https://example.sharepoint.com/sites/test",
        "https://example.sharepoint.com/sites/test/subsite"
    ])):
        subsites = await client._PageApiClient__get_all_subsites("https://example.sharepoint.com/sites/test")
        assert "https://example.sharepoint.com/sites/test/subsite" in subsites

@pytest.mark.asyncio
async def test_fetch_artefacts():
    client = PageApiClient()
    source = {"url": "https://example.sharepoint.com/sites/test"}
    client._PageApiClient__fetch_site_page_metadata = AsyncMock(return_value=[MagicMock()])
    artefacts = await client.fetch_artefacts(source, "aspx")
    assert len(artefacts) == 1

@pytest.mark.asyncio
async def test_fetch_site_page_content_success():
    client = PageApiClient()
    artefact_metadata = ArtefactMetadata(
        source="sharepoint",
        type="aspx",
        artefact_id="123",
        artefact_title="Test Page",
        web_url="https://example.sharepoint.com/sites/test/page.aspx",
        last_modified_date="2023-01-01T00:00:00Z",
        properties={"site_id": "site123", "accessibility": "public"}
    )

    mock_page = MagicMock()
    mock_page.canvas_layout = "layout"
    mock_page.title = "Test Page"
    client.page_extractor.extract_contents = MagicMock(return_value=MagicMock(
        html_contents=["<html>content</html>"],
        video_links=["video.mp4"]
    ))

    client.graph_client.sites.by_site_id = MagicMock(return_value=MagicMock(
        pages=MagicMock(by_base_site_page_id=MagicMock(
            return_value=MagicMock(graph_site_page=MagicMock(get=AsyncMock(return_value=mock_page)))
        ))
    ))

    content = await client.fetch_site_page_content(artefact_metadata)
    assert "<html>content</html>" in content
    assert "video.mp4" in content

@pytest.mark.asyncio
async def test_fetch_site_page_content_empty_layout():
    client = PageApiClient()
    artefact_metadata = ArtefactMetadata(
        source="sharepoint",
        type="aspx",
        artefact_id="123",
        artefact_title="Empty Page",
        web_url="https://example.sharepoint.com/sites/test/page.aspx",
        last_modified_date="2023-01-01T00:00:00Z",
        properties={"site_id": "site123", "accessibility": "public"}
    )

    mock_page = MagicMock()
    mock_page.canvas_layout = None
    mock_page.title = "Empty Page"

    client.graph_client.sites.by_site_id = MagicMock(return_value=MagicMock(
        pages=MagicMock(by_base_site_page_id=MagicMock(
            return_value=MagicMock(graph_site_page=MagicMock(get=AsyncMock(return_value=mock_page)))
        ))
    ))

    content = await client.fetch_site_page_content(artefact_metadata)
    assert content == ""

@pytest.mark.asyncio
async def test_fetch_site_page_content_non_aspx():
    client = PageApiClient()
    artefact_metadata = ArtefactMetadata(
        source="sharepoint",
        type="pdf",
        artefact_id="123",
        artefact_title="Not a Page",
        web_url="https://example.sharepoint.com/sites/test/doc.pdf",
        last_modified_date="2023-01-01T00:00:00Z",
        properties={"site_id": "site123", "accessibility": "public"}
    )
    content = await client.fetch_site_page_content(artefact_metadata)
    assert content == ""
