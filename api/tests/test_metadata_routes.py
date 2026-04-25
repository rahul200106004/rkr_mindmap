from fastapi.testclient import TestClient
from fastapi import FastAPI
from metadata.routes import router
import pytest
from conftest import override_auth
from dependencies import azure_auth_scheme

app = FastAPI()
app.include_router(router)

client = TestClient(app)

# Use centralized authentication override
app.dependency_overrides[azure_auth_scheme] = override_auth

def test_create_artefact_metadata(monkeypatch):
    def mock_add_metadata(request):
        return 123
    monkeypatch.setattr("metadata.routes.db_context.add_metadata", mock_add_metadata)

    response = client.post("/artefacts/metadata", json={
        "source": "source1",
        "type": "type1",
        "artefact_id": "id1",
        "artefact_title": "title",
        "web_url": "http://url",
        "last_modified_date": "2023-01-01",
        "properties": {},
        # Fix: associated_artefacts should be a list, not a dict
        "associated_artefacts": []
    })
    assert response.status_code == 200
    assert response.json() == {"metadata_id": 123}

def test_get_artefact_metadata_missing_params():
    response = client.get("/artefacts/metadata")
    assert response.status_code == 400

def test_get_artefact_metadata(monkeypatch):
    def mock_get_metadata(source, artefact_id):
        return {
            "id": 1,
            "source": source,
            "type": "type1",
            "artefact_id": artefact_id,
            "artefact_title": "title",
            "web_url": "http://url",
            "last_modified_date": "2023-01-01",
            "properties": {},
            # Fix: associated_artefacts should be a list, not a dict
            "associated_artefacts": []
        }
    monkeypatch.setattr("metadata.routes.db_context.get_metadata", mock_get_metadata)

    response = client.get("/artefacts/metadata?source=source1&artefact_id=id1")
    assert response.status_code == 200
    json_data = response.json()
    assert json_data["source"] == "source1"
    assert json_data["artefact_id"] == "id1"

def test_update_artefact_metadata_invalid():
    response = client.post("/artefacts/metadata/0", json={"last_modified_date": "2023-01-01"})
    assert response.status_code == 400

def test_update_artefact_metadata(monkeypatch):
    def mock_update_metadata(id, last_modified_date):
        pass
    monkeypatch.setattr("metadata.routes.db_context.update_metadata_modified_date", mock_update_metadata)

    response = client.post("/artefacts/metadata/1", json={"last_modified_date": "2023-01-01"})
    assert response.status_code == 200
    assert response.json() == {"metadata_id": 1}
