import pytest
from datetime import datetime
from common.schemas import ArtefactIndexRequest, ArtefactMetadata

# ---------------- ArtefactIndexRequest Tests ----------------

# Positive test: Valid data initialization
def test_artefact_index_request_valid_data():
    req = ArtefactIndexRequest(
        source="sharepoint",
        metadata_id="123",
        blob_path="/path/to/blob",
        multi_file=True
    )
    assert req.source == "sharepoint"
    assert req.metadata_id == "123"
    assert req.blob_path == "/path/to/blob"
    assert req.multi_file is True

# Negative test: Invalid metadata_id type
def test_artefact_index_request_invalid_metadata_id():
    with pytest.raises(ValueError):
        ArtefactIndexRequest(metadata_id={"invalid": "type"})

# ---------------- ArtefactMetadata Tests ----------------

# Positive test: Valid data initialization
def test_artefact_metadata_valid_data():
    now = datetime.now()
    meta = ArtefactMetadata(
        id=1,
        source="confluence",
        type="page",
        artefact_id="abc123",
        artefact_title="Test Page",
        web_url="http://example.com",
        last_modified_date=now,
        properties={"author": "John"},
        associated_artefacts=["doc1", "doc2"]
    )
    assert meta.id == 1
    assert meta.source == "confluence"
    assert meta.type == "page"
    assert meta.artefact_id == "abc123"
    assert meta.artefact_title == "Test Page"
    assert meta.web_url == "http://example.com"
    assert meta.last_modified_date == now
    assert meta.properties == {"author": "John"}
    assert meta.associated_artefacts == ["doc1", "doc2"]

# Negative test: Invalid last_modified_date type
def test_artefact_metadata_invalid_last_modified_date():
    with pytest.raises(ValueError):
        ArtefactMetadata(last_modified_date="not-a-date")
