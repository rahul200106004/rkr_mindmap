import sys
import os
from unittest.mock import MagicMock

# CRITICAL: Mock pyodbc BEFORE any other imports that might use it
sys.modules['pyodbc'] = MagicMock()
# CRITICAL: Set environment variables BEFORE any imports that need them
# This must happen at module level, not in a fixture, because imports happen during collection
test_env_vars = {
    "IS_DEVELOPMENT": "Y",
    "AZURE_SQL_CONNECTIONSTRING": "Server=test;Database=test;",
    "AZURE_STORAGE_CONNECTIONSTRING": "DefaultEndpointsProtocol=https;AccountName=test;",
    "AZURE_STORAGE_ACCOUNT_NAME": "test-storage",
    "AZURE_STORAGE_CONTAINER_NAME": "test-container",
    "AZURE_STORAGE_ARTEFACT_LOAD_QUEUE_NAME": "test-queue",
    # ServiceNow Specific Configurations
    "SERVICENOW_BASE_URL": "https://test-servicenow.com",
    "SERVICENOW_SUBSCRIPTION_KEY": "test-servicenow-key",
    "SERVICENOW_CONVERT_IMAGES": "true",
    "SERVICENOW_ARTICLES_TO_INGEST": "all",
    "SERVICENOW_UI_BASE_URL": "https://test-servicenow-ui.com",
    "SERVICENOW_INGEST_VIDEOS": "true",
    "SERVICENOW_INGEST_ATTACHMENTS": "true",
    # SharePoint Specific Configurations
    "AZURE_TENANT_ID": "test-tenant-id",
    "SHAREPOINT_AZURE_CLIENT_ID": "test-sharepoint-client-id",
    "SHAREPOINT_AZURE_CLIENT_SECRET": "test-sharepoint-client-secret",
    # Confluence Specific Configurations
    "CONFLUENCE_BASE_URL": "https://test-confluence.com",
    "CONFLUENCE_TOKEN": "test-confluence-token",
    "CONFLUENCE_PAGES_TO_INGEST": "all",
    # Enable Flags
    "ENABLE_SERVICENOW_INGESTION": "true",
    "ENABLE_CONFLUENCE_INGESTION": "true",
    "ENABLE_SHAREPOINT_INGESTION": "true",
}

# Set environment variables immediately (not in a fixture)
for key, value in test_env_vars.items():
    if key not in os.environ:
        os.environ[key] = value

# Now safe to import pytest and other modules
import pytest
pytest_plugins = ('pytest_asyncio',)
from datetime import datetime
