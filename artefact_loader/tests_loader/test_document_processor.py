import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from document_processor import DocumentProcessor
from schemas import ArtefactMetadata

# Sample metadata for testing
@pytest.fixture
def sample_metadata():
    return ArtefactMetadata(
        source="TestSource",
        artefact_id="1234",
        artefact_title="Test Title",
        type="TestType",
        web_url="http://example.com",
        associated_artefacts=["A1", "A2"],
        properties={"author": "John Doe", "category": "Test"}
    )

# Positive Test
# Test chunking logic with markdown input
def test_chunk_markdown(sample_metadata):
    processor = DocumentProcessor()
    markdown = "# Heading\n\nThis is a test document.\n" * 50  # Simulate long markdown
    chunks = processor._DocumentProcessor__chunk_markdown(markdown)

    assert isinstance(chunks, list)
    assert all(isinstance(chunk, str) for chunk in chunks)
    assert len(chunks) > 0  # ✅ Should produce chunks

# Positive Test
# Test vectorization of chunks
def test_vectorize_chunks():
    processor = DocumentProcessor()
    processor.azure_open_ai_client = MagicMock()
    processor.azure_open_ai_client.embeddings.create.return_value = MagicMock(
        data=[MagicMock(embedding=[0.1, 0.2, 0.3])] * 2
    )

    chunks = ["Chunk 1", "Chunk 2"]
    embeddings = processor._DocumentProcessor__vectorize_chunks(chunks)

    assert isinstance(embeddings, list)
    assert all(isinstance(e, list) for e in embeddings)
    assert len(embeddings) == len(chunks)  # ✅ One embedding per chunk

# Positive Test
# Test uploading chunks and embeddings to AI Search
def test_upload_to_ai_search(sample_metadata):
    processor = DocumentProcessor()
    mock_search_client = MagicMock()
    chunks = ["Chunk 1", "Chunk 2"]
    embeddings = [[0.1, 0.2], [0.3, 0.4]]

    processor._DocumentProcessor__upload_to_ai_search(
        chunks, embeddings, sample_metadata, mock_search_client
    )

    # ✅ Ensure documents were uploaded
    mock_search_client.upload_documents.assert_called_once()
    uploaded_docs = mock_search_client.upload_documents.call_args[1]["documents"]
    assert len(uploaded_docs) == len(chunks)

# Positive Test
# Test deletion of existing documents
def test_delete_existing_documents(sample_metadata):
    processor = DocumentProcessor()
    mock_search_client = MagicMock()
    processor._DocumentProcessor__get_existing_documents = MagicMock(return_value=[{"id": "doc1"}])

    processor._DocumentProcessor__delete_existing_documents(sample_metadata, mock_search_client)

    # ✅ Ensure deletion was triggered
    mock_search_client.delete_documents.assert_called_once()

# Positive Test
# Test full document processing flow with mocks
@pytest.mark.asyncio
async def test_process_document_flow(sample_metadata):
    processor = DocumentProcessor()

    # Patch internal methods
    processor._DocumentProcessor__get_search_client = MagicMock()
    processor._DocumentProcessor__delete_existing_documents = MagicMock()
    processor._DocumentProcessor__chunk_markdown = MagicMock(return_value=["Chunk 1"])
    processor._DocumentProcessor__vectorize_chunks = MagicMock(return_value=[[0.1, 0.2]])
    processor._DocumentProcessor__upload_to_ai_search = MagicMock()

    result = await processor.process_document(["# Markdown content"], sample_metadata)

    # ✅ Validate method calls
    processor._DocumentProcessor__delete_existing_documents.assert_called_once()
    processor._DocumentProcessor__chunk_markdown.assert_called_once()
    processor._DocumentProcessor__vectorize_chunks.assert_called_once()
    processor._DocumentProcessor__upload_to_ai_search.assert_called_once()
