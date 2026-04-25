import pytest
from unittest.mock import patch, MagicMock
from search.azure_ado_search import AzureADOSearch
from search.schemas import SearchResults

# Positive test for API GET method
@patch("search.azure_ado_search.requests.get")
@patch("search.azure_ado_search.requests.post")
def test_call_api_get_success(mock_post, mock_get):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"key": "value"}
    mock_get.return_value = mock_response

    ado_search = AzureADOSearch()
    response = ado_search.call_api("http://testurl", "get")
    assert response.json() == {"key": "value"}

# Negative test for API GET method
@patch("search.azure_ado_search.requests.get")
def test_call_api_get_failure(mock_get):
    mock_response = MagicMock()
    mock_response.status_code = 400
    mock_response.text = "error"
    mock_get.return_value = mock_response

    ado_search = AzureADOSearch()
    with pytest.raises(Exception):
        ado_search.call_api("http://testurl", "get")

# Positive test for API POST method
@patch("search.azure_ado_search.requests.post")
def test_call_api_post_success(mock_post):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"key": "value"}
    mock_post.return_value = mock_response

    ado_search = AzureADOSearch()
    response = ado_search.call_api("http://testurl", "post", payload={"data": 1})
    assert response.json() == {"key": "value"}

# Negative test for API POST method
@patch("search.azure_ado_search.requests.post")
def test_call_api_post_failure(mock_post):
    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.text = "error"
    mock_post.return_value = mock_response

    ado_search = AzureADOSearch()
    with pytest.raises(Exception):
        ado_search.call_api("http://testurl", "post", payload={"data": 1})

# Boundary test for response mapping
def test_map_to_ado_response():
    ado_search = AzureADOSearch()
    result = ado_search._map_to_ado_response("http://url", "content")
    assert result.web_url == "http://url"
    assert result.content == "content"
    assert result.source == "azure_ado"

