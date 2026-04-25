import pytest
from unittest.mock import patch, AsyncMock
from converters.pdf_converter import PdfConverter

@pytest.mark.asyncio
@patch('converters.pdf_converter.PdfConverter._PdfConverter__replace_image_with_summary_and_get_text', new_callable=AsyncMock)
async def test_convert_calls_internal_method(mock_replace_and_get_text):
    mock_replace_and_get_text.return_value = "mocked pdf text"
    converter = PdfConverter()
    result = await converter.convert("dummy_path")
    mock_replace_and_get_text.assert_called_once_with("dummy_path")
    assert result == "mocked pdf text"

@pytest.mark.asyncio
@patch('converters.pdf_converter.PdfConverter._PdfConverter__summarize_image', new_callable=AsyncMock)
@patch('converters.pdf_converter.PdfConverter._PdfConverter__get_images_with_bbox', new_callable=AsyncMock)
@patch('converters.pdf_converter.PdfConverter._PdfConverter__replace_text_at_bbox', new_callable=AsyncMock)
async def test_replace_image_with_summary_and_get_text(mock_replace_text, mock_get_images, mock_summarize_image):
    mock_get_images.return_value = [(1, None)]
    mock_summarize_image.return_value = "mocked summary"
    mock_replace_text.return_value = 0

    converter = PdfConverter()
    # We patch fitz.open to return a mock doc with one page
    class MockPage:
        def __init__(self):
            self.parent = self
        async def get_images(self, full=True):
            return [(1, None)]
        def get_image_rects(self, xref):
            return [None]
        def add_redact_annot(self, bbox, fill):
            pass
        def apply_redactions(self):
            pass
        async def insert_textbox(self, bbox, summary_text, fontsize=8, fontname="helv", align=0):
            return 0
        def get_text(self, option):
            return "page text"
    class MockDoc:
        def __init__(self):
            self.pages = [MockPage()]
        def __iter__(self):
            return iter(self.pages)
        def __getitem__(self, idx):
            return self.pages[idx]
        def __len__(self):
            return len(self.pages)
        def close(self):
            pass
    with patch('converters.pdf_converter.fitz.open', return_value=MockDoc()):
        text = await converter._PdfConverter__replace_image_with_summary_and_get_text("dummy_path")
        assert "page text" in text
