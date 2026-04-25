import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from utilities.image_to_text_converter import ImageToTextConverter
from utilities.schemas import ImageToTextResponse
from common.request_context import RequestContext
from fastapi import UploadFile


# Positive test for successful image to text conversion
@pytest.mark.asyncio
@patch("utilities.image_to_text_converter.initialize_chat_client")
async def test_convert_success(mock_initialize_chat_client):
    mock_client = AsyncMock()
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="Converted text"))]
    mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
    mock_initialize_chat_client.return_value = mock_client

    # Provide a mock llm_http_client to RequestContext constructor
    mock_llm_http_client = AsyncMock()
    mock_eam_http_client = AsyncMock()
    converter = ImageToTextConverter(
        RequestContext(
            user_id="user1",
            llm_http_client=mock_llm_http_client,
            eam_http_client=mock_eam_http_client,
            user_access_token="fake_token",
        )
    )
    mock_file = AsyncMock(spec=UploadFile)
    mock_file.read = AsyncMock(return_value=b"fake_image_data")
    mock_file.content_type = "image/png"

    response = await converter.convert(mock_file)
    assert isinstance(response, ImageToTextResponse)
    assert "Converted text" in response.image_text


# Negative test for no response from image to text conversion
@pytest.mark.asyncio
@patch("utilities.image_to_text_converter.initialize_chat_client")
async def test_convert_no_response(mock_initialize_chat_client):
    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(return_value=None)
    mock_initialize_chat_client.return_value = mock_client

    # Provide a mock llm_http_client to RequestContext constructor
    mock_llm_http_client = AsyncMock()
    mock_eam_http_client = AsyncMock()
    converter = ImageToTextConverter(
        RequestContext(
            user_id="user1",
            llm_http_client=mock_llm_http_client,
            eam_http_client=mock_eam_http_client,
            user_access_token="fake_token",
        )
    )
    mock_file = AsyncMock(spec=UploadFile)
    mock_file.read = AsyncMock(return_value=b"fake_image_data")
    mock_file.content_type = "image/png"

    response = await converter.convert(mock_file)
    assert response.image_text == "Could not process the image and convert to text"


# Negative test for exception during image to text conversion
@pytest.mark.asyncio
@patch("utilities.image_to_text_converter.initialize_chat_client")
async def test_convert_exception(mock_initialize_chat_client):
    mock_client = AsyncMock()
    mock_client.chat.completions.create = AsyncMock(side_effect=Exception("Error"))
    mock_initialize_chat_client.return_value = mock_client

    # Provide a mock llm_http_client to RequestContext constructor
    mock_llm_http_client = AsyncMock()
    mock_eam_http_client = AsyncMock()
    converter = ImageToTextConverter(
        RequestContext(
            user_id="user1",
            llm_http_client=mock_llm_http_client,
            eam_http_client=mock_eam_http_client,
            user_access_token="fake_token",
        )
    )
    mock_file = AsyncMock(spec=UploadFile)
    mock_file.read = AsyncMock(return_value=b"fake_image_data")
    mock_file.content_type = "image/png"

    response = await converter.convert(mock_file)
    assert response.image_text == "Error while processing image to text"
