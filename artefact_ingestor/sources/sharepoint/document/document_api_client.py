
# List artefacts for site
# Get Child artefacts
# Get artefact content

import logging
from typing import List, Dict, Any
import os
import msal
import httpx
import json
import uuid
import asyncio

from common.schemas import ArtefactMetadata
from common.metadata_db_context import MetadataDbContext
from common.configuration import (
    SHAREPOINT_AZURE_CLIENT_ID,
    SHAREPOINT_AZURE_TENANT_ID,
    SHAREPOINT_AZURE_CLIENT_SECRET,
) 
from sources.sharepoint.common.fetch_permitted_users import get_documents_permissions, clear_permissions_cache 


class DocumentApiClient:
    def __init__(self):
        """ Initialize various Id's required to access sharepoint-documents.
        """
        self.tenant_id = SHAREPOINT_AZURE_TENANT_ID
        self.client_id = SHAREPOINT_AZURE_CLIENT_ID
        self.client_secret = SHAREPOINT_AZURE_CLIENT_SECRET
        self.scope = ["https://graph.microsoft.com/.default"]
        self.db_context = MetadataDbContext()
        self.data_source_type = "sharepoint"
        self.type = "document"
     
    def __get_headers(self):
        """ Private method to generate the header for API call with access token.
            Returns:
                dict: Header with access token for authentication.
        """
        token = self.__get_token()
        
        headers = {
                "Authorization": f"Bearer {token}",
                "Accept": "application/json",
            }  
        return headers
        

    def __get_token(self) -> str:
        
        app = msal.ConfidentialClientApplication(
            self.client_id,
            authority=f"https://login.microsoftonline.com/{self.tenant_id}",
            client_credential=self.client_secret,
        )
        result = app.acquire_token_for_client(scopes=self.scope)
        if "access_token" in result:
            return result["access_token"]
        else:
            raise Exception(f"Could not obtain access token: {result}")
    
    async def __get_site_id(self, site_url: str) -> str:
       
        parts = site_url.replace("https://", "").split("/")
        hostname = parts[0]
        path = "/" + "/".join(parts[1:]) if len(parts) > 1 else ""
        url = f"https://graph.microsoft.com/v1.0/sites/{hostname}:/{'/' + path if path else ''}"

        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=self.__get_headers())
            resp.raise_for_status()
            return resp.json()["id"]

    async def fetch_artefacts(self, source: dict, 
                                    content_type: str) -> List[Dict[str, Any]]:
      
        artefacts = []
        await self.__fetch_files_meta_data(source, artefacts)
        return artefacts
    
    async def __get_doc_libraries(self, site_id: str) -> List[Dict[str, Any]]:
       
        url = f"https://graph.microsoft.com/v1.0/sites/{site_id}/drives"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=self.__get_headers())
            resp.raise_for_status()
            return resp.json().get("value", [])
    
    async def __list_drive_items_recursive(
        self,
        site_id                 :str,
        drive_id                :str,
        client                  :httpx.AsyncClient,
        folders_tobe_discarded  :List,
        archive_folders_to_be_discarded :List,
        folder_id               :str = None,
        folder_name             :str = None,
        parent_path             :str = ""
    ) -> List[Dict[str, Any]]:
        """ Private method to browse the drive content recursively.
            Args:            
                site_id (str) : site_id argument for graph API.
                drive_id (str): drive_id argument for graph API.
                folder_id (str): folder_id argument for graph API.
                client ( httpx.AsyncClient): http client for REST call
            Returns:
                list: items list.
        """
        items = []

        current_path = None
        # Build the current path
        if parent_path and folder_name:
            current_path = f"{parent_path}/{folder_name}"
        elif folder_name:
            current_path = f"/{folder_name}"
        else:
            current_path = parent_path

        if folder_id:
            url = f"https://graph.microsoft.com/v1.0/sites/{site_id}/drives/{drive_id}/items/{folder_id}/children?$select=id,name,webUrl,lastModifiedDateTime,file,folder,sharepointIds,@microsoft.graph.downloadUrl"
        else:
            url = f"https://graph.microsoft.com/v1.0/sites/{site_id}/drives/{drive_id}/root/children?$select=id,name,webUrl,lastModifiedDateTime,file,folder,sharepointIds,@microsoft.graph.downloadUrl"
        resp = await client.get(url, headers=self.__get_headers())
        resp.raise_for_status()
        children = resp.json().get("value", [])
        for child in children:
            if child.get("folder"):
                parent_container = child['name']
                if (any(f.lower() in parent_container.lower() for f in archive_folders_to_be_discarded)
                     or parent_container.lower() in [f.lower() for f in folders_tobe_discarded]):
                    #Discard the folder
                    logging.info(f"Folder {parent_container} discarded for indexing")
                    continue
            
                sub_items = await self.__list_drive_items_recursive(
                    site_id, drive_id, 
                    client, folders_tobe_discarded, archive_folders_to_be_discarded,
                    child["id"], parent_container,
                    current_path
                )
                items.extend(sub_items)
            else:
                child['folder_path'] = current_path
                items.append(child)
        return items

    async def __fetch_files_meta_data(
        self, source: Dict, artefacts: List[ArtefactMetadata]
    ) -> List[Dict[str, Any]]:     
        """ Private main helper method to fetch the document meta data.
        Args:            
            source (dict): Dictionary object which contains the basic configuration to fetch the
                           right content for ingestion.
            artefacts (list): List reference object which needs to be filled with documents meta-data.
        Returns:
            list: List of documents meta-data.
        """   
        # Clear permissions cache before processing a new site
        clear_permissions_cache()
        
        max_documents = source.get('max_documents', 500)
        site_url = source.get('url')
        target_index = source.get('target_index')
        ingest_users = source.get('ingest_users', False)  # Default to False since it comes as boolean
        site_id = await self.__get_site_id(site_url)
        
        doclibs = await self.__get_doc_libraries(site_id)
        logging.info(f"Libraries : {json.dumps(doclibs, indent=4)}")
        max = 0
        folders_tobe_discarded = source.get('exclude_drives')
        file_to_be_discarded = source.get('exclude_file_exts') 
        archive_folders_to_be_discarded = source.get('exclude_archives') 
                    
        hostname = site_url.replace("https://", "").split("/")[0]
        loop = asyncio.get_event_loop()
        
        logging.info(f"Starting document processing for site: {site_url}")
        count_of_processed_documents = 0
        async with httpx.AsyncClient() as client:
            for lib in doclibs:
                try:  
                    #Browse each drive from drives
                    drive_id = lib["id"]
                    items = await self.__list_drive_items_recursive(
                        site_id, drive_id, 
                        client, folders_tobe_discarded, archive_folders_to_be_discarded,
                        folder_id=None, folder_name = None,
                        parent_path = ""
                    )
                    for item in items:
                        try:
                            if not item.get("file"):
                                logging.info(f"Not a file type, skipping : {item}")
                                continue
                            
                            file_name = item["name"] if "name" in item else None
                            if file_name is None:
                                logging.info(f"Document must have file name, skipping : {item}")
                                continue
                            if not any(file_name.lower().endswith(ext) for ext in file_to_be_discarded):
                                artefact = ArtefactMetadata(
                                    source = self.data_source_type,
                                    type = self.type,
                                    artefact_id = item["id"] if "id" in item else None,
                                    artefact_title = item["name"] if "name" in item else None,
                                    web_url=item["webUrl"] if "webUrl" in item else None,
                                    target_index=target_index,
                                    last_modified_date=(  
                                        item["lastModifiedDateTime"]
                                        if "lastModifiedDateTime" in item
                                        else None
                                    ),
                                    properties = {                  
                                    "download_url":(
                                        item["@microsoft.graph.downloadUrl"]
                                        if "@microsoft.graph.downloadUrl" in item
                                        else None
                                    ),                         
                                    "mime_type":item.get("file", {}).get(
                                        "mimeType", "application/octet-stream"
                                    ),
                                    "site_id":site_id,
                                    "drive_id":drive_id,
                                    "list_name":lib["name"],
                                    "accessibility":source.get('url_type'),
                                    "parent_folder":item['folder_path']
                                    }
                                )
                                (should_ingest, _) = self.db_context.should_ingest_artefact(
                                                artefact.source,
                                                artefact.artefact_id,
                                                artefact.last_modified_date.replace(tzinfo=None)
                                                )
                                if not should_ingest:
                                    logging.info(f"Skipping document {artefact.artefact_id} as it is already ingested and up-to-date.")
                                    continue
                                count_of_processed_documents += 1
                                if max_documents and count_of_processed_documents >= max_documents:
                                    logging.info(f"Reached maximum document limit of {max_documents}, stopping further processing.")
                                    return 
                                

                                # Get permitted users using listItemId from sharepointIds
                                permitted_users = []
                                try:
                                    # Check if we should ingest users (boolean value from config)
                                    if ingest_users:  # This is now a boolean True/False
                                        list_item_id = item.get("sharepointIds", {}).get("listItemId")
                                        if list_item_id:
                                            logging.info(f"Getting permissions for {item['name']} using listItemId: {list_item_id}")
                                            documents_permissions = await loop.run_in_executor(None, get_documents_permissions, site_url, list_item_id, lib["name"])
                                        else:
                                            logging.warning(f"No listItemId found for {item['name']}")
                                            documents_permissions = []
                                        
                                        if documents_permissions:
                                            logging.info(f"Permissions found for {item['name']}: {len(documents_permissions)} entries")
                                            user_access = documents_permissions[0]['permissions'] if documents_permissions else {"groups": [], "users": []}
                                            
                                            # Check for "Everyone except external users" first
                                            has_everyone_except_external = False
                                            for group in user_access.get("groups", []):
                                                for member in group.get("members", []):
                                                    if member.get("name") == "Everyone except external users":
                                                        has_everyone_except_external = True
                                                        break
                                                if has_everyone_except_external:
                                                    break
                                            
                                            if has_everyone_except_external:
                                                # If "Everyone except external users" is found, just store this indicator
                                                permitted_users = [{"name": "Everyone except external users"}]
                                                logging.info(f"Document {item['name']} has 'Everyone except external users' permission")
                                            else:
                                                # Store only unique Azure object IDs - groups as objects, users as strings
                                                unique_groups = {}
                                                unique_users = set()
                                                
                                                for group in user_access.get("groups", []):
                                                    if group.get("group_type") == "azure_ad":
                                                        # Add Azure AD group with its object ID and type
                                                        group_id = group.get("group_id")
                                                        if group_id:
                                                            unique_groups[group_id] = {
                                                                "azure_object_id": group_id,
                                                                "type": "azure_ad_group"
                                                            }
                                                    else:
                                                        # For SharePoint groups, add member Azure object IDs as plain strings
                                                        for member in group.get("members", []):
                                                            azure_id = member.get("azure_object_id")
                                                            if azure_id:
                                                                unique_users.add(azure_id)

                                                # Add direct users' Azure object IDs as plain strings
                                                for user in user_access.get("users", []):
                                                    azure_id = user.get("azure_object_id")
                                                    if azure_id:
                                                        unique_users.add(azure_id)
                                                
                                                # Combine groups (as objects) and users (as strings) into a single list
                                                permitted_users = list(unique_groups.values()) + list(unique_users)
                                                logging.info(f"Processed {len(unique_groups)} unique groups and {len(unique_users)} unique users for {item['name']}")
                                        else:
                                            logging.warning(f"No permissions returned for {item['name']} (ID: {item.get('id', 'unknown')})")
                                    else:
                                        # When ingest_users is False, use default permission
                                        permitted_users = [{"name": "Everyone except external users"}]
                                        logging.info(f"ingest_users is disabled, using default permission for {item['name']}")
                                            
                                except Exception as perm_e:
                                    logging.warning(f"Error getting permissions for {item['name']} (ID: {item.get('id', 'unknown')}): {perm_e}")
                                    # Continue processing without permissions - use default
                                    permitted_users = [{"name": "Everyone except external users"}]
                                
                                artefact.properties["permitted_users"] = permitted_users
                                artefacts.append(artefact)
                                # Add a small delay to prevent overwhelming the system (reduced for faster processing)
                                await asyncio.sleep(0.05)
                        except Exception as e:
                            logging.info(f"Exception {e} raised with document item-id {item["id"]} and hence continue with next item")        
                except Exception as e:
                    logging.info(f"Exception {e} raised with document lib-id {lib["id"]} and hence continue with next library(drive)")
        

    async def download_file(self, 
                             download_url: str, 
                             site_id: str, 
                             drive_id: str, 
                             item_id: str
    ) -> bytes:
        
        """ Public method to download the content of sharepoint-documents.
            Args:            
                download_url (str): Url for downloading the content.
                site_id (str) : In case download_url is blank, call graph API which needs site_id.
                drive_id (str): In case download_url is blank, call graph API which needs drive_id.
                item_id (str): In case download_url is blank, call graph API which needs item_id.
            Returns:
                bytes: Actual content.
        """
        content = None
        try:
            if download_url:
                # Use the direct download URL if available
                logging.info(f"Using direct download URL for item {item_id}")
                async with httpx.AsyncClient(follow_redirects=True, timeout=30.0) as client:
                    resp = await client.get(download_url)  # No auth headers needed for direct download URL
                    resp.raise_for_status()
                    if resp.status_code == 200:    
                        content = resp.content
                        logging.info(f"Successfully downloaded file content for item {item_id}, size: {len(content)} bytes")
            else:
                # Fallback to Graph API content endpoint
                logging.info(f"Using Graph API content endpoint for item {item_id}")
                url = f"https://graph.microsoft.com/v1.0/sites/{site_id}/drives/{drive_id}/items/{item_id}/content"
                async with httpx.AsyncClient(follow_redirects=True, timeout=30.0) as client:
                    resp = await client.get(url, headers=self.__get_headers())
                    resp.raise_for_status()
                    if resp.status_code == 200:    
                        content = resp.content
                        logging.info(f"Successfully downloaded file content for item {item_id}, size: {len(content)} bytes")
            
            return content
        except httpx.HTTPStatusError as http_e:
            logging.error(f"HTTP error {http_e.response.status_code} while downloading document item-id {item_id}: {http_e}")
            return content
        except httpx.TimeoutException as timeout_e:
            logging.error(f"Timeout error while downloading document item-id {item_id}: {timeout_e}")
            return content
        except Exception as e:
            logging.error(f"Exception {e} raised while downloading the document item-id {item_id} and hence continue with next download")
            return content



