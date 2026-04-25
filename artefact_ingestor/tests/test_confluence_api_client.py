import pytest
from unittest.mock import patch, MagicMock
from sources.confluence.confluence_api_client import ConfluenceApiClient

# Fixture to initialize the client
@pytest.fixture
def client():
    return ConfluenceApiClient()

# Test initialization with mocked config values
def test_initialization_with_mocked_config():
    with patch('sources.confluence.confluence_api_client.CONFLUENCE_BASE_URL', 'https://dummy-url.com'), \
         patch('sources.confluence.confluence_api_client.CONFLUENCE_TOKEN', 'dummy-token'):
        client = ConfluenceApiClient()
        assert client.base_url == 'https://dummy-url.com'
        assert client.token == 'dummy-token'

# Positive test case for api_call
@patch('sources.confluence.confluence_api_client.requests.get')
def test_api_call_success(mock_get, client):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"key": "value"}
    mock_get.return_value = mock_response

    response = client.api_call("https://dummy-url.com")
    assert response == {"key": "value"}

# Negative test case for api_call
@patch('sources.confluence.confluence_api_client.requests.get')
def test_api_call_failure(mock_get, client):
    mock_response = MagicMock()
    mock_response.status_code = 404
    mock_get.return_value = mock_response

    with pytest.raises(Exception, match="Unable to connect to comfluence api"):
        client.api_call("https://dummy-url.com")

# Positive test case for get_all_spaces
@patch.object(ConfluenceApiClient, 'api_call')
def test_get_all_spaces(mock_api_call, client):
    mock_api_call.side_effect = [
        {"results": [{"name": "Space1", "key": "S1"}], "_links": {"next": "/next"}},
        {"results": [{"name": "Space2", "key": "S2"}], "_links": {}}
    ]
    spaces = client.get_all_spaces()
    assert len(spaces) == 2
    assert spaces[0]["space_name"] == "Space1"
    assert spaces[1]["space_key"] == "S2"

# Negative test case for get_all_spaces
@patch.object(ConfluenceApiClient, 'api_call')
def test_get_all_spaces_error(mock_api_call, client):
    mock_api_call.side_effect = Exception("API failure")
    with pytest.raises(Exception, match="API failure"):
        client.get_all_spaces()

# Positive test case for get_all_pages
@patch.object(ConfluenceApiClient, 'api_call')
def test_get_all_pages(mock_api_call, client):
    mock_api_call.return_value = {
        "results": [{
            "title": "Page1",
            "id": "1",
            "version": {"when": "2023-07-25T10:00:00.000+0000"},
            "_links": {"webui": "/page1"}
        }],
        "_links": {}
    }
    pages = client.get_all_pages("SPACE")
    assert len(pages) == 1
    assert pages[0]["title"] == "Page1"
    assert "lastModified" in pages[0]

# Negative test case for get_all_pages
@patch.object(ConfluenceApiClient, 'api_call')
def test_get_all_pages_error(mock_api_call, client):
    mock_api_call.side_effect = Exception("API failure")
    with pytest.raises(Exception, match="API failure"):
        client.get_all_pages("SPACE")

# Positive test case for fetch_page_content
@patch.object(ConfluenceApiClient, 'api_call')
def test_fetch_page_content(mock_api_call, client):
    mock_api_call.return_value = {
        "body": {
            "view": {
                "value": "&amp;lt;p&amp;gt;Page content&amp;lt;/p&amp;gt;"
            }
        }
    }
    content = client.fetch_page_content("123")
    assert content == "&amp;lt;p&amp;gt;Page content&amp;lt;/p&amp;gt;"

# Negative test case for fetch_page_content
@patch.object(ConfluenceApiClient, 'api_call')
def test_fetch_page_content_missing_keys(mock_api_call, client):
    mock_api_call.return_value = {}
    with pytest.raises(KeyError):
        client.fetch_page_content("123")
