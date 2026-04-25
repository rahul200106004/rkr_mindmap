import pytest
import asyncio
from unittest.mock import AsyncMock, patch
from document_converter import DocumentConverter

# Positive Test
@pytest.mark.asyncio
@pytest.mark.parametrize("file_path,extension,expected_converter", [
    ("sample.html", ".html", "html"),
    ("video.mp4", ".mp4", "video"),
    ("image.png", ".png", "image"),
    ("unknown.xyz", ".xyz", "unsupported"),
])
async def test_convert_document(file_path, extension, expected_converter):
    # Create an instance of DocumentConverter
    converter = DocumentConverter()

    # Mock the convert methods of each converter
    converter.html_converter.convert = AsyncMock(return_value="html_converted")
    converter.video_converter.convert = AsyncMock(return_value="video_converted")
    converter.image_converter.convert = AsyncMock(return_value="image_converted")
    converter.default_converter.convert = AsyncMock(return_value="default_converted")

    # Run the conversion
    result = await converter.convert_document(file_path)

    # Validate expected outputs based on file extension
    if expected_converter == "html":
        converter.html_converter.convert.assert_called_once_with(file_path)
        assert result == "html_converted"
    elif expected_converter == "video":
        converter.video_converter.convert.assert_called_once_with(file_path)
        assert result == "video_converted"
    elif expected_converter == "image":
        converter.image_converter.convert.assert_called_once_with(file_path)
        assert result == "image_converted"
    elif expected_converter == "default":
        converter.default_converter.convert.assert_called_once_with(file_path)
        assert result == "default_converted"
    elif expected_converter == "unsupported":
        # Unsupported file types should return an empty string
        assert result == ""

# Negative Test
@pytest.mark.asyncio
async def test_convert_document_exception_handling():
    # Create an instance of DocumentConverter
    converter = DocumentConverter()

    # Simulate an exception in one of the converters
    converter.default_converter.convert = AsyncMock(side_effect=Exception("Conversion failed"))

    # Provide a file path with a supported extension
    file_path = "document.pdf"

    # Expect the method to handle the exception and return an empty string
    result = await converter.convert_document(file_path)
    assert result == ""

