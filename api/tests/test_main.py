from fastapi.testclient import TestClient
import main
from conftest import override_auth
from dependencies import azure_auth_scheme

client = TestClient(main.app)

def test_app_starts():
    response = client.get("/")
    # Since no root route is defined, expect 404
    assert response.status_code == 404

def test_docs_available_in_development():
    # This test assumes IS_DEVELOPMENT is "Y" for docs to be available
    if main.IS_DEVELOPMENT == "Y":
        response = client.get("/docs")
        assert response.status_code == 200
        response = client.get("/redoc")
        assert response.status_code == 200
    else:
        # Docs should not be available
        response = client.get("/docs")
        assert response.status_code == 404
        response = client.get("/redoc")
        assert response.status_code == 404

# Apply centralized authentication override
main.app.dependency_overrides[azure_auth_scheme] = override_auth
