import pytest
from unittest.mock import patch, MagicMock
import sys
import os

# Mock pyodbc module to avoid ODBC driver issues
mock_pyodbc = MagicMock()
sys.modules['pyodbc'] = mock_pyodbc

# Mock environment variables for pipeline compatibility
mock_env_vars = {
    'DB_SERVER': 'mock-server',
    'DB_NAME': 'mock-database',
    'DB_USERNAME': 'mock-user',
    'DB_PASSWORD': 'mock-password',
    'DB_DRIVER': 'mock-driver',
    'DB_PORT': '1433',
    'DB_CONNECTION_TIMEOUT': '30'
}

from metadata.metadata_db_context import MetadataDbContext
from metadata.schemas import ArtefactMetadata

@pytest.fixture
def sample_metadata():
    return ArtefactMetadata(
        id=1,
        source="test_source",
        type="test_type",
        artefact_id="123",
        artefact_title="Test Title",
        web_url="http://example.com",
        last_modified_date="2023-01-01",
        properties={"key": "value"},
        associated_artefacts=["a1", "a2"]
    )

@pytest.fixture(autouse=True)
def mock_environment():
    """Mock environment variables for all tests"""
    with patch.dict(os.environ, mock_env_vars):
        yield

@patch('metadata.metadata_db_context.pyodbc.connect')
def test_add_metadata(mock_connect, sample_metadata):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_connect.return_value = mock_conn
    mock_conn.cursor.return_value = mock_cursor
    mock_cursor.fetchone.return_value = [42]

    db_context = MetadataDbContext()
    metadata_id = db_context.add_metadata(sample_metadata)

    assert metadata_id == 42
    mock_cursor.execute.assert_called()
    mock_cursor.commit.assert_called()

@patch('metadata.metadata_db_context.pyodbc.connect')
def test_get_metadata(mock_connect, sample_metadata):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_connect.return_value = mock_conn
    mock_conn.cursor.return_value = mock_cursor
    
    # Mock the row data
    mock_row = MagicMock()
    mock_row.id = 1
    mock_row.source = "test_source"
    mock_row.type = "test_type"
    mock_row.artefact_id = "123"
    mock_row.artefact_title = "Test Title"
    mock_row.web_url = "http://example.com"
    mock_row.last_modified_date = "2023-01-01"
    mock_row.properties = '{"key": "value"}'
    mock_row.associated_artefacts = '["a1", "a2"]'
    
    mock_cursor.fetchall.return_value = [mock_row]

    db_context = MetadataDbContext()
    result = db_context.get_metadata("test_source", "123")

    assert result.artefact_id == "123"
    mock_cursor.execute.assert_called()

@patch('metadata.metadata_db_context.pyodbc.connect')
def test_get_metadata_none(mock_connect):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_connect.return_value = mock_conn
    mock_conn.cursor.return_value = mock_cursor
    mock_cursor.fetchall.return_value = []

    db_context = MetadataDbContext()
    result = db_context.get_metadata("source1", "id1")
    assert result is None

@patch('metadata.metadata_db_context.pyodbc.connect')
def test_get_metadata_multiple(mock_connect):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_connect.return_value = mock_conn
    mock_conn.cursor.return_value = mock_cursor

    class Row:
        def __init__(self):
            self.id = 1
            self.source = "source1"
            self.type = "type1"
            self.artefact_id = "id1"
            self.artefact_title = "title"
            self.web_url = "http://url"
            self.last_modified_date = "2023-01-01"
            self.properties = '{"key": "value"}'
            self.associated_artefacts = '["assoc_value"]'

    mock_cursor.fetchall.return_value = [Row(), Row()]
    db_context = MetadataDbContext()
    result = db_context.get_metadata("source1", "id1")
    assert result.artefact_id == "id1"
    mock_cursor.execute.assert_called()

@patch('metadata.metadata_db_context.pyodbc.connect')
def test_update_metadata_modified_date(mock_connect):
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_connect.return_value = mock_conn
    mock_conn.cursor.return_value = mock_cursor

    db_context = MetadataDbContext()
    db_context.update_metadata_modified_date(1, "2023-01-02")

    mock_cursor.execute.assert_called()
    mock_cursor.commit.assert_called()
