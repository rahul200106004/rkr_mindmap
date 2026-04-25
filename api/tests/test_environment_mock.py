"""
Environment variable mocking utility for all test files
This module provides a standardized way to mock environment variables
for all test files that require them.
"""

import pytest
from unittest.mock import patch
import os

# Standard mock environment variables for all tests
STANDARD_MOCK_ENV_VARS = {
    # Database configuration
    'DB_SERVER': 'mock-server',
    'DB_NAME': 'mock-database',
    'DB_USERNAME': 'mock-user',
    'DB_PASSWORD': 'mock-password',
    'DB_DRIVER': 'mock-driver',
    'DB_PORT': '1433',
    'DB_CONNECTION_TIMEOUT': '30',
    
    # Azure/OpenAI configuration
    'AZURE_OPENAI_ENDPOINT': 'https://mock-openai.azure.com',
    'AZURE_OPENAI_KEY': 'mock-key',
    'AZURE_OPENAI_CHAT_MODEL': 'mock-chat-model',
    'AZURE_OPENAI_CHAT_MODEL_API_VERSION': '2023-05-15',
    'AZURE_OPENAI_EMBEDDING_MODEL': 'mock-embedding-model',
    'AZURE_OPENAI_EMBEDDING_API_VERSION': '2023-05-15',
    'AZURE_SQL_CONNECTIONSTRING': 'Server=mock-server;Database=mock-db;User Id=mock-user;Password=mock-password;',
    
    # Azure AD configuration
    'AZURE_AD_CLIENT_ID': 'mock-client-id',
    'AZURE_AD_CLIENT_SECRET': 'mock-client-secret',
    'AZURE_AD_TENANT_ID': 'mock-tenant-id',
    'AZURE_AD_SPA_CLIENT_ID': 'mock-spa-client-id',
    'AZURE_AD_SCOPE': 'mock-scope',
    'AZURE_AD_SCOPE_DESCRIPTION': 'mock-scope-description',
    'AZURE_USER_ID_CLAIM': 'mock-user-claim',
    
    # Azure AI Search
    'AZURE_AI_SEARCH_NAME': 'mock-search-name',
    'AZURE_AI_SEARCH_KEY': 'mock-search-key',
    'AZURE_AI_SEARCH_INDEX': 'mock-search-index',
    'AI_SOURCES': 'servicenow;confluence;sharepoint;test;travel',
    'DEFAULT_AI_SOURCES': 'servicenow;sharepoint',
    
    # Development settings
    'IS_DEVELOPMENT': 'Y',
    'ALLOWED_ORIGINS': '*',
    
    # Git/ADO tokens
    'GIT_TOKEN': 'mock-git-token',
    'GIT_ORGS': 'mock-git-orgs',
    'ADO_AZURE_TOKEN': 'mock-ado-token',
    'ADO_AZURE_ORGS': 'mock-ado-orgs',
    
    # Test variables
    'TEST_VAR': 'test-value',
    'MISSING_VAR': 'missing-value',

    # EAM API
    'EAM_API_URL': 'https://mock-eam.uniper.energy',
    'EAM_API_KEY': 'mock-ado-token',
    
    # Application Insights - Proper format for Azure Monitor
    'APPLICATIONINSIGHTS_CONNECTION_STRING': 'InstrumentationKey=00000000-0000-0000-0000-000000000000;IngestionEndpoint=https://mock.in.applicationinsights.azure.com/;LiveEndpoint=https://mock.livediagnostics.monitor.azure.com/',
}

@pytest.fixture(autouse=True)
def mock_all_environments():
    """Mock all environment variables for all tests"""
    with patch.dict(os.environ, STANDARD_MOCK_ENV_VARS):
        yield

def get_mock_env_var(key, default=None):
    """Helper function to get mocked environment variables"""
    return STANDARD_MOCK_ENV_VARS.get(key, default)
