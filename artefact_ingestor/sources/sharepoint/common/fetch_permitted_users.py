import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from office365.sharepoint.client_context import ClientContext
from office365.runtime.auth.client_credential import ClientCredential
import json
import msal
import requests
import urllib.parse
import threading
import contextlib
from common.configuration import ( 
    SHAREPOINT_AZURE_TENANT_ID,
    SHAREPOINT_AZURE_CLIENT_ID,
    SHAREPOINT_AZURE_CLIENT_SECRET,)

# Thread-safe caches with separate locks to reduce contention
# LOCKING CONVENTION: When acquiring multiple locks, always acquire _group_cache_lock BEFORE _user_cache_lock
# to prevent deadlocks. Use _acquire_both_locks() helper for consistent ordering.
_group_cache = {}
_user_email_cache = {}
# Use threading.Lock (not RLock) because the code never acquires the same lock recursively;
# Lock is slightly faster and sufficient for this use case.
_group_cache_lock = threading.Lock()
_user_cache_lock = threading.Lock()

# Helper function for consistent lock acquisition order to prevent deadlocks
@contextlib.contextmanager
def _acquire_both_locks():
    """Context manager that acquires both cache locks in consistent order (_group_cache_lock first) to prevent deadlocks."""
    with _group_cache_lock, _user_cache_lock:
        yield


def get_graph_token(tenant_id, client_id, client_secret):

    app = msal.ConfidentialClientApplication(
        client_id,
        authority=f"https://login.microsoftonline.com/{tenant_id}",
        client_credential=client_secret,
    )
    result = app.acquire_token_for_client(scopes=["https://graph.microsoft.com/.default"])
    if "access_token" not in result:
        raise RuntimeError(f"Token acquisition failed: {result}")
    return result["access_token"]

def get_aad_id_for_email(token, email):
    """Get Azure AD ID for email with thread-safe caching. Only caches successful lookups to avoid blocking access due to transient failures."""
    # Check cache first (thread-safe) - only positive entries are cached
    with _user_cache_lock:
        if email in _user_email_cache:
            return _user_email_cache[email]
    
    # Perform API call outside the lock
    url = f"https://graph.microsoft.com/v1.0/users?$filter=mail eq '{email}'"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    resp = requests.get(url, headers=headers)
    
    if resp.status_code == 404:
        print(f"User {email} not found (404).")
        # Don't cache negative results to avoid blocking legitimate access
        return None
    elif resp.status_code in (429, 503):
        print(f"Transient error ({resp.status_code}): {resp.text}")
        # Don't cache transient failures
        return None
    elif resp.status_code != 200:
        print(f"API error: {resp.status_code} - {resp.text}")
        # Don't cache other errors
        return None
    
    data = resp.json()
    users = data.get("value", [])
    if not users:
        print(f"User {email} not found in Azure AD response.")
        # Don't cache negative results
        return None
    
    user = users[0]
    user_id = user.get("id")
    with _user_cache_lock:
        _user_email_cache[email] = user_id  # Cache successful result
    return user_id

def get_aad_group_id_by_name(token, group_name):
   
    url = f"https://graph.microsoft.com/v1.0/groups?$filter=displayName eq '{group_name}'"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    resp = requests.get(url, headers=headers)
    print(f"Graph search for group '{group_name}': status {resp.status_code}")
    if resp.status_code != 200:
        print(f"Error finding group {group_name}: {resp.status_code} - {resp.text}")
        return None
    data = resp.json()
    groups = data.get("value", [])
    print(f"Found {len(groups)} groups matching '{group_name}'")
    if not groups:
        print(f"Group {group_name} not found in Azure AD.")
        return None
    group = groups[0]
    return group.get("id")

def get_azure_object_id_from_login_name(login_name):
    """Extract Azure object ID from SharePoint login name for Azure AD groups."""
    if login_name and login_name.startswith("c:0o.c|federateddirectoryclaimprovider|"):
        parts = login_name.split("|")
        if len(parts) >= 3:
            return parts[-1]  # The last part is the Azure object ID
    return None

def clear_permissions_cache():
    """Clear the permissions cache. Call this between different site processing if needed."""
    with _acquire_both_locks():  # Use helper for consistent lock ordering
        _group_cache.clear()
        _user_email_cache.clear()
    print("Permissions cache cleared")

def process_group_member(member, ctx, graph_token):
    """Process a group member (principal_type 4 or 8) and return group_info."""
    # Skip Limited Access System Group (case-insensitive, ignore whitespace)
    if member.title and member.title.strip().lower() == "limited access system group":
        print(f"Skipping Limited Access System Group")
        return None
    
    group_id = str(member.id)
    
    # Check if group is already cached (thread-safe)
    with _group_cache_lock:
        if group_id in _group_cache:
            print(f"Using cached data for group {member.title} (ID: {group_id})")
            return _group_cache[group_id]
    
    try:
        group_users = ctx.web.site_groups.get_by_id(member.id).users.get().execute_query()
        print(f"Group {member.title} has {len(group_users)} users (fetched from API)")
        
        # Check if "Everyone except external users" is in the group
        has_everyone = any(user.title == "Everyone except external users" for user in group_users)
        
        if has_everyone:
            # If everyone is included, treat as all authenticated users - no need to list individuals
            group_members = [{
                "name": "Everyone except external users",
                "email": "",
                "azure_object_id": None,
                "type": "built_in_group"
            }]
        else:
            group_members = []
            for user in group_users:
                user_info = {
                    "name": user.title,
                    "email": user.email,
                    "azure_object_id": get_aad_id_for_email(graph_token, user.email) if user.email else None
                }
                group_members.append(user_info)
        
        group_info = {
            "group_name": member.title,
            "group_id": str(member.id),
            "members": group_members
        }
        
        # Cache the group info for future use (thread-safe)
        with _group_cache_lock:
            _group_cache[group_id] = group_info
        return group_info
    except Exception as e:
        print(f"Not a SharePoint group, checking if Azure AD group: {e}")
        # Check if it's an Azure AD group by parsing login_name
        azure_object_id = get_azure_object_id_from_login_name(member.login_name)
        if azure_object_id:
            print(f"Identified as Azure AD group with ID {azure_object_id}")
            group_info = {
                "group_name": member.title,
                "group_id": azure_object_id,
                "group_type": "azure_ad",
                "members": []
            }
            # Cache Azure AD group info (thread-safe)
            with _group_cache_lock:
                _group_cache[group_id] = group_info
            return group_info
        else:
            print(f"Not an Azure AD group, using SharePoint ID")
            group_info = {
                "group_name": member.title,
                "group_id": str(member.id),
                "members": []
            }
            # Cache the group info (thread-safe)
            with _group_cache_lock:
                _group_cache[group_id] = group_info
            return group_info
        
def fetch_permitted_users(ctx,item):
    graph_token = get_graph_token(SHAREPOINT_AZURE_TENANT_ID, SHAREPOINT_AZURE_CLIENT_ID, SHAREPOINT_AZURE_CLIENT_SECRET)

    role_assignments = item.role_assignments.expand(["Member", "RoleDefinitionBindings"]).get().execute_query()
    print(f"Using effective permissions for {item.properties.get('FileLeafRef')}, {len(role_assignments)} role assignments")            
    
    members_info = {"groups": [], "users": []}
    for assignment in role_assignments:
        member = assignment.member
        print(f"Member type: {member.principal_type}, name: {member.title}")
        if member.principal_type in [4, 8]:
            group_info = process_group_member(member, ctx, graph_token)
            if group_info is not None:  # Skip if group was ignored
                members_info["groups"].append(group_info)
                # If this group includes "Everyone except external users", the document is accessible to all authenticated users
                if any(m.get("name") == "Everyone except external users" for m in group_info["members"]):
                    print(f"Document accessible to all authenticated users due to group '{member.title}', stopping further processing for this document")
                    break  # No need to process remaining assignments
        elif member.principal_type == 1:  # User
            try:
                user_obj = ctx.web.site_users.get_by_id(member.id).get().execute_query()
                user_info = {
                    "name": user_obj.title,
                    "email": user_obj.email,
                    "azure_object_id": get_aad_id_for_email(graph_token, user_obj.email) if user_obj.email else None
                }
                members_info["users"].append(user_info)
                print(f"Added user: {user_obj.title}")
            except Exception as e:
                print(f"User ID {member.id} not found: {e}")
                continue
    return members_info


def get_documents_permissions(site_url, item_id=None, list_name="Documents"):
    
    # Authenticate to SharePoint using app credentials
    ctx = ClientContext(site_url).with_credentials(ClientCredential(SHAREPOINT_AZURE_CLIENT_ID, SHAREPOINT_AZURE_CLIENT_SECRET))

    # Extract site name for dynamic paths
    site_name = site_url.split('/')[-1]

    # Get the document library
    shared_docs_list = ctx.web.lists.get_by_title(list_name)
    
    if item_id:
        # Get specific item by ID
        item = shared_docs_list.get_item_by_id(item_id).select(["ID", "FSObjType", "FileLeafRef", "FileRef", "FileDirRef", "UniqueId", "Author/Id", "Author/Title", "Author/EMail", "Editor/Id", "Editor/Title", "Editor/EMail"]).get().execute_query()
        items = [item]
    
    else:
        # Get all items in the list
        items = shared_docs_list.items.select(["ID", "FSObjType", "FileLeafRef", "FileRef", "Author/Id", "Author/Title", "Author/EMail", "Editor/Id", "Editor/Title", "Editor/EMail"]).expand(["Author", "Editor"]).get().execute_query()
    
    documents_permissions = []
    
    for item in items:
        print(f"Processing item {item.properties.get('FileLeafRef')}, FSObjType: {item.properties.get('FSObjType')}")
        # Note: Skipping FSObjType check since caller ensures item is a file
        try:
            # Load full item properties
            item.get().execute_query()
            print(f"Item properties: {list(item.properties.keys())}")
            # Get effective permissions for the item
            members_info = fetch_permitted_users(ctx, item)            
            document_info = {
                "document_title": item.properties.get("FileLeafRef"),
                "document_url": item.properties.get("FileRef"),
                "permissions": members_info
            }
            documents_permissions.append(document_info)
            print(f"Document {item.properties.get('FileLeafRef')} has {len(members_info['groups'])} groups and {len(members_info['users'])} users")
        except Exception as e:
            print(f"Error getting permissions for item {item.id}: {e}")
            continue
    
    print(f"Total documents processed: {len(documents_permissions)}")
    with _acquire_both_locks():  # Use helper for consistent lock ordering
        print(f"Cache statistics - Groups cached: {len(_group_cache)}, Users cached: {len(_user_email_cache)} (successful lookups only)")
    if not documents_permissions:
        print("WARNING: No permissions returned - this will cause 'No permissions returned' in logs")
    return documents_permissions


def get_page_permissions(site_url, page_name=None):
    
    # Authenticate to SharePoint using app credentials
    ctx = ClientContext(site_url).with_credentials(ClientCredential(SHAREPOINT_AZURE_CLIENT_ID, SHAREPOINT_AZURE_CLIENT_SECRET))
    PAGE_RELATIVE_URL = f"/SitePages/{page_name}"
    page_file = ctx.web.get_file_by_server_relative_url(PAGE_RELATIVE_URL)

    page_item = page_file.listItemAllFields.get().execute_query()
    items = [page_item] if not isinstance(page_item, list) else page_item
    
    page_permissions = []
    
    for item in items:
        try:            
            members_info = fetch_permitted_users(ctx, item)
            print(f"PAGE MEMBERS_INFO : {members_info}")
            page_info = {
                "page_title": page_name,
                "page_url": f"{site_url}{PAGE_RELATIVE_URL}",
                "permissions": members_info
            }
            page_permissions.append(page_info)
            # print(f"Document {item.properties.get('FileLeafRef')} has {len(members_info['groups'])} groups and {len(members_info['users'])} users")
        except Exception as e:
            print(f"Error getting permissions for item {item}: {e}")
            continue
    
    print(f"Total documents processed: {len(page_permissions)}")
    with _acquire_both_locks():  # Use helper for consistent lock ordering
        print(f"Cache statistics - Groups cached: {len(_group_cache)}, Users cached: {len(_user_email_cache)} (successful lookups only)")
    if not page_permissions:
        print("WARNING: No permissions returned - this will cause 'No permissions returned' in logs")
    return page_permissions