import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from sources.sharepoint.list.list_api_client import ListApiClient
from common.schemas import ArtefactMetadata
import json

@pytest.fixture
def client():
    with patch.object(ListApiClient, '_ListApiClient__get_token', new_callable=AsyncMock, return_value='fake_token'):
        with patch('sources.sharepoint.list.list_api_client.MetadataDbContext', return_value=MagicMock()):
            return ListApiClient()

@pytest.mark.asyncio
async def test_get_site_id(client):
    site_url = "https://example.sharepoint.com/sites/testsite"
    expected_site_id = "site-id-123"
    with patch('httpx.AsyncClient.get', new_callable=AsyncMock) as mock_get:
        mock_response = MagicMock()
        mock_response.json.return_value = {"id": expected_site_id}
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response
        site_id = await client._ListApiClient__get_site_id(site_url)
        assert site_id == expected_site_id

@pytest.mark.asyncio
async def test_download_list_and_attachments(client):
    artefact = ArtefactMetadata(
        source="sharepoint",
        type="list",
        artefact_id="list-id-1",
        artefact_title="Test List",
        web_url="https://example.sharepoint.com/sites/testsite/lists/testlist",
        last_modified_date="2023-01-01T00:00:00Z",
        properties={
            "site_id": "site-id-123",
            "accessibility": "public",
            "list_items": '[{"id": "item-id-1", "fields": {"Title": "Test Item"}}]'
        }
    )
    data = await client.download_list_and_attachments(artefact)
    assert isinstance(data, list)
    assert data[0]["Title"] == "Test Item"

@pytest.mark.asyncio
async def test_download_list_empty_items(client):
    artefact = ArtefactMetadata(
        source="sharepoint",
        type="list",
        artefact_id="list-id-1",
        artefact_title="Empty List",
        web_url="https://example.sharepoint.com/sites/testsite/lists/emptylist",
        last_modified_date="2023-01-01T00:00:00Z",
        properties={
            "site_id": "site-id-123",
            "accessibility": "public",
            "list_items": '[]'
        }
    )
    data = await client.download_list_and_attachments(artefact)
    assert data == []

@pytest.mark.asyncio
async def test_download_list_invalid_json(client):
    artefact = ArtefactMetadata(
        source="sharepoint",
        type="list",
        artefact_id="list-id-1",
        artefact_title="Corrupt List",
        web_url="https://example.sharepoint.com/sites/testsite/lists/corruptlist",
        last_modified_date="2023-01-01T00:00:00Z",
        properties={
            "site_id": "site-id-123",
            "accessibility": "public",
            "list_items": 'INVALID_JSON'
        }
    )
    with pytest.raises(json.JSONDecodeError):
        await client.download_list_and_attachments(artefact)

@pytest.mark.asyncio
async def test_get_token_success():
    with patch.object(ListApiClient, '_ListApiClient__get_token', new_callable=AsyncMock, return_value='valid_token'):
        client = ListApiClient()
        token = await client._ListApiClient__get_token()
        assert token == "valid_token"

@pytest.mark.asyncio
async def test_get_token_failure():
    with patch.object(ListApiClient, '_ListApiClient__get_token', new_callable=AsyncMock) as mock_get_token:
        mock_get_token.side_effect = ValueError("Token fetch failed")
        client = ListApiClient()
        with pytest.raises(ValueError, match="Token fetch failed"):
            await client._ListApiClient__get_token()

def test_is_content_type_allowed():
    with patch.object(ListApiClient, '_ListApiClient__get_token', new_callable=AsyncMock, return_value='fake_token'):
        client = ListApiClient()
        assert client._ListApiClient__is_content_type_allowed("Document", ["Item"]) is True
        assert client._ListApiClient__is_content_type_allowed("Item", ["Item", "Folder"]) is False

@pytest.mark.asyncio
async def test_fetch_lists_meta_data(client):
    site_id = "site-id-123"
    source = {
        "url": "https://example.sharepoint.com/sites/testsite",
        "exclude_list_types": [],
        "url_type": "public"
    }
    with patch.object(client, '_ListApiClient__fetch_lists_meta_data', return_value=[
        {
            "id": "list-id-1",
            "name": "Test List",
            "webUrl": "https://example.sharepoint.com/sites/testsite/lists/testlist",
            "lastModifiedDateTime": "2023-01-01T00:00:00Z",
            "accessibility": "public",
            "site_id": site_id
        }
    ]):
        lists = await client._ListApiClient__fetch_lists_meta_data(site_id, source)
        assert isinstance(lists, list)
        assert lists[0]["id"] == "list-id-1"
