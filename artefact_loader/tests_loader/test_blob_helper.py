import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from blob_helper import BlobHelper
from schemas import ArtefactIndexRequest

# Test downloading multiple files from a blob folder
@pytest.mark.asyncio
async def test_download_files_success():
    # Setup expected input and output
    index_request = ArtefactIndexRequest(blob_path="folder/sample.txt")
    temp_folder = "/tmp"
    mock_blob_names = ["folder/sample.txt", "folder/another.txt"]
    mock_file_paths = [f"{temp_folder}/sample.txt", f"{temp_folder}/another.txt"]

    # Patch BlobServiceClient to avoid real Azure calls
    with patch("blob_helper.BlobServiceClient") as MockBlobServiceClient:
        mock_container_client = MagicMock()
        mock_blob_service_client = MagicMock()
        mock_blob_service_client.get_container_client.return_value = mock_container_client

        # Simulate async iteration over blobs in the folder
        async def mock_list_blobs(*args, **kwargs):
            for name in mock_blob_names:
                yield MagicMock(name=name)

        mock_container_client.list_blobs = mock_list_blobs

        # Create BlobHelper instance and mock internal methods
        blob_helper = BlobHelper()
        blob_helper._initialize_client = AsyncMock()  # Avoid real client init
        blob_helper.blob_service_client = mock_blob_service_client
        blob_helper._BlobHelper__download_single_file = AsyncMock(side_effect=mock_file_paths)

        # Run the method and validate output
        result = await blob_helper.download_files(index_request, temp_folder)

        assert result == mock_file_paths  # ✅ Expected output
        assert blob_helper._BlobHelper__download_single_file.call_count == len(mock_blob_names)  # ✅ All blobs downloaded

# Test downloading a single file and writing it to disk
@pytest.mark.asyncio
async def test_download_single_file_success(tmp_path):
    blob_path = "folder/test.txt"
    file_name = "test.txt"
    file_content = b"Hello, world!"
    local_file_path = tmp_path / file_name

    # Mock blob client and stream
    mock_blob_client = MagicMock()
    mock_stream = AsyncMock()
    mock_stream.readall = AsyncMock(return_value=file_content)
    mock_blob_client.download_blob = AsyncMock(return_value=mock_stream)

    # Mock container client
    mock_container_client = MagicMock()
    mock_container_client.get_blob_client.return_value = mock_blob_client

    # Create BlobHelper instance
    blob_helper = BlobHelper()

    # Run the method and validate output
    result_path = await blob_helper._BlobHelper__download_single_file(
        mock_container_client, blob_path, str(tmp_path)
    )

    assert result_path == str(local_file_path)  # ✅ Correct file path
    with open(result_path, "rb") as f:
        assert f.read() == file_content  # ✅ File content matches

# Negative Test
@pytest.mark.asyncio
async def test_download_files_failure():
    index_request = ArtefactIndexRequest(blob_path="folder/sample.txt")
    temp_folder = "/tmp"

    with patch("blob_helper.BlobServiceClient") as MockBlobServiceClient:
        mock_container_client = MagicMock()
        mock_blob_service_client = MagicMock()
        mock_blob_service_client.get_container_client.return_value = mock_container_client

        # Simulate async iteration over blobs raising an exception
        async def mock_list_blobs(*args, **kwargs):
            raise Exception("Failed to list blobs")

        mock_container_client.list_blobs = mock_list_blobs

        blob_helper = BlobHelper()
        blob_helper._initialize_client = AsyncMock()
        blob_helper.blob_service_client = mock_blob_service_client

        with pytest.raises(Exception):
            await blob_helper.download_files(index_request, temp_folder)
