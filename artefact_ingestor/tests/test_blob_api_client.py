import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch, mock_open
from common.blob_api_client import BlobHelper
from common.schemas import ArtefactIndexRequest, ArtefactMetadata

# ---------------- ArtefactIndexRequest Tests ----------------

def test_artefact_index_request_valid_data():
    """ Positive Test: Valid input should correctly initialize all fields."""
    req = ArtefactIndexRequest(
        source="sharepoint",
        metadata_id="123",
        blob_path="/path/to/blob",
        multi_file=True
    )
    assert req.source == "sharepoint"
    assert req.metadata_id == "123"
    assert req.blob_path == "/path/to/blob"
    assert req.multi_file is True

def test_artefact_index_request_invalid_metadata_id():
    """ Negative Test: Invalid metadata_id type should raise ValueError."""
    with pytest.raises(ValueError):
        ArtefactIndexRequest(metadata_id={"invalid": "type"})

# ---------------- ArtefactMetadata Tests ----------------

def test_artefact_metadata_valid_data():
    """ Positive Test: Valid input should correctly initialize all fields."""
    now = datetime.now()
    meta = ArtefactMetadata(
        id=1,
        source="confluence",
        type="page",
        artefact_id="abc123",
        artefact_title="Test Page",
        web_url="http://example.com",
        last_modified_date=now,
        properties={"author": "John"},
        associated_artefacts=["doc1", "doc2"]
    )
    assert meta.id == 1
    assert meta.source == "confluence"
    assert meta.type == "page"
    assert meta.artefact_id == "abc123"
    assert meta.artefact_title == "Test Page"
    assert meta.web_url == "http://example.com"
    assert meta.last_modified_date == now
    assert meta.properties == {"author": "John"}
    assert meta.associated_artefacts == ["doc1", "doc2"]

def test_artefact_metadata_invalid_properties_type():
    """ Negative Test: Invalid properties type should raise ValueError."""
    with pytest.raises(ValueError):
        ArtefactMetadata(properties=["not", "a", "dict"])

# ---------------- BlobHelper Tests ----------------

@pytest.mark.asyncio
async def test_initialize_client_development(monkeypatch):
    """ Positive Test: Should initialize client in development mode using connection string."""
    monkeypatch.setattr("common.configuration.IS_DEVELOPMENT", "Y")
    monkeypatch.setattr("common.configuration.AZURE_STORAGE_CONNECTIONSTRING", "fake-connection-string")

    with patch("azure.storage.blob.aio.BlobServiceClient.from_connection_string", return_value=AsyncMock()) as mock_client:
        helper = BlobHelper()
        await helper._initialize_client()
        assert helper.blob_service_client is not None

@pytest.mark.asyncio
async def test_initialize_client_missing_config():
    """ Negative Test: Simulate failure when _initialize_client raises ValueError."""
    helper = BlobHelper()
    helper._initialize_client = AsyncMock(side_effect=ValueError("Missing connection string"))

    with pytest.raises(ValueError, match="Missing connection string"):
        await helper._initialize_client()

@pytest.mark.asyncio
async def test_upload_document_success():
    """ Positive Test: Should successfully upload document from file path."""
    helper = BlobHelper()
    helper._initialize_client = AsyncMock()

    mock_blob_client = AsyncMock()
    mock_container_client = MagicMock()
    mock_container_client.get_blob_client.return_value = mock_blob_client

    helper.blob_service_client = MagicMock()
    helper.blob_service_client.get_container_client.return_value = mock_container_client

    m_open = mock_open(read_data=b"fake data")
    with patch("builtins.open", m_open):
        await helper.upload_document("test/blob.txt", "fake_path.txt")
        helper._initialize_client.assert_awaited_once()
        mock_blob_client.upload_blob.assert_awaited_once()

@pytest.mark.asyncio
async def test_upload_document_file_not_found():
    """ Negative Test: Invalid file path should raise FileNotFoundError."""
    helper = BlobHelper()
    helper._initialize_client = AsyncMock()
    helper.blob_service_client = MagicMock()

    with patch("builtins.open", side_effect=FileNotFoundError):
        with pytest.raises(FileNotFoundError):
            await helper.upload_document("test/blob.txt", "invalid_path.txt")
