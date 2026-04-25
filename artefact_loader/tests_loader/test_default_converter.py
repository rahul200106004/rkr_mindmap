import pytest
from unittest.mock import patch, MagicMock
from converters.default_converter import DefaultConverter

# Positive Test
@pytest.mark.asyncio
@patch('converters.default_converter.MarkItDown')
async def test_convert_calls_markitdown_convert(mock_markitdown_class):
    mock_markitdown_instance = mock_markitdown_class.return_value
    mock_markitdown_instance.convert.return_value.text_content = "converted content"

    converter = DefaultConverter()
    result = await converter.convert("dummy_path")

    mock_markitdown_instance.convert.assert_called_once_with("dummy_path")
    assert result == "converted content"

# Negative Test
@pytest.mark.asyncio
@patch('converters.default_converter.MarkItDown')
async def test_convert_raises_exception(mock_markitdown_class):
    mock_markitdown_instance = mock_markitdown_class.return_value
    mock_markitdown_instance.convert.side_effect = Exception("Conversion error")

    converter = DefaultConverter()
    try:
        result = await converter.convert("dummy_path")
    except Exception:
        result = ""

    assert result == ""
