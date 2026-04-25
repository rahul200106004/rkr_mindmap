import pytest
import sys
import threading
from unittest.mock import patch, MagicMock, Mock
from sources.sharepoint.common.fetch_permitted_users import (
    get_graph_token,
    get_aad_id_for_email,
    get_aad_group_id_by_name,
    get_azure_object_id_from_login_name,
    clear_permissions_cache,
    process_group_member,
    fetch_permitted_users,
    get_documents_permissions,
    get_page_permissions,
    _group_cache,
    _user_email_cache,
    _group_cache_lock,
    _user_cache_lock
)


@pytest.fixture(autouse=True)
def reset_caches():
    """Reset caches before each test to ensure test isolation."""
    clear_permissions_cache()
    yield
    clear_permissions_cache()


@pytest.fixture
def mock_config(monkeypatch):
    """Mock configuration values."""
    monkeypatch.setattr("sources.sharepoint.common.fetch_permitted_users.SHAREPOINT_AZURE_TENANT_ID", "mock-tenant-id")
    monkeypatch.setattr("sources.sharepoint.common.fetch_permitted_users.SHAREPOINT_AZURE_CLIENT_ID", "mock-client-id")
    monkeypatch.setattr("sources.sharepoint.common.fetch_permitted_users.SHAREPOINT_AZURE_CLIENT_SECRET", "mock-client-secret")


@pytest.fixture
def mock_msal_app():
    """Mock MSAL application for token acquisition."""
    with patch("sources.sharepoint.common.fetch_permitted_users.msal.ConfidentialClientApplication") as mock_app:
        mock_instance = mock_app.return_value
        mock_instance.acquire_token_for_client.return_value = {
            "access_token": "mock_access_token"
        }
        yield mock_instance


@pytest.fixture
def mock_requests():
    """Mock requests module for Graph API calls."""
    with patch("sources.sharepoint.common.fetch_permitted_users.requests") as mock_req:
        yield mock_req


@pytest.fixture
def mock_client_context():
    """Mock SharePoint ClientContext."""
    with patch("sources.sharepoint.common.fetch_permitted_users.ClientContext") as mock_ctx:
        yield mock_ctx


@pytest.fixture
def mock_client_credential():
    """Mock ClientCredential."""
    with patch("sources.sharepoint.common.fetch_permitted_users.ClientCredential") as mock_cred:
        yield mock_cred


# ===== Tests for get_graph_token =====
def test_get_graph_token_success(mock_config, mock_msal_app):
    token = get_graph_token("tenant-id", "client-id", "client-secret")
    assert token == "mock_access_token"
    mock_msal_app.acquire_token_for_client.assert_called_once_with(
        scopes=["https://graph.microsoft.com/.default"]
    )


def test_get_graph_token_failure(mock_config):
    with patch("sources.sharepoint.common.fetch_permitted_users.msal.ConfidentialClientApplication") as mock_app:
        mock_instance = mock_app.return_value
        mock_instance.acquire_token_for_client.return_value = {
            "error": "invalid_client",
            "error_description": "Client authentication failed"
        }
        with pytest.raises(RuntimeError, match="Token acquisition failed"):
            get_graph_token("tenant-id", "client-id", "client-secret")


# ===== Tests for get_aad_id_for_email =====
def test_get_aad_id_for_email_success(mock_requests):
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "value": [{"id": "user-id-123", "mail": "test@example.com"}]
    }
    mock_requests.get.return_value = mock_response
    
    user_id = get_aad_id_for_email("mock_token", "test@example.com")
    assert user_id == "user-id-123"
    
    # Verify caching
    with _user_cache_lock:
        assert "test@example.com" in _user_email_cache
        assert _user_email_cache["test@example.com"] == "user-id-123"


def test_get_aad_id_for_email_cached(mock_requests):
    # Pre-populate cache
    with _user_cache_lock:
        _user_email_cache["cached@example.com"] = "cached-user-id"
    
    user_id = get_aad_id_for_email("mock_token", "cached@example.com")
    assert user_id == "cached-user-id"
    
    # Verify no API call was made
    mock_requests.get.assert_not_called()


def test_get_aad_id_for_email_not_found(mock_requests):
    mock_response = Mock()
    mock_response.status_code = 404
    mock_requests.get.return_value = mock_response
    
    user_id = get_aad_id_for_email("mock_token", "notfound@example.com")
    assert user_id is None
    
    # Verify not cached (negative results are not cached)
    with _user_cache_lock:
        assert "notfound@example.com" not in _user_email_cache


def test_get_aad_id_for_email_transient_error(mock_requests):
    mock_response = Mock()
    mock_response.status_code = 429
    mock_response.text = "Too many requests"
    mock_requests.get.return_value = mock_response
    
    user_id = get_aad_id_for_email("mock_token", "test@example.com")
    assert user_id is None
    
    # Verify not cached
    with _user_cache_lock:
        assert "test@example.com" not in _user_email_cache


def test_get_aad_id_for_email_service_unavailable(mock_requests):
    mock_response = Mock()
    mock_response.status_code = 503
    mock_response.text = "Service unavailable"
    mock_requests.get.return_value = mock_response
    
    user_id = get_aad_id_for_email("mock_token", "test@example.com")
    assert user_id is None


def test_get_aad_id_for_email_empty_result(mock_requests):
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"value": []}
    mock_requests.get.return_value = mock_response
    
    user_id = get_aad_id_for_email("mock_token", "test@example.com")
    assert user_id is None


def test_get_aad_id_for_email_api_error(mock_requests):
    mock_response = Mock()
    mock_response.status_code = 500
    mock_response.text = "Internal server error"
    mock_requests.get.return_value = mock_response
    
    user_id = get_aad_id_for_email("mock_token", "test@example.com")
    assert user_id is None


# ===== Tests for get_aad_group_id_by_name =====
def test_get_aad_group_id_by_name_success(mock_requests):
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "value": [{"id": "group-id-123", "displayName": "Test Group"}]
    }
    mock_requests.get.return_value = mock_response
    
    group_id = get_aad_group_id_by_name("mock_token", "Test Group")
    assert group_id == "group-id-123"


def test_get_aad_group_id_by_name_not_found(mock_requests):
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"value": []}
    mock_requests.get.return_value = mock_response
    
    group_id = get_aad_group_id_by_name("mock_token", "NonExistent Group")
    assert group_id is None


def test_get_aad_group_id_by_name_api_error(mock_requests):
    mock_response = Mock()
    mock_response.status_code = 500
    mock_response.text = "Internal server error"
    mock_requests.get.return_value = mock_response
    
    group_id = get_aad_group_id_by_name("mock_token", "Test Group")
    assert group_id is None


# ===== Tests for get_azure_object_id_from_login_name =====
def test_get_azure_object_id_from_login_name_valid():
    login_name = "c:0o.c|federateddirectoryclaimprovider|abc-123-def-456"
    object_id = get_azure_object_id_from_login_name(login_name)
    assert object_id == "abc-123-def-456"


def test_get_azure_object_id_from_login_name_invalid_format():
    login_name = "i:0#.f|membership|user@example.com"
    object_id = get_azure_object_id_from_login_name(login_name)
    assert object_id is None


def test_get_azure_object_id_from_login_name_none():
    object_id = get_azure_object_id_from_login_name(None)
    assert object_id is None


def test_get_azure_object_id_from_login_name_empty():
    object_id = get_azure_object_id_from_login_name("")
    assert object_id is None


# ===== Tests for clear_permissions_cache =====
def test_clear_permissions_cache():
    # Populate caches
    with _group_cache_lock:
        _group_cache["group1"] = {"group_name": "Test Group"}
    with _user_cache_lock:
        _user_email_cache["user@example.com"] = "user-id"
    
    # Clear caches
    clear_permissions_cache()
    
    # Verify caches are empty
    with _group_cache_lock:
        assert len(_group_cache) == 0
    with _user_cache_lock:
        assert len(_user_email_cache) == 0


# ===== Tests for process_group_member =====
def test_process_group_member_limited_access_system_group():
    mock_member = Mock()
    mock_member.title = "Limited Access System Group"
    mock_member.id = 123
    
    result = process_group_member(mock_member, None, None)
    assert result is None


def test_process_group_member_limited_access_case_insensitive():
    mock_member = Mock()
    mock_member.title = "  limited access system group  "
    mock_member.id = 123
    
    result = process_group_member(mock_member, None, None)
    assert result is None


def test_process_group_member_cached():
    # Pre-populate cache
    cached_group_info = {
        "group_name": "Cached Group",
        "group_id": "456",
        "members": []
    }
    with _group_cache_lock:
        _group_cache["456"] = cached_group_info
    
    mock_member = Mock()
    mock_member.title = "Cached Group"
    mock_member.id = 456
    
    result = process_group_member(mock_member, None, None)
    assert result == cached_group_info


def test_process_group_member_sharepoint_group_success(mock_requests):
    mock_member = Mock()
    mock_member.title = "Test SharePoint Group"
    mock_member.id = 789
    
    mock_ctx = Mock()
    mock_user1 = Mock()
    mock_user1.title = "User One"
    mock_user1.email = "user1@example.com"
    
    mock_user2 = Mock()
    mock_user2.title = "User Two"
    mock_user2.email = "user2@example.com"
    
    mock_group_users = [mock_user1, mock_user2]
    
    mock_query_result = Mock()
    mock_query_result.execute_query.return_value = mock_group_users
    
    mock_users = Mock()
    mock_users.get.return_value = mock_query_result
    
    mock_site_group = Mock()
    mock_site_group.users = mock_users
    
    mock_site_groups = Mock()
    mock_site_groups.get_by_id.return_value = mock_site_group
    
    mock_ctx.web.site_groups = mock_site_groups
    
    # Mock get_aad_id_for_email
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "value": [{"id": "user-id-123"}]
    }
    mock_requests.get.return_value = mock_response
    
    result = process_group_member(mock_member, mock_ctx, "mock_token")
    
    assert result is not None
    assert result["group_name"] == "Test SharePoint Group"
    assert result["group_id"] == "789"
    assert len(result["members"]) == 2
    
    # Verify cached
    with _group_cache_lock:
        assert "789" in _group_cache


def test_process_group_member_everyone_except_external():
    mock_member = Mock()
    mock_member.title = "Company Users"
    mock_member.id = 999
    
    mock_ctx = Mock()
    mock_everyone = Mock()
    mock_everyone.title = "Everyone except external users"
    mock_everyone.email = ""
    
    mock_group_users = [mock_everyone]
    
    mock_query_result = Mock()
    mock_query_result.execute_query.return_value = mock_group_users
    
    mock_users = Mock()
    mock_users.get.return_value = mock_query_result
    
    mock_site_group = Mock()
    mock_site_group.users = mock_users
    
    mock_site_groups = Mock()
    mock_site_groups.get_by_id.return_value = mock_site_group
    
    mock_ctx.web.site_groups = mock_site_groups
    
    result = process_group_member(mock_member, mock_ctx, "mock_token")
    
    assert result is not None
    assert result["group_name"] == "Company Users"
    assert len(result["members"]) == 1
    assert result["members"][0]["name"] == "Everyone except external users"
    assert result["members"][0]["type"] == "built_in_group"


def test_process_group_member_azure_ad_group():
    mock_member = Mock()
    mock_member.title = "Azure AD Group"
    mock_member.id = 111
    mock_member.login_name = "c:0o.c|federateddirectoryclaimprovider|azure-group-id-123"
    
    mock_ctx = Mock()
    mock_site_groups = Mock()
    mock_site_groups.get_by_id.side_effect = Exception("Not a SharePoint group")
    mock_ctx.web.site_groups = mock_site_groups
    
    result = process_group_member(mock_member, mock_ctx, "mock_token")
    
    assert result is not None
    assert result["group_name"] == "Azure AD Group"
    assert result["group_id"] == "azure-group-id-123"
    assert result["group_type"] == "azure_ad"
    assert result["members"] == []


def test_process_group_member_non_azure_ad_group_fallback():
    mock_member = Mock()
    mock_member.title = "Other Group"
    mock_member.id = 222
    mock_member.login_name = "i:0#.f|membership|group"
    
    mock_ctx = Mock()
    mock_site_groups = Mock()
    mock_site_groups.get_by_id.side_effect = Exception("Not a SharePoint group")
    mock_ctx.web.site_groups = mock_site_groups
    
    result = process_group_member(mock_member, mock_ctx, "mock_token")
    
    assert result is not None
    assert result["group_name"] == "Other Group"
    assert result["group_id"] == "222"
    assert result["members"] == []


# ===== Tests for fetch_permitted_users =====
def test_fetch_permitted_users_with_user(mock_config, mock_msal_app, mock_requests):
    mock_item = Mock()
    mock_item.properties = {"FileLeafRef": "test_document.docx"}
    
    mock_user_member = Mock()
    mock_user_member.principal_type = 1
    mock_user_member.title = "Test User"
    mock_user_member.id = 333
    
    mock_assignment = Mock()
    mock_assignment.member = mock_user_member
    
    mock_role_assignments = [mock_assignment]
    
    mock_query_result = Mock()
    mock_query_result.execute_query.return_value = mock_role_assignments
    
    mock_expand_result = Mock()
    mock_expand_result.get.return_value = mock_query_result
    
    mock_item.role_assignments.expand.return_value = mock_expand_result
    
    mock_ctx = Mock()
    mock_user_obj = Mock()
    mock_user_obj.title = "Test User"
    mock_user_obj.email = "testuser@example.com"
    
    mock_user_query = Mock()
    mock_user_query.execute_query.return_value = mock_user_obj
    
    mock_site_user = Mock()
    mock_site_user.get.return_value = mock_user_query
    
    mock_site_users = Mock()
    mock_site_users.get_by_id.return_value = mock_site_user
    
    mock_ctx.web.site_users = mock_site_users
    
    # Mock Graph API response
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "value": [{"id": "user-aad-id"}]
    }
    mock_requests.get.return_value = mock_response
    
    result = fetch_permitted_users(mock_ctx, mock_item)
    
    assert len(result["users"]) == 1
    assert result["users"][0]["name"] == "Test User"
    assert result["users"][0]["email"] == "testuser@example.com"
    assert result["users"][0]["azure_object_id"] == "user-aad-id"


def test_fetch_permitted_users_with_group(mock_config, mock_msal_app):
    mock_item = Mock()
    mock_item.properties = {"FileLeafRef": "test_document.docx"}
    
    mock_group_member = Mock()
    mock_group_member.principal_type = 4
    mock_group_member.title = "Test Group"
    mock_group_member.id = 444
    
    mock_assignment = Mock()
    mock_assignment.member = mock_group_member
    
    mock_role_assignments = [mock_assignment]
    
    mock_query_result = Mock()
    mock_query_result.execute_query.return_value = mock_role_assignments
    
    mock_expand_result = Mock()
    mock_expand_result.get.return_value = mock_query_result
    
    mock_item.role_assignments.expand.return_value = mock_expand_result
    
    mock_ctx = Mock()
    
    # Mock process_group_member
    with patch("sources.sharepoint.common.fetch_permitted_users.process_group_member") as mock_process:
        mock_process.return_value = {
            "group_name": "Test Group",
            "group_id": "444",
            "members": []
        }
        
        result = fetch_permitted_users(mock_ctx, mock_item)
        
        assert len(result["groups"]) == 1
        assert result["groups"][0]["group_name"] == "Test Group"


def test_fetch_permitted_users_with_everyone_stops_processing(mock_config, mock_msal_app):
    mock_item = Mock()
    mock_item.properties = {"FileLeafRef": "test_document.docx"}
    
    mock_group_member1 = Mock()
    mock_group_member1.principal_type = 4
    mock_group_member1.title = "Public Group"
    mock_group_member1.id = 555
    
    mock_group_member2 = Mock()
    mock_group_member2.principal_type = 4
    mock_group_member2.title = "Another Group"
    mock_group_member2.id = 556
    
    mock_assignment1 = Mock()
    mock_assignment1.member = mock_group_member1
    
    mock_assignment2 = Mock()
    mock_assignment2.member = mock_group_member2
    
    mock_role_assignments = [mock_assignment1, mock_assignment2]
    
    mock_query_result = Mock()
    mock_query_result.execute_query.return_value = mock_role_assignments
    
    mock_expand_result = Mock()
    mock_expand_result.get.return_value = mock_query_result
    
    mock_item.role_assignments.expand.return_value = mock_expand_result
    
    mock_ctx = Mock()
    
    # Mock process_group_member to return "Everyone except external users" for first group
    with patch("sources.sharepoint.common.fetch_permitted_users.process_group_member") as mock_process:
        mock_process.return_value = {
            "group_name": "Public Group",
            "group_id": "555",
            "members": [{
                "name": "Everyone except external users",
                "email": "",
                "azure_object_id": None,
                "type": "built_in_group"
            }]
        }
        
        result = fetch_permitted_users(mock_ctx, mock_item)
        
        # Should only have one group and stop processing
        assert len(result["groups"]) == 1
        assert mock_process.call_count == 1  # Should not process second assignment


def test_fetch_permitted_users_user_not_found(mock_config, mock_msal_app):
    mock_item = Mock()
    mock_item.properties = {"FileLeafRef": "test_document.docx"}
    
    mock_user_member = Mock()
    mock_user_member.principal_type = 1
    mock_user_member.id = 777
    
    mock_assignment = Mock()
    mock_assignment.member = mock_user_member
    
    mock_role_assignments = [mock_assignment]
    
    mock_query_result = Mock()
    mock_query_result.execute_query.return_value = mock_role_assignments
    
    mock_expand_result = Mock()
    mock_expand_result.get.return_value = mock_query_result
    
    mock_item.role_assignments.expand.return_value = mock_expand_result
    
    mock_ctx = Mock()
    mock_site_users = Mock()
    mock_site_users.get_by_id.side_effect = Exception("User not found")
    mock_ctx.web.site_users = mock_site_users
    
    result = fetch_permitted_users(mock_ctx, mock_item)
    
    # Should handle exception gracefully and return empty users list
    assert len(result["users"]) == 0


# ===== Tests for get_documents_permissions =====
def test_get_documents_permissions_single_item(mock_config, mock_client_context, mock_client_credential):
    mock_ctx_instance = Mock()
    mock_client_context.return_value.with_credentials.return_value = mock_ctx_instance
    
    mock_item = Mock()
    mock_item.properties = {
        "ID": 1,
        "FSObjType": 0,
        "FileLeafRef": "document.pdf",
        "FileRef": "/sites/test/document.pdf"
    }
    
    mock_item_query = Mock()
    mock_item_query.execute_query.return_value = mock_item
    
    mock_get_item = Mock()
    mock_get_item.select.return_value.get.return_value = mock_item_query
    
    mock_list = Mock()
    mock_list.get_item_by_id.return_value = mock_get_item
    
    mock_ctx_instance.web.lists.get_by_title.return_value = mock_list
    
    with patch("sources.sharepoint.common.fetch_permitted_users.fetch_permitted_users") as mock_fetch:
        mock_fetch.return_value = {
            "groups": [],
            "users": [{"name": "Test User", "email": "test@example.com"}]
        }
        
        result = get_documents_permissions("https://example.sharepoint.com/sites/test", item_id=1)
        
        assert len(result) == 1
        assert result[0]["document_title"] == "document.pdf"
        assert result[0]["document_url"] == "/sites/test/document.pdf"
        assert len(result[0]["permissions"]["users"]) == 1


def test_get_documents_permissions_all_items(mock_config, mock_client_context, mock_client_credential):
    mock_ctx_instance = Mock()
    mock_client_context.return_value.with_credentials.return_value = mock_ctx_instance
    
    mock_item1 = Mock()
    mock_item1.properties = {
        "ID": 1,
        "FSObjType": 0,
        "FileLeafRef": "doc1.pdf",
        "FileRef": "/sites/test/doc1.pdf"
    }
    
    mock_item2 = Mock()
    mock_item2.properties = {
        "ID": 2,
        "FSObjType": 0,
        "FileLeafRef": "doc2.pdf",
        "FileRef": "/sites/test/doc2.pdf"
    }
    
    mock_items = [mock_item1, mock_item2]
    
    mock_items_query = Mock()
    mock_items_query.execute_query.return_value = mock_items
    
    mock_items_obj = Mock()
    mock_items_obj.select.return_value.expand.return_value.get.return_value = mock_items_query
    
    mock_list = Mock()
    mock_list.items = mock_items_obj
    
    mock_ctx_instance.web.lists.get_by_title.return_value = mock_list
    
    mock_item1.get.return_value.execute_query.return_value = mock_item1
    mock_item2.get.return_value.execute_query.return_value = mock_item2
    
    with patch("sources.sharepoint.common.fetch_permitted_users.fetch_permitted_users") as mock_fetch:
        mock_fetch.return_value = {"groups": [], "users": []}
        
        result = get_documents_permissions("https://example.sharepoint.com/sites/test")
        
        assert len(result) == 2


def test_get_documents_permissions_handles_exception(mock_config, mock_client_context, mock_client_credential):
    mock_ctx_instance = Mock()
    mock_client_context.return_value.with_credentials.return_value = mock_ctx_instance
    
    mock_item = Mock()
    mock_item.properties = {
        "ID": 1,
        "FileLeafRef": "error_doc.pdf"
    }
    mock_item.get.side_effect = Exception("Permission error")
    
    mock_items = [mock_item]
    
    mock_items_query = Mock()
    mock_items_query.execute_query.return_value = mock_items
    
    mock_items_obj = Mock()
    mock_items_obj.select.return_value.expand.return_value.get.return_value = mock_items_query
    
    mock_list = Mock()
    mock_list.items = mock_items_obj
    
    mock_ctx_instance.web.lists.get_by_title.return_value = mock_list
    
    result = get_documents_permissions("https://example.sharepoint.com/sites/test")
    
    # Should handle exception and return empty list
    assert len(result) == 0


# ===== Tests for get_page_permissions =====
def test_get_page_permissions_success(mock_config, mock_client_context, mock_client_credential):
    mock_ctx_instance = Mock()
    mock_client_context.return_value.with_credentials.return_value = mock_ctx_instance
    
    mock_page_item = Mock()
    mock_page_item.properties = {"FileLeafRef": "TestPage.aspx"}
    
    mock_list_item = Mock()
    mock_list_item_query = Mock()
    mock_list_item_query.execute_query.return_value = mock_page_item
    mock_list_item.get.return_value = mock_list_item_query
    
    mock_page_file = Mock()
    mock_page_file.listItemAllFields = mock_list_item
    
    mock_ctx_instance.web.get_file_by_server_relative_url.return_value = mock_page_file
    
    with patch("sources.sharepoint.common.fetch_permitted_users.fetch_permitted_users") as mock_fetch:
        mock_fetch.return_value = {
            "groups": [],
            "users": [{"name": "Page User", "email": "pageuser@example.com"}]
        }
        
        result = get_page_permissions("https://example.sharepoint.com/sites/test", "TestPage.aspx")
        
        assert len(result) == 1
        assert result[0]["page_title"] == "TestPage.aspx"
        assert "TestPage.aspx" in result[0]["page_url"]
        assert len(result[0]["permissions"]["users"]) == 1


def test_get_page_permissions_handles_exception(mock_config, mock_client_context, mock_client_credential):
    mock_ctx_instance = Mock()
    mock_client_context.return_value.with_credentials.return_value = mock_ctx_instance
    
    mock_page_item = Mock()
    mock_page_item.properties = {"FileLeafRef": "ErrorPage.aspx"}
    
    mock_list_item = Mock()
    mock_list_item_query = Mock()
    mock_list_item_query.execute_query.return_value = mock_page_item
    mock_list_item.get.return_value = mock_list_item_query
    
    mock_page_file = Mock()
    mock_page_file.listItemAllFields = mock_list_item
    
    mock_ctx_instance.web.get_file_by_server_relative_url.return_value = mock_page_file
    
    with patch("sources.sharepoint.common.fetch_permitted_users.fetch_permitted_users") as mock_fetch:
        mock_fetch.side_effect = Exception("Permission fetch error")
        
        result = get_page_permissions("https://example.sharepoint.com/sites/test", "ErrorPage.aspx")
        
        # Should handle exception and return empty list
        assert len(result) == 0


# ===== Thread safety tests =====
def test_cache_thread_safety():
    """Test that cache operations are thread-safe."""
    def add_to_cache(thread_id):
        for i in range(100):
            with _user_cache_lock:
                _user_email_cache[f"user{thread_id}_{i}@example.com"] = f"id-{thread_id}-{i}"
            with _group_cache_lock:
                _group_cache[f"group{thread_id}_{i}"] = {"name": f"Group {thread_id} {i}"}
    
    threads = []
    for i in range(10):
        thread = threading.Thread(target=add_to_cache, args=(i,))
        threads.append(thread)
        thread.start()
    
    for thread in threads:
        thread.join()
    
    # Verify all entries were added
    with _user_cache_lock:
        assert len(_user_email_cache) == 1000
    with _group_cache_lock:
        assert len(_group_cache) == 1000
    
    # Clean up
    clear_permissions_cache()


def test_clear_cache_thread_safety():
    """Test that cache clearing is thread-safe during concurrent access."""
    # Populate cache
    with _user_cache_lock:
        for i in range(100):
            _user_email_cache[f"user{i}@example.com"] = f"id-{i}"
    with _group_cache_lock:
        for i in range(100):
            _group_cache[f"group{i}"] = {"name": f"Group {i}"}
    
    def read_cache():
        for _ in range(50):
            with _user_cache_lock:
                _ = dict(_user_email_cache)
            with _group_cache_lock:
                _ = dict(_group_cache)
    
    # Start reader thread
    reader_thread = threading.Thread(target=read_cache)
    reader_thread.start()
    
    # Clear cache while reading
    clear_permissions_cache()
    
    reader_thread.join()
    
    # Verify cache is empty
    with _user_cache_lock:
        assert len(_user_email_cache) == 0
    with _group_cache_lock:
        assert len(_group_cache) == 0
