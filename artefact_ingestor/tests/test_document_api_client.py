import pytest
import httpx
from unittest.mock import patch, AsyncMock, Mock
from sources.sharepoint.document.document_api_client import DocumentApiClient
from common.schemas import ArtefactMetadata
from datetime import datetime

@pytest.fixture
def mock_msal():
    with patch("msal.ConfidentialClientApplication") as mock_app:
        mock_instance = mock_app.return_value
        mock_instance.acquire_token_for_client.return_value = {"access_token": "mock_token"}
        yield

def test_init(mock_msal):
    client = DocumentApiClient()
    assert client.data_source_type == "sharepoint"
    assert client.type == "document"
    assert client.tenant_id is not None
    assert client.client_id is not None
    assert client.client_secret is not None
    assert client.db_context is not None

@pytest.mark.asyncio
async def test_get_token(mock_msal):
    client = DocumentApiClient()
    token = client._DocumentApiClient__get_token()
    assert token == "mock_token"

@pytest.mark.asyncio
async def test_get_site_id(mock_msal):
    client = DocumentApiClient()
    mock_response = AsyncMock()
    mock_response.json = Mock(return_value={"id": "site123"})
    mock_response.raise_for_status = Mock()
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        site_id = await client._DocumentApiClient__get_site_id("https://example.sharepoint.com/sites/test")
    assert site_id == "site123"

@pytest.mark.asyncio
async def test_get_doc_libraries(mock_msal):
    client = DocumentApiClient()
    mock_response = AsyncMock()
    mock_response.json = Mock(return_value={"value": [{"id": "drive1"}]})
    mock_response.raise_for_status = Mock()
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        libraries = await client._DocumentApiClient__get_doc_libraries("site123")
    assert libraries == [{"id": "drive1"}]

@pytest.mark.asyncio
async def test_list_drive_items_recursive(mock_msal):
    client = DocumentApiClient()
    mock_response = AsyncMock()
    mock_response.json = Mock(return_value={"value": [{"id": "item1", "file": {}, "name": "doc.txt", "folder_path": ""}]})
    mock_response.raise_for_status = Mock()
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        async with httpx.AsyncClient() as mock_client:
            folders_tobe_discarded = []
            archive_folders_to_be_discarded = []
            items = await client._DocumentApiClient__list_drive_items_recursive(
                "site123", "drive123", mock_client, folders_tobe_discarded, archive_folders_to_be_discarded
            )
    print(items)
    assert items == [{"id": "item1", "file": {}, "name": "doc.txt", "folder_path": ""}]

@pytest.mark.asyncio
async def test_list_drive_items_empty_response(mock_msal):
    client = DocumentApiClient()
    mock_response = AsyncMock()
    mock_response.json = Mock(return_value={"value": []})
    mock_response.raise_for_status = Mock()
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        async with httpx.AsyncClient() as mock_client:
            folders_tobe_discarded = []
            archive_folders_to_be_discarded = []
            items = await client._DocumentApiClient__list_drive_items_recursive(
                "site123", "drive123", mock_client, folders_tobe_discarded, archive_folders_to_be_discarded
            )
    assert items == []

@pytest.mark.asyncio
async def test_fetch_artefacts(mock_msal):
    client = DocumentApiClient()
    source = {
        "url": "https://example.sharepoint.com/sites/test",
        "exclude_lists": [".tmp"],
        "url_type": "public"
    }
    with patch.object(client, "_DocumentApiClient__fetch_files_meta_data", new_callable=AsyncMock) as mock_fetch:
        mock_fetch.side_effect = lambda s, a: a.append(ArtefactMetadata(
            artefact_id="item1",
            artefact_title="doc.txt",
            web_url="https://example.com/doc.txt",
            last_modified_date=datetime(2023, 1, 1),
            properties={},
            associated_artefacts=[],
            source="sharepoint",
            type="document",
            target_index="index1"
        ))
        artefacts = await client.fetch_artefacts(source, "document")
    assert len(artefacts) == 1
    assert artefacts[0].artefact_id == "item1"

@pytest.mark.asyncio
async def test_download_file_with_url(mock_msal):
    client = DocumentApiClient()
    mock_response = AsyncMock()
    mock_response.status_code = 200
    mock_response.content = b"file content"
    mock_response.raise_for_status = Mock()
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        content = await client.download_file("https://example.com/download", "site123", "drive123", "item123")
    assert content == b"file content"

@pytest.mark.asyncio
async def test_download_file_without_url(mock_msal):
    client = DocumentApiClient()
    mock_response = AsyncMock()
    mock_response.status_code = 200
    mock_response.content = b"file content"
    mock_response.raise_for_status = Mock()
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        content = await client.download_file("", "site123", "drive123", "item123")
    assert content == b"file content"


@pytest.mark.asyncio
async def test_fetch_files_meta_data_default_permissions(mock_msal):
    """Ensure that when ingest_users is False (or omitted) the artefact properties include
    the default permitted_users entry."""
    client = DocumentApiClient()
    source = {
        "url": "https://example.sharepoint.com/sites/test",
        "target_index": "index1",
        # ingest_users omitted -> should default to False
        # Provide empty exclusion lists so the implementation's checks don't error
        "exclude_drives": [],
        "exclude_file_exts": [],
        "exclude_archives": [],
    }

    # Prepare a fake item returned by __list_drive_items_recursive
    item = {
        "id": "item1",
        "name": "doc.txt",
        "webUrl": "https://example.com/doc.txt",
        "lastModifiedDateTime": "2023-01-01T00:00:00Z",
        "file": {"mimeType": "text/plain"},
        "@microsoft.graph.downloadUrl": "https://download.example.com/doc.txt",
        "sharepointIds": {"listItemId": "1"},
        # folder_path should be set by the listing method normally
        "folder_path": ""
    }

    artefacts = []

    # Patch internal helpers to return our prepared data
    with patch.object(client, "_DocumentApiClient__get_site_id", new=AsyncMock(return_value="site123")), \
         patch.object(client, "_DocumentApiClient__get_doc_libraries", new=AsyncMock(return_value=[{"id": "drive123", "name": "drive_name"}])), \
         patch.object(client, "_DocumentApiClient__list_drive_items_recursive", new=AsyncMock(return_value=[item])), \
         patch.object(client.db_context, "should_ingest_artefact", return_value=(True, None)):
        await client._DocumentApiClient__fetch_files_meta_data(source, artefacts)

    assert len(artefacts) == 1
    # The implementation should add a default permitted_users entry when ingest_users is False
    assert "permitted_users" in artefacts[0].properties
    assert artefacts[0].properties["permitted_users"] == [{"name": "Everyone except external users"}]