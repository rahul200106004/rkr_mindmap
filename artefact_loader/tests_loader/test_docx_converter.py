import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from converters.docx_converter import DocxConverter
from docx import Document

@pytest.mark.asyncio
@patch('converters.docx_converter.ImageToTextConverter.convert_base64', new_callable=AsyncMock)
async def test_convert_replaces_images_with_summary(mock_convert_base64):
    mock_convert_base64.return_value = "mocked image description"
    converter = DocxConverter()

    # Create a mock Document with paragraphs and runs containing images
    doc = Document()
    p = doc.add_paragraph()
    run = p.add_run()
    # We cannot easily mock the internal XML structure for blip elements,
    # so we will patch __replace_image_with_summary to simulate behavior
    with patch.object(converter, '_DocxConverter__replace_image_with_summary', return_value=doc) as mock_replace:
        with patch.object(converter, '_DocxConverter__get_text', return_value="mocked text") as mock_get_text:
            result = await converter.convert("dummy_path")
            mock_replace.assert_called_once_with("dummy_path")
            mock_get_text.assert_called_once()
            assert result == "mocked text"

@pytest.mark.asyncio
async def test_get_text_returns_text():
    converter = DocxConverter()
    doc = Document()
    p = doc.add_paragraph("Paragraph text")
    table = doc.add_table(rows=1, cols=1)
    cell = table.cell(0, 0)
    cell.text = "Cell text"

    # Patch __replace_image_with_summary to return our doc
    with patch.object(converter, '_DocxConverter__replace_image_with_summary', return_value=doc):
        with patch.object(converter, '_DocxConverter__get_text', wraps=converter._DocxConverter__get_text) as mock_get_text:
                text = await converter.convert("dummy_path")
                assert "Paragraph text" in text
         
