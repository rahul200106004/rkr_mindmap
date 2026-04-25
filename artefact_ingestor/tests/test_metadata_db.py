import pytest
import json
from unittest.mock import MagicMock, patch
from datetime import datetime
from common.metadata_db_context import MetadataDbContext
from common.schemas import ArtefactMetadata

@pytest.fixture
def sample_metadata():
    return ArtefactMetadata(
        id=1,
        source="test_source",
        type="pdf",
        artefact_id="A123",
        artefact_title="Test Title",
        web_url="http://example.com",
        last_modified_date=datetime(2023, 1, 1),
        properties={"key": "value"},
        associated_artefacts=["A124", "A125"],
        target_index="search-index-1"
    )

def test__yn_function():
    assert MetadataDbContext._yn("Y") is True
    assert MetadataDbContext._yn("N") is False
    assert MetadataDbContext._yn("y") is True
    assert MetadataDbContext._yn("") is False
    assert MetadataDbContext._yn(None) is False

@patch("azure.identity.DefaultAzureCredential")
@patch("common.metadata_db_context.MetadataDbContext.get_conn")
def test_add_metadata(mock_get_conn, mock_cred, sample_metadata):
    mock_cred.return_value.get_token.return_value.token = "fake-token"
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = [42]
    mock_conn.cursor.return_value = mock_cursor
    mock_get_conn.return_value.__enter__.return_value = mock_conn

    db = MetadataDbContext()
    metadata_id = db.add_metadata(sample_metadata)

    assert metadata_id == 42
    mock_cursor.execute.assert_called_once()
    mock_cursor.commit.assert_called_once()

@patch("azure.identity.DefaultAzureCredential")
@patch("common.metadata_db_context.MetadataDbContext.get_conn")
def test_add_metadata_exception(mock_get_conn, mock_cred, sample_metadata):
    mock_cred.return_value.get_token.return_value.token = "fake-token"
    mock_get_conn.side_effect = Exception("DB connection failed")

    db = MetadataDbContext()
    with pytest.raises(Exception):
        db.add_metadata(sample_metadata)

@patch("azure.identity.DefaultAzureCredential")
@patch("common.metadata_db_context.MetadataDbContext.get_conn")
def test_get_metadata_single_result(mock_get_conn, mock_cred):
    mock_cred.return_value.get_token.return_value.token = "fake-token"

    mock_row = MagicMock()
    mock_row.id = 1
    mock_row.source = "test_source"
    mock_row.type = "pdf"
    mock_row.artefact_id = "A123"
    mock_row.artefact_title = "Test Title"
    mock_row.web_url = "http://example.com"
    mock_row.last_modified_date = datetime(2023, 1, 1)
    mock_row.properties = json.dumps({"key": "value"})
    mock_row.associated_artefacts = json.dumps(["A124", "A125"])
    mock_row.target_index = "search-index-1"

    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = [mock_row]
    mock_conn.cursor.return_value = mock_cursor
    mock_get_conn.return_value.__enter__.return_value = mock_conn

    db = MetadataDbContext()
    result = db.get_metadata("test_source", "A123")

    assert result.artefact_id == "A123"
    assert result.source == "test_source"
    assert result.target_index == "search-index-1"
    assert result.properties == {"key": "value"}
    assert result.associated_artefacts == ["A124", "A125"]

@patch("azure.identity.DefaultAzureCredential")
@patch("common.metadata_db_context.MetadataDbContext.get_conn")
def test_get_metadata_invalid_json(mock_get_conn, mock_cred):
    mock_cred.return_value.get_token.return_value.token = "fake-token"

    mock_row = MagicMock()
    mock_row.id = 1
    mock_row.source = "test_source"
    mock_row.type = "pdf"
    mock_row.artefact_id = "A123"
    mock_row.artefact_title = "Test Title"
    mock_row.web_url = "http://example.com"
    mock_row.last_modified_date = datetime(2023, 1, 1)
    mock_row.properties = "INVALID_JSON"
    mock_row.associated_artefacts = "INVALID_JSON"
    mock_row.target_index = "search-index-1"

    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = [mock_row]
    mock_conn.cursor.return_value = mock_cursor
    mock_get_conn.return_value.__enter__.return_value = mock_conn

    db = MetadataDbContext()
    with pytest.raises(json.JSONDecodeError):
        db.get_metadata("test_source", "A123")

@patch("azure.identity.DefaultAzureCredential")
@patch("common.metadata_db_context.MetadataDbContext.get_conn")
def test_get_metadata_invalid_target_index(mock_get_conn, mock_cred):
    mock_cred.return_value.get_token.return_value.token = "fake-token"

    mock_row = MagicMock()
    mock_row.id = 1
    mock_row.source = "test_source"
    mock_row.type = "pdf"
    mock_row.artefact_id = "A123"
    mock_row.artefact_title = "Test Title"
    mock_row.web_url = "http://example.com"
    mock_row.last_modified_date = datetime(2023, 1, 1)
    mock_row.properties = json.dumps({"key": "value"})
    mock_row.associated_artefacts = json.dumps(["A124", "A125"])
    mock_row.target_index = MagicMock()

    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = [mock_row]
    mock_conn.cursor.return_value = mock_cursor
    mock_get_conn.return_value.__enter__.return_value = mock_conn

    db = MetadataDbContext()
    with pytest.raises(Exception) as exc_info:
        db.get_metadata("test_source", "A123")

    assert "target_index" in str(exc_info.value)

@patch("azure.identity.DefaultAzureCredential")
@patch("common.metadata_db_context.MetadataDbContext.get_conn")
def test_get_metadata_no_result(mock_get_conn, mock_cred):
    mock_cred.return_value.get_token.return_value.token = "fake-token"

    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = []
    mock_conn.cursor.return_value = mock_cursor
    mock_get_conn.return_value.__enter__.return_value = mock_conn

    db = MetadataDbContext()
    result = db.get_metadata("test_source", "nonexistent_id")

    assert result is None

@patch("azure.identity.DefaultAzureCredential")
@patch("common.metadata_db_context.MetadataDbContext.get_conn")
def test_get_metadata_multiple_results(mock_get_conn, mock_cred):
    mock_cred.return_value.get_token.return_value.token = "fake-token"

    mock_row1 = MagicMock()
    mock_row1.id = 1
    mock_row1.source = "test_source"
    mock_row1.type = "pdf"
    mock_row1.artefact_id = "A123"
    mock_row1.artefact_title = "Test Title"
    mock_row1.web_url = "http://example.com"
    mock_row1.last_modified_date = datetime(2023, 1, 1)
    mock_row1.properties = json.dumps({"key": "value"})
    mock_row1.associated_artefacts = json.dumps(["A124", "A125"])
    mock_row1.target_index = "search-index-1"

    mock_row2 = MagicMock()
    mock_row2.id = 2
    mock_row2.source = "test_source"
    mock_row2.type = "pdf"
    mock_row2.artefact_id = "A123"
    mock_row2.artefact_title = "Test Title 2"
    mock_row2.web_url = "http://example.com/2"
    mock_row2.last_modified_date = datetime(2023, 1, 2)
    mock_row2.properties = json.dumps({"key": "value2"})
    mock_row2.associated_artefacts = json.dumps(["A126", "A127"])
    mock_row2.target_index = "search-index-2"

    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = [mock_row1, mock_row2]
    mock_conn.cursor.return_value = mock_cursor
    mock_get_conn.return_value.__enter__.return_value = mock_conn

    db = MetadataDbContext()
    result = db.get_metadata("test_source", "A123")

    assert result.artefact_id == "A123"
    assert result.source == "test_source"
    assert result.target_index == "search-index-1"

@patch("common.metadata_db_context.MetadataDbContext.get_metadata")
def test_should_ingest_artefact_new(mock_get_metadata):
    mock_get_metadata.return_value = None
    db = MetadataDbContext()
    result, metadata = db.should_ingest_artefact("test_source", "A123", datetime(2024, 1, 1))
    assert result is True
    assert metadata is None

@patch("common.metadata_db_context.MetadataDbContext.get_metadata")
def test_should_ingest_artefact_updated(mock_get_metadata, sample_metadata):
    sample_metadata.last_modified_date = datetime(2023, 1, 1)
    mock_get_metadata.return_value = sample_metadata
    db = MetadataDbContext()
    result, metadata = db.should_ingest_artefact("test_source", "A123", datetime(2024, 1, 1))
    assert result is True
    assert metadata is not None

@patch("common.metadata_db_context.MetadataDbContext.get_metadata")
def test_should_ingest_artefact_no_update(mock_get_metadata, sample_metadata):
    sample_metadata.last_modified_date = datetime(2024, 1, 1)
    mock_get_metadata.return_value = sample_metadata
    db = MetadataDbContext()
    result, metadata = db.should_ingest_artefact("test_source", "A123", datetime(2023, 12, 31))
    assert result is False
    assert metadata is not None

def test_initialize_client_missing_config():
    from common.blob_api_client import BlobHelper
    with pytest.raises(TypeError):
        BlobHelper(config={})
