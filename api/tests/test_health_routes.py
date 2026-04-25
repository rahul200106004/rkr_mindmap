from fastapi.testclient import TestClient
from fastapi import FastAPI
from health.routes import router
import pytest
from conftest import override_auth
from dependencies import azure_auth_scheme

app = FastAPI()
app.include_router(router)

client = TestClient(app)

# Use centralized authentication override
app.dependency_overrides[azure_auth_scheme] = override_auth

def test_healthcheck():
    response = client.get("/health")
    assert response.status_code == 200
    json_data = response.json()
    assert json_data["status"] == "ok"
    assert "at" in json_data
