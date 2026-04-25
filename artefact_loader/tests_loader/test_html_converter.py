import pytest
import os
from unittest.mock import patch, AsyncMock, mock_open, MagicMock
from converters.html_converter import HtmlConverter

# Boundary Test
@pytest.mark.asyncio
@patch('converters.html_converter.os.path.exists', return_value=False)
async def test_convert_file_not_exists(mock_exists):
    converter = HtmlConverter()
    result = await converter.convert("non_existent_file.html")
    assert result == ""

# Positive Test
@pytest.mark.asyncio
@patch('converters.html_converter.os.path.exists', return_value=True)
@patch('builtins.open', new_callable=mock_open, read_data='<html><body><img src="data:image/png;base64,abc123"/></body></html>')
@patch('converters.html_converter.ImageToTextConverter.convert_base64', new_callable=AsyncMock)
@patch('converters.html_converter.MarkItDown')
async def test_convert_with_base64_image(mock_markitdown_class, mock_convert_base64, mock_file_open, mock_exists):
    mock_convert_base64.return_value = "image description"
    mock_markitdown_instance = mock_markitdown_class.return_value
    mock_markitdown_instance.convert.return_value.text_content = "markdown content"

    converter = HtmlConverter()
    result = await converter.convert("test.html")

    mock_convert_base64.assert_awaited_once_with("abc123", "png")
    mock_markitdown_instance.convert.assert_called_once()
    assert result == "markdown content"

# Negative Test
@pytest.mark.asyncio
@patch('converters.html_converter.os.path.exists', return_value=True)
@patch('builtins.open', new_callable=mock_open, read_data='<html><body><img src="http://example.com/image.png"/></body></html>')
@patch('converters.html_converter.logging.warning')
@patch('converters.html_converter.MarkItDown')
async def test_convert_with_non_base64_image_logs_warning(mock_markitdown_class, mock_warning, mock_file_open, mock_exists):
    mock_markitdown_instance = mock_markitdown_class.return_value
    mock_markitdown_instance.convert.return_value.text_content = "markdown content"
    converter = HtmlConverter()
    await converter.convert("test.html")
    mock_warning.assert_called()

# Negative Test
import io
import pytest
import os
from unittest.mock import patch, AsyncMock, mock_open, MagicMock
from converters.html_converter import HtmlConverter

@pytest.mark.asyncio
@patch('converters.html_converter.os.path.exists', return_value=True)
@patch('builtins.open', new_callable=mock_open, read_data='<html><body><img src="data:image/png;base64,abc123"/></body></html>')
@patch('converters.html_converter.ImageToTextConverter.convert_base64', new_callable=AsyncMock)
@patch('converters.html_converter.logging.error')
async def test_convert_image_processing_exception(mock_logging_error, mock_convert_base64, mock_file_open, mock_exists):
    mock_convert_base64.side_effect = Exception("error")
    # Patch MarkItDown.convert to accept a real readable BinaryIO object
    with patch('converters.html_converter.MarkItDown.convert') as mock_markdown_convert:
        def side_effect(file_path):
            # Return an object with text_content attribute
            class DummyMarkdown:
                text_content = "dummy markdown"
            return DummyMarkdown()
        mock_markdown_convert.side_effect = side_effect

        converter = HtmlConverter()
        await converter.convert("test.html")
        mock_logging_error.assert_called()
