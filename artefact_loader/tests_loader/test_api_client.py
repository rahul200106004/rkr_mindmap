import pytest
from unittest.mock import AsyncMock, patch
from api_client import ImageToTextApi, VideoToTextApi

# Positive Test
@pytest.mark.asyncio
async def test_convert_image_to_text_success():
    mock_file_bytes = b"fake_image_data"
    mock_file_name = "test.png"
    mock_response_data = {"text": "Image converted successfully"}

    with patch("api_client.httpx.AsyncClient") as MockClient:
        mock_client_instance = MockClient.return_value
        mock_response = AsyncMock()
        mock_response.json = lambda: mock_response_data
        mock_response.text = str(mock_response_data)
        mock_client_instance.post = AsyncMock(return_value=mock_response)

        api = ImageToTextApi()
        api.image_to_text_api = mock_client_instance

        result = await api.convert_image_to_text(mock_file_bytes, mock_file_name)
        assert result == mock_response_data

# Negative Test
@pytest.mark.asyncio
async def test_convert_image_to_text_exception():
    mock_file_bytes = b"fake_image_data"
    mock_file_name = "test.png"

    with patch("api_client.httpx.AsyncClient") as MockClient:
        mock_client_instance = MockClient.return_value
        mock_client_instance.post = AsyncMock(side_effect=Exception("Network error"))

        api = ImageToTextApi()
        api.image_to_text_api = mock_client_instance

        result = await api.convert_image_to_text(mock_file_bytes, mock_file_name)
        assert "error" in result
        assert result["error"] == "Network error"

# Positive Test
@pytest.mark.asyncio
async def test_convert_video_to_text_success():
    mock_file_bytes = b"fake_video_data"
    mock_file_name = "test.mp4"
    mock_content_type = "video/mp4"
    mock_response_data = {"text": "Video converted successfully"}

    with patch("api_client.httpx.AsyncClient") as MockClient:
        mock_client_instance = MockClient.return_value
        mock_response = AsyncMock()
        mock_response.json = lambda: mock_response_data
        mock_response.text = str(mock_response_data)
        mock_client_instance.post = AsyncMock(return_value=mock_response)

        api = VideoToTextApi()
        api.video_to_text_api = mock_client_instance

        result = await api.convert_video_to_text(mock_file_bytes, mock_file_name, mock_content_type)
        assert result == mock_response_data

# Negative Test
@pytest.mark.asyncio
async def test_convert_video_to_text_exception():
    mock_file_bytes = b"fake_video_data"
    mock_file_name = "test.mp4"
    mock_content_type = "video/mp4"

    with patch("api_client.httpx.AsyncClient") as MockClient:
        mock_client_instance = MockClient.return_value
        mock_client_instance.post = AsyncMock(side_effect=Exception("Timeout error"))

        api = VideoToTextApi()
        api.video_to_text_api = mock_client_instance

        result = await api.convert_video_to_text(mock_file_bytes, mock_file_name, mock_content_type)
        assert "error" in result
        assert result["error"] == "Timeout error"
