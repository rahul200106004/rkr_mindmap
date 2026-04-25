import pytest
import os
import tempfile
import logging
from unittest.mock import patch, MagicMock, AsyncMock
from sources.sharepoint.sharepoint_artefact_ingestor import SharePointArtefactsIngestor

@pytest.fixture
def ingestor():
    with patch("sources.sharepoint.sharepoint_artefact_ingestor.DocumentApiClient") as doc_mock, \
         patch("sources.sharepoint.sharepoint_artefact_ingestor.ListApiClient") as list_mock, \
         patch("sources.sharepoint.sharepoint_artefact_ingestor.PageApiClient") as page_mock, \
         patch("sources.sharepoint.sharepoint_artefact_ingestor.MetadataDbContext") as db_mock, \
         patch("sources.sharepoint.sharepoint_artefact_ingestor.BlobHelper"), \
         patch("sources.sharepoint.sharepoint_artefact_ingestor.MessageHelper"), \
         patch("builtins.open", new_callable=MagicMock), \
         patch("json.load", return_value={"sources": [{"url": "http://example.com"}]}):
        
        doc_mock.return_value.fetch_artefacts = AsyncMock(return_value=[{"id": "doc1"}])
        list_mock.return_value.fetch_artefacts = AsyncMock(return_value=[{"id": "list1"}])
        page_mock.return_value.fetch_artefacts = AsyncMock(return_value=[{"id": "page1"}])

        db_instance = db_mock.return_value
        db_instance.get_conn.return_value.__enter__.return_value.cursor.return_value.fetchall.return_value = [
            ["http://example.com", "teams", "", "", "", "Y", "Y", "Y", "search-index-1"]
        ]
        db_instance.get_conn.return_value.__enter__.return_value.cursor.return_value.description = [
            ("site_url",), ("url_type",), ("exclude_lists",), ("exclude_list_types",),
            ("exclude_drives",), ("ingest_documents",), ("ingest_list",), ("ingest_page",), ("target_index",)
        ]
        db_instance._yn = MagicMock(side_effect=lambda x: x == "Y")
        db_instance.add_metadata.return_value = "meta_id"

        return SharePointArtefactsIngestor()

def test_initialization(ingestor):
    assert ingestor.source == "sharepoint"
    assert ingestor.data_ingestion_config is not None

def test_save_file_creates_file(ingestor):
    content = b"Sample content"
    with tempfile.TemporaryDirectory() as temp_dir:
        file_path = os.path.join(temp_dir, "test_file.txt")
        ingestor._SharePointArtefactsIngestor__save_file(content, file_path)
        assert os.path.exists(file_path)
        with open(file_path, "rb") as f:
            assert f.read() == content

def test_save_file_invalid_path(ingestor):
    with pytest.raises(Exception):
        ingestor._SharePointArtefactsIngestor__save_file(b"data", "/invalid_path/test.txt")

@pytest.mark.asyncio
async def test_document_ingestor(ingestor):
    source = {"url": "http://example.com"}
    artefact_ids_processed = set()
    ingestor.document_api_client.fetch_artefacts = AsyncMock(return_value=[{"id": "doc1"}])
    await ingestor._SharePointArtefactsIngestor__document_ingerstor(source, artefact_ids_processed)
    ingestor.document_api_client.fetch_artefacts.assert_awaited_once()

@pytest.mark.asyncio
async def test_document_ingestor_handles_exception(caplog, ingestor):
    source = {"url": "http://example.com"}
    artefact_ids_processed = set()
    ingestor.document_api_client.fetch_artefacts = AsyncMock(side_effect=Exception("Test error"))
    with caplog.at_level(logging.ERROR):
        await ingestor._SharePointArtefactsIngestor__document_ingerstor(source, artefact_ids_processed)
        assert "Error during sharepoint-document ingestion" in caplog.text

@pytest.mark.asyncio
async def test_list_ingestor(ingestor):
    source = {"url": "http://example.com"}
    artefact_ids_processed = set()
    ingestor.list_api_client.fetch_artefacts = AsyncMock(return_value=[{"id": "list1"}])
    await ingestor._SharePointArtefactsIngestor__list_ingestor(source, artefact_ids_processed)
    ingestor.list_api_client.fetch_artefacts.assert_awaited_once()

@pytest.mark.asyncio
async def test_list_ingestor_handles_exception(caplog, ingestor):
    source = {"url": "http://example.com"}
    artefact_ids_processed = set()
    ingestor.list_api_client.fetch_artefacts = AsyncMock(side_effect=Exception("Test error"))
    with caplog.at_level(logging.ERROR):
        await ingestor._SharePointArtefactsIngestor__list_ingestor(source, artefact_ids_processed)
        assert "Error during sharepoint-list ingestion" in caplog.text

@pytest.mark.asyncio
async def test_page_ingestor(ingestor):
    source = {"url": "http://example.com"}
    artefact_ids_processed = set()
    ingestor.page_api_client.fetch_artefacts = AsyncMock(return_value=[{"id": "page1"}])
    await ingestor._SharePointArtefactsIngestor__page_ingestor(source, artefact_ids_processed)
    ingestor.page_api_client.fetch_artefacts.assert_awaited_once()

@pytest.mark.asyncio
async def test_page_ingestor_handles_exception(caplog, ingestor):
    source = {"url": "http://example.com"}
    artefact_ids_processed = set()
    ingestor.page_api_client.fetch_artefacts = AsyncMock(side_effect=Exception("Test error"))
    with caplog.at_level(logging.ERROR):
        await ingestor._SharePointArtefactsIngestor__page_ingestor(source, artefact_ids_processed)
        assert "Error during sharepoint-page ingestion" in caplog.text

def test_load_sources_from_db(ingestor):
    sources = ingestor._load_sources_from_db()
    assert isinstance(sources, list)
    assert sources[0]["url"] == "http://example.com"
    assert sources[0]["url_type"] == "teams"
    assert sources[0]["ingest_documents"] is True
    assert sources[0]["ingest_list"] is True
    assert sources[0]["ingest_page"] is True
    assert sources[0]["target_index"] == "search-index-1"

def test_load_sources_from_db_failure(ingestor):
    ingestor.db_context.get_conn.side_effect = Exception("DB connection failed")
    sources = ingestor._load_sources_from_db()
    assert sources == []

def test_add_metadata_success(ingestor):
    artefact = MagicMock()
    artefact.artefact_id = "123"
    artefact.artefact_title = "Test Title"
    artefact.last_modified_date = "2023-01-01"
    artefact.properties = {"key": "value"}
    artefact.target_index = "search-index-1"
    ingestor.db_context.add_metadata.return_value = "meta_id"
    meta_id = ingestor.db_context.add_metadata("http://example.com", artefact, "document")
    assert meta_id == "meta_id"

def test_add_metadata_failure(ingestor):
    artefact = MagicMock()
    artefact.artefact_id = "123"
    artefact.artefact_title = "Test Title"
    artefact.last_modified_date = "2023-01-01"
    artefact.properties = {"key": "value"}
    artefact.target_index = "search-index-1"
    ingestor.db_context.add_metadata.side_effect = Exception("Insert failed")
    with pytest.raises(Exception):
        ingestor.db_context.add_metadata("http://example.com", artefact, "document")
