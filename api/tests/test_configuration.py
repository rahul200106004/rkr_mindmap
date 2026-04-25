import os
import pytest
from unittest.mock import patch
import configuration
from tests.test_environment_mock import STANDARD_MOCK_ENV_VARS

@pytest.fixture(autouse=True)
def mock_environment():
    """Mock environment variables for all tests"""
    with patch.dict(os.environ, STANDARD_MOCK_ENV_VARS):
        yield

# Positive test for existing environment variable retrieval
def test_get_env_variable_existing():
    # Test retrieving an existing environment variable
    assert configuration.get_env_variable("TEST_VAR") == "test-value"

# Negative test for missing environment variable retrieval
def test_get_env_variable_missing():
    # Test that missing environment variable raises EnvironmentError
    with patch.dict(os.environ, {}, clear=True):
        with pytest.raises(EnvironmentError) as excinfo:
            configuration.get_env_variable("MISSING_VAR")
        assert "Environment variable MISSING_VAR not set" in str(excinfo.value)

def test_constants():
    # Test that constants are loaded from environment variables
    # The environment variables are already mocked by the fixture
    
    # Reload configuration module to pick up new env vars
    import importlib
    importlib.reload(configuration)

    assert configuration.AZURE_OPENAI_ENDPOINT == "https://mock-openai.azure.com"
    assert configuration.AZURE_OPENAI_KEY == "mock-key"
    assert configuration.AZURE_OPENAI_CHAT_MODEL == "mock-chat-model"
    assert configuration.AZURE_OPENAI_CHAT_MODEL_API_VERSION == "2023-05-15"
    assert configuration.AZURE_OPENAI_EMBEDDING_MODEL == "mock-embedding-model"
    assert configuration.AZURE_OPENAI_EMBEDDING_API_VERSION == "2023-05-15"
    assert configuration.AZURE_SQL_CONNECTIONSTRING == "Server=mock-server;Database=mock-db;User Id=mock-user;Password=mock-password;"
    assert configuration.IS_DEVELOPMENT == "Y"
    assert configuration.GITHUB_TOKEN == "mock-git-token"
    assert configuration.GITHUB_ORGS == "mock-git-orgs"
    assert configuration.ADO_AZURE_TOKEN == "mock-ado-token"
    assert configuration.ADO_AZURE_ORGS == "mock-ado-orgs"
    assert configuration.ALLOWED_ORIGINS == "*"
    assert configuration.AZURE_AD_SPA_CLIENT_ID == "mock-spa-client-id"
    assert configuration.AZURE_AD_CLIENT_ID == "mock-client-id"
    assert configuration.AZURE_AD_CLIENT_SECRET == "mock-client-secret"
    assert configuration.AZURE_AD_TENANT_ID == "mock-tenant-id"
    assert configuration.AZURE_AD_SCOPE == "mock-scope"
    assert configuration.AZURE_AD_SCOPE_DESCRIPTION == "mock-scope-description"
    assert configuration.AZURE_USER_ID_CLAIM == "mock-user-claim"
    assert configuration.AZURE_AI_SEARCH_NAME == "mock-search-name"
    assert configuration.AZURE_AI_SEARCH_KEY == "mock-search-key"
    assert configuration.AZURE_AI_SEARCH_INDEX == "mock-search-index"
    assert configuration.AI_SOURCES == "servicenow;confluence;sharepoint;test;travel"
