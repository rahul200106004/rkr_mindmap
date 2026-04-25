"""
Pytest configuration file to automatically load mock environment variables
"""
import os
import sys
import pytest
from unittest.mock import MagicMock, patch
from tests.test_environment_mock import STANDARD_MOCK_ENV_VARS

# Global mock for pyodbc to avoid ODBC driver issues in CI
def pytest_configure(config):
    """Configure pytest with mock environment variables and pyodbc mocking."""
    # Set up mock environment variables for all tests
    for key, value in STANDARD_MOCK_ENV_VARS.items():
        os.environ[key] = value
    
    # Mock pyodbc globally for all tests
    mock_pyodbc = MagicMock()
    mock_pyodbc.connect = MagicMock()
    mock_pyodbc.Connection = MagicMock()
    mock_pyodbc.Cursor = MagicMock()
    
    # Create mock pyodbc module
    sys.modules['pyodbc'] = mock_pyodbc

def pytest_unconfigure(config):
    """Clean up environment variables after tests complete."""
    from tests.test_environment_mock import STANDARD_MOCK_ENV_VARS
    for key in STANDARD_MOCK_ENV_VARS.keys():
        os.environ.pop(key, None)

@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """Ensure environment variables are set and pyodbc is mocked for the entire test session."""
    original_env = dict(os.environ)
    
    # Set mock environment variables
    for key, value in STANDARD_MOCK_ENV_VARS.items():
        os.environ[key] = value
    
    # Mock pyodbc for the entire session
    with patch('pyodbc.connect') as mock_connect, \
         patch('pyodbc.Connection') as mock_connection, \
         patch('pyodbc.Cursor') as mock_cursor:
        
        # Configure mock behavior
        mock_connection.return_value = MagicMock()
        mock_cursor.return_value = MagicMock()
        mock_connect.return_value = mock_connection.return_value
        
        yield
    
    # Restore original environment
    os.environ.clear()
    os.environ.update(original_env)

@pytest.fixture
def mock_db_connection():
    """Provide a mock database connection for tests that need it."""
    mock_conn = MagicMock()
    mock_cursor = MagicMock()
    mock_conn.cursor.return_value = mock_cursor
    return mock_conn, mock_cursor

@pytest.fixture(autouse=True)
def mock_pyodbc_dependencies():
    """Automatically mock pyodbc dependencies for all tests."""
    with patch('pyodbc.connect') as mock_connect, \
         patch('pyodbc.Connection') as mock_connection, \
         patch('pyodbc.Cursor') as mock_cursor:
        
        # Configure mock behavior
        mock_connection.return_value = MagicMock()
        mock_cursor.return_value = MagicMock()
        mock_connect.return_value = mock_connection.return_value
        
        yield

# Authentication override for testing
def override_auth():
    """Override authentication dependency for testing purposes."""
    return {"sub": "test_user", "oid": "test_oid", "preferred_username": "test@example.com"}

@pytest.fixture
def auth_override():
    """Provide authentication override for tests."""
    return override_auth

@pytest.fixture
def test_client_with_auth():
    """Provide a TestClient with authentication override applied."""
    from fastapi.testclient import TestClient
    from dependencies import azure_auth_scheme
    
    def create_test_client(app):
        client = TestClient(app)
        app.dependency_overrides[azure_auth_scheme] = override_auth
        return client
    
    return create_test_client
