import sys
import os
from unittest.mock import MagicMock

# CRITICAL: Mock pyodbc BEFORE any other imports that might use it
sys.modules['pyodbc'] = MagicMock()
pytest_plugins = ('pytest_asyncio',)
# CRITICAL: Set environment variables BEFORE any imports that need them
# This must happen at module level, not in a fixture, because imports happen during collection
test_env_vars = {
    "IS_DEVELOPMENT": "Y",
    "AZURE_SQL_CONNECTIONSTRING": "Server=test;Database=test;",
    "AZURE_STORAGE_CONNECTIONSTRING": "DefaultEndpointsProtocol=https;AccountName=test;",
    "AZURE_STORAGE_ACCOUNT_NAME": "test-storage",
    "AZURE_STORAGE_CONTAINER_NAME": "test-container",
    "AZURE_STORAGE_ARTEFACT_LOAD_QUEUE_NAME": "test-queue",
    "AZURE_AI_SEARCH_NAME": "test-search",
    "AZURE_AI_SEARCH_INDEX": "test-index",
    "AZURE_AI_SEARCH_KEY": "test-search-key",
    "CHUNK_SIZE": "512",
    "CHUNK_OVERLAP": "50",
    "AZURE_OPENAI_ENDPOINT": "https://test.openai.azure.com/",
    "AZURE_OPENAI_KEY": "test-key",
    "AZURE_OPENAI_EMBEDDING_MODEL": "text-embedding-ada-002",
    "AZURE_OPENAI_EMBEDDING_API_VERSION": "2023-05-15",
    "AZURE_OPENAI_CHAT_MODEL": "gpt-4",
    "AZURE_OPENAI_CHAT_API_VERSION": "2023-05-15",
    "API_URL": "https://test-api.com",
    "AZURE_SPEECH_KEY": "test-speech-key",
    "AZURE_SPEECH_REGION": "eastus",
    "DEFAULT_FILE_TYPES": ".txt,.md,.csv",
    "IMAGE_FILE_TYPES": ".jpg,.png,.jpeg,.gif",
    "VIDEO_FILE_TYPES": ".mp4,.avi,.mov",
}

# Set environment variables immediately (not in a fixture)
for key, value in test_env_vars.items():
    if key not in os.environ:
        os.environ[key] = value

# Now safe to import pytest and other modules
import pytest
from datetime import datetime
