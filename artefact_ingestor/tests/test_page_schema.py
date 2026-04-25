import pytest
from sources.sharepoint.page.schemas import PageExtractionResults  # Replace with actual module name

def test_valid_model_creation():
    data = {
        "html_contents": ["<html>...</html>"],
        "video_links": ["https://example.com/video.mp4"],
        "image_links": ["https://example.com/image.jpg"]
    }
    result = PageExtractionResults(**data)
    assert result.html_contents == data["html_contents"]
    assert result.video_links == data["video_links"]
    assert result.image_links == data["image_links"]

def test_model_with_missing_fields():
    result = PageExtractionResults()
    assert result.html_contents is None
    assert result.video_links is None
    assert result.image_links is None

def test_model_with_invalid_data():
    with pytest.raises(ValueError):
        PageExtractionResults(html_contents="not a list")  # Should raise validation error
