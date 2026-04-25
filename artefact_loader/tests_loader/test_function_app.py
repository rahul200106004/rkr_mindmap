import pytest
import asyncio
from unittest.mock import patch, AsyncMock, MagicMock
import azure.functions as func
from function_app import artefact_loader, process_document
from schemas import ArtefactIndexRequest
 
class DummyQueueMessage:
    def __init__(self, body):
        self._body = body
 
    def get_json(self):
        import json
        try:
            return json.loads(self._body)
        except Exception:
            return None
 
    def get_body(self):
        return self._body.encode('utf-8')
 
# Positive Test
@pytest.mark.asyncio
@patch('function_app.process_document', new_callable=AsyncMock)
async def test_artefact_loader_valid_json_calls_process_document(mock_process_document):
    valid_json = '{"metadata_id": "123", "blob_path": "path/to/blob"}'
    msg = DummyQueueMessage(valid_json)
    await artefact_loader(msg)
    mock_process_document.assert_called_once()
    args = mock_process_document.call_args[0]
    assert isinstance(args[0], ArtefactIndexRequest)
 
# Negative Test
@pytest.mark.asyncio
async def test_artefact_loader_invalid_json_raises_type_error():
    invalid_json = 'not a json'
    msg = DummyQueueMessage(invalid_json)
    with pytest.raises(TypeError):
        await artefact_loader(msg)
 
# Positive Test
@pytest.mark.asyncio
@patch('function_app.MetadataDbContext')
@patch('function_app.BlobHelper')
@patch('function_app.DocumentConverter')
@patch('function_app.DocumentProcessor')
async def test_process_document_normal_flow(mock_doc_processor, mock_doc_converter, mock_blob_helper, mock_db_context):
    # Setup mocks
    mock_db_instance = mock_db_context.return_value
    # Create a mock metadata object with target_index attribute
    mock_metadata = MagicMock()
    mock_metadata.target_index = 'some-index'
    mock_db_instance.get_metadata.return_value = mock_metadata
 
    mock_blob_instance = mock_blob_helper.return_value
    mock_blob_instance.download_files = AsyncMock(return_value=['doc1', 'doc2'])
    mock_blob_instance.close = AsyncMock()
 
    mock_doc_converter_instance = mock_doc_converter.return_value
    mock_doc_converter_instance.convert_document = AsyncMock(side_effect=['content1', 'content2'])
 
    mock_doc_processor_instance = mock_doc_processor.return_value
    mock_doc_processor_instance.process_document = AsyncMock()
 
    artefact_request = ArtefactIndexRequest(metadata_id='123', blob_path='path/to/blob')
 
    await process_document(artefact_request)
 
    mock_db_instance.get_metadata.assert_called_once_with('123')
    mock_blob_instance.download_files.assert_called_once()
    assert mock_doc_converter_instance.convert_document.call_count == 2
 
# Boundary Test
@pytest.mark.asyncio
@patch('function_app.MetadataDbContext')
@patch('function_app.BlobHelper')
@patch('function_app.DocumentConverter')
@patch('function_app.DocumentProcessor')
async def test_process_document_empty_content(mock_doc_processor, mock_doc_converter, mock_blob_helper, mock_db_context):
    mock_db_instance = mock_db_context.return_value
    # Create a mock metadata object with target_index attribute
    mock_metadata = MagicMock()
    mock_metadata.target_index = 'some-index'
    mock_db_instance.get_metadata.return_value = mock_metadata
 
    mock_blob_instance = mock_blob_helper.return_value
    mock_blob_instance.download_files = AsyncMock(return_value=['doc1'])
    mock_blob_instance.close = AsyncMock()
 
    mock_doc_converter_instance = mock_doc_converter.return_value
    # Return empty string or whitespace to simulate no content
    mock_doc_converter_instance.convert_document = AsyncMock(return_value='')
 
    mock_doc_processor_instance = mock_doc_processor.return_value
    mock_doc_processor_instance.process_document = AsyncMock()
 
    artefact_request = ArtefactIndexRequest(metadata_id='123', blob_path='path/to/blob')
 
    await process_document(artefact_request)
 
    mock_db_instance.get_metadata.assert_called_once_with('123')
    mock_blob_instance.download_files.assert_called_once()
    mock_doc_converter_instance.convert_document.assert_called_once()
    mock_doc_processor_instance.process_document.assert_not_called()
