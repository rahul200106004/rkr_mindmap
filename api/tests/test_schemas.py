from pydantic import BaseModel, Field, StrictStr, StrictInt, StrictFloat, StrictBool, ValidationError
from datetime import datetime
from typing import List, Dict, Optional, Union
import pytest

# Models with strict types
class HealthCheckResponse(BaseModel):
    status: StrictStr = Field(default=None)
    at: StrictStr = Field(default=None)

class ImageToTextResponse(BaseModel):
    image_text: StrictStr = Field(default=None)

class ArtefactMetadata(BaseModel):
    id: Optional[StrictInt] = Field(default=None)
    source: StrictStr = Field(default=None)
    type: StrictStr = Field(default=None)
    artefact_id: StrictStr = Field(default=None)
    artefact_title: StrictStr = Field(default=None)
    web_url: Optional[StrictStr] = Field(default=None)
    last_modified_date: datetime = Field(default=None)
    properties: Optional[Dict[StrictStr, StrictStr]] = Field(default=None)
    associated_artefacts: Optional[List[StrictStr]] = Field(default=None)

class ArtefactMetadataResponse(BaseModel):
    metadata_id: StrictInt = Field(default=None)

class ErrorResponse(BaseModel):
    message: StrictStr = Field(default=None)

class ArtefactMetadataUpdateRequest(BaseModel):
    last_modified_date: StrictStr = Field(default=None)

class VideoToTextResponse(BaseModel):
    video_text: StrictStr = Field(default=None)

class SearchResult(BaseModel):
    source: StrictStr = Field(default=None)
    content: StrictStr = Field(default=None)
    web_url: StrictStr = Field(default=None)

class SearchRequest(BaseModel):
    query: StrictStr = Field(default=None)
    source: Optional[StrictStr] = Field(default=None)

class SearchResults(BaseModel):
    results: Optional[List[SearchResult]] = Field(default=None)

# Positive test cases
def test_health_check_response_valid():
    model = HealthCheckResponse(status="ok", at="2024-04-01T12:00:00Z")
    assert model.status == "ok"
    assert model.at == "2024-04-01T12:00:00Z"

def test_image_to_text_response_valid():
    model = ImageToTextResponse(image_text="Detected text")
    assert model.image_text == "Detected text"

def test_artefact_metadata_valid():
    model = ArtefactMetadata(
        id=1,
        source="sharepoint",
        type="document",
        artefact_id="abc123",
        artefact_title="Project Plan",
        web_url="http://example.com",
        last_modified_date=datetime(2024, 4, 1, 12, 0),
        properties={"author": "John"},
        associated_artefacts=["xyz789"]
    )
    assert model.source == "sharepoint"
    assert model.properties["author"] == "John"
    assert model.associated_artefacts == ["xyz789"]

def test_artefact_metadata_response_valid():
    model = ArtefactMetadataResponse(metadata_id=101)
    assert model.metadata_id == 101

def test_error_response_valid():
    model = ErrorResponse(message="Something went wrong")
    assert model.message == "Something went wrong"

def test_artefact_metadata_update_request_valid():
    model = ArtefactMetadataUpdateRequest(last_modified_date="2024-04-01")
    assert model.last_modified_date == "2024-04-01"

def test_video_to_text_response_valid():
    model = VideoToTextResponse(video_text="Transcript of video")
    assert model.video_text == "Transcript of video"

def test_search_result_valid():
    model = SearchResult(source="github", content="Found match", web_url="http://github.com")
    assert model.source == "github"
    assert model.web_url == "http://github.com"

def test_search_request_valid():
    model = SearchRequest(query="bug fix", source="ado")
    assert model.query == "bug fix"
    assert model.source == "ado"

def test_search_results_valid():
    result = SearchResult(source="github", content="match", web_url="http://github.com")
    model = SearchResults(results=[result])
    assert len(model.results) == 1
    assert model.results[0].source == "github"

# Negative test cases
def test_health_check_response_invalid():
    with pytest.raises(ValidationError):
        HealthCheckResponse(status=123, at=456)

def test_image_to_text_response_invalid():
    with pytest.raises(ValidationError):
        ImageToTextResponse(image_text=999)

def test_artefact_metadata_invalid():
    with pytest.raises(ValidationError):
        ArtefactMetadata(
            id="one",
            source=123,
            type=True,
            artefact_id=456,
            artefact_title=None,
            web_url=789,
            last_modified_date="not-a-date",
            properties={"author": 123},
            associated_artefacts=[True]
        )

def test_artefact_metadata_response_invalid():
    with pytest.raises(ValidationError):
        ArtefactMetadataResponse(metadata_id="invalid")

def test_error_response_invalid():
    with pytest.raises(ValidationError):
        ErrorResponse(message=404)

def test_artefact_metadata_update_request_invalid():
    with pytest.raises(ValidationError):
        ArtefactMetadataUpdateRequest(last_modified_date=20240401)

def test_video_to_text_response_invalid():
    with pytest.raises(ValidationError):
        VideoToTextResponse(video_text=None)

def test_search_result_invalid():
    with pytest.raises(ValidationError):
        SearchResult(source=123, content=True, web_url=456)

def test_search_request_invalid():
    with pytest.raises(ValidationError):
        SearchRequest(query=None, source=789)

def test_search_results_invalid():
    with pytest.raises(ValidationError):
        SearchResults(results=["not-a-search-result"])

#20/20 tests passed.