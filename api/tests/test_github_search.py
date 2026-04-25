import pytest
from unittest.mock import patch, MagicMock
from search.github_search import GithubSearch
from search.schemas import SearchResults

# Positive test for GitHub API call success
@patch("search.github_search.requests.get")
def test_call_github_api_success(mock_get):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"key": "value"}
    mock_get.return_value = mock_response

    github_search = GithubSearch()
    response = github_search.call_github_api("http://testurl")
    assert response.json() == {"key": "value"}

# Negative test for GitHub API call failure
@patch("search.github_search.requests.get")
def test_call_github_api_failure(mock_get):
    mock_response = MagicMock()
    mock_response.status_code = 404
    mock_response.text = "error"
    mock_get.return_value = mock_response

    github_search = GithubSearch()
    with pytest.raises(Exception):
        github_search.call_github_api("http://testurl")

# Positive test for fetching file content success
@patch("search.github_search.GithubSearch.call_github_api")
def test_fetch_file_content_success(mock_call_api):
    mock_call_api.return_value.json.return_value = {"content": "dGVzdA=="}  # base64 for 'test'
    github_search = GithubSearch()
    content = github_search.fetch_file_content(file_path="file.md", repo="repo", org="org")
    assert content == "test"

# Negative test for fetching file content with no content
@patch("search.github_search.GithubSearch.call_github_api")
def test_fetch_file_content_no_content(mock_call_api):
    mock_call_api.return_value.json.return_value = {}
    github_search = GithubSearch()
    content = github_search.fetch_file_content(file_path="file.md", repo="repo", org="org")
    assert content is None

# Negative test for fetching file content with decode error
@patch("search.github_search.GithubSearch.call_github_api")
def test_fetch_file_content_decode_error(mock_call_api):
    mock_call_api.return_value.json.return_value = {"content": "!!!invalidbase64!!!"}
    github_search = GithubSearch()
    content = github_search.fetch_file_content(file_path="file.md", repo="repo", org="org")
    assert content is None

