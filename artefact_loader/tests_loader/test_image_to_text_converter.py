import pytest
from unittest.mock import patch, AsyncMock, mock_open, MagicMock
from converters.image_to_text_converter import ImageToTextConverter

# Positive Test
@pytest.mark.asyncio
@patch('builtins.open', new_callable=mock_open, read_data=b'binarydata')
@patch.object(ImageToTextConverter, 'convert_base64', new_callable=AsyncMock)
async def test_convert_reads_file_and_calls_convert_base64(mock_convert_base64, mock_file_open):
    mock_convert_base64.return_value = "description"
    converter = ImageToTextConverter()
    result = await converter.convert("dummy_path.png")
    mock_file_open.assert_called_once_with("dummy_path.png", "rb", encoding="utf-8")
    mock_convert_base64.assert_awaited_once()
    assert result == "description"

# Positive Test
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from converters.image_to_text_converter import ImageToTextConverter

# Positive Test
@pytest.mark.asyncio
@patch('converters.image_to_text_converter.AsyncAzureOpenAI')
async def test_convert_base64_success_and_no_response(mock_azure_client_class):
    mock_client_instance = mock_azure_client_class.return_value
    mock_chat = mock_client_instance.chat
    mock_completions = mock_chat.completions
    mock_create = AsyncMock()
    mock_completions.create = mock_create
    # Successful response
    mock_response = MagicMock()
    mock_response.choices = [MagicMock()]
    mock_response.choices[0].message.content = "image description"
    mock_create.return_value = mock_response
    converter = ImageToTextConverter()
    result = await converter.convert_base64("base64data", "png")
    assert "image description" in result

    # No response case
    mock_create.return_value = None
    result = await converter.convert_base64("base64data", "png")
    assert "could not process" in result

# Negative Test
@pytest.mark.asyncio
@patch('converters.image_to_text_converter.AsyncAzureOpenAI')
async def test_convert_base64_exception_handling(mock_azure_client_class):
    mock_client_instance = mock_azure_client_class.return_value
    mock_chat = mock_client_instance.chat
    mock_completions = mock_chat.completions
    mock_create = mock_completions.create
    mock_create.side_effect = Exception("error")
    converter = ImageToTextConverter()
    result = await converter.convert_base64("base64data", "png")
    assert "Unexpected error" in result
