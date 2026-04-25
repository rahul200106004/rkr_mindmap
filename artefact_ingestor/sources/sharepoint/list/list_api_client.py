
# List artefacts for site
# Get Child artefacts
# Get artefact content

import logging
from typing import List, Dict, Any
import msal
import httpx
import json


from common.schemas import ArtefactMetadata
from common.metadata_db_context import MetadataDbContext
from common.configuration import (
    SHAREPOINT_AZURE_CLIENT_ID,
    SHAREPOINT_AZURE_TENANT_ID,
    SHAREPOINT_AZURE_CLIENT_SECRET,
    IS_DEVELOPMENT,
) 


class ListApiClient:
    def __init__(self):
        """ Initialize various Id's required to access sharepoint-lists.
        """
        self.tenant_id = SHAREPOINT_AZURE_TENANT_ID
        self.client_id = SHAREPOINT_AZURE_CLIENT_ID
        self.client_secret = SHAREPOINT_AZURE_CLIENT_SECRET
        
        self.scope = ["https://graph.microsoft.com/.default"]
        self.token = self.__get_token()
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
        }
        self.db_context = MetadataDbContext()
        self.data_source_type = "sharepoint"
        self.type = "list"
     
    def __get_token(self) -> str:
        """ Private method to get the token.
        Args:            
            None.
        Returns:
            str: Return header string.
        """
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
        """ Private helper method to get the site_id.
        Args:            
            site_url (str): The URL from which site_id need to be fetched.
        Returns:
            str: site_id, or None if an error occurs.
        """
        parts = site_url.replace("https://", "").split("/")
        hostname = parts[0]
        path = "/" + "/".join(parts[1:]) if len(parts) > 1 else ""
        url = f"https://graph.microsoft.com/v1.0/sites/{hostname}:/{'/' + path if path else ''}"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=self.headers)
            resp.raise_for_status()
            return resp.json()["id"]

    async def fetch_artefacts(self, source: Dict, 
                                    content_type: str) -> List[Dict[str, Any]]:
        """ Public method to fetch the sharepoint-list.
        Args:            
            source (dict): Dictionary object which contains the basic configuration to fetch the
                           right content for ingestion.
        Returns:
            list: List of sharepoint-list.
        """
        artefacts = []
        await self.__fetch_lists_meta_data(source, artefacts)
        return artefacts
    
    def __is_content_type_allowed(self, content_type_tobe_checked: str, exclude_types: list)-> bool:
        for exlude_type in exclude_types:
            clean_exclude_type = exlude_type.replace(" ", "").lower()
            content_type_tobe_checked = content_type_tobe_checked.replace(" ", "").lower()
            if(content_type_tobe_checked == clean_exclude_type):
                return False
        return True


    async def __fetch_lists_meta_data(
        self, source: Dict, artefacts: List[ArtefactMetadata]
    ):
        """ Private main helper method to fetch the list meta data.
        Args:            
            source (dict): Dictionary object which contains the basic configuration to fetch the
                           right content for ingestion.
            artefacts (list): List reference object which needs to be filled with documents meta-data.
        Returns:
            list: List of sharepoint-list meta-data.
        """  
        site_url = source.get('url')
        site_id = await self.__get_site_id(site_url)
        list_url = f"https://graph.microsoft.com/v1.0/sites/{site_id}/lists"
        async with httpx.AsyncClient() as client:
            #Fetching all lists
            resp = await client.get(list_url, headers=self.headers)
            resp.raise_for_status()            
            lists = resp.json().get("value", [])
            logging.info(json.dumps(lists, indent=4))
            
            for list in lists:
                try: 
                    #For each list, extract its items(tabular data)
                    items = []
                    items_url = f"https://graph.microsoft.com/v1.0/sites/{site_id}/lists/{list['id']}/items?expand=fields"
                    #In case list have high number of items(rows), then sharepoint-list support pagination and
                    # provide a url for fetching next page fields
                    while items_url:
                        #fetching fields from the list, page-wise
                        items_resp = await client.get(items_url, headers=self.headers)
                        #Creating a single item-list from the multiple pages
                        items.extend(items_resp.json().get('value', []))
                        #Sharepoint next page url
                        items_url = items_resp.json().get('@odata.nextLink')

                    if 0 != len(items):
                        contentType = items[0]['contentType']['name']
                        if False == self.__is_content_type_allowed(contentType, source.get('exclude_list_types',[])):
                            # Various list types
                            # Access Requests', 'Folder', 'Document', 'Web Template Extensions', 'Sharing Links', 'Item', 
                            # 'event', 'Preserved Item', 'Error Page','Enterprise Wiki Page','Page Output Cache', 
                            # 'Device Channel', 'Image', 'Reusable HTML'
                            
                            # In the items_list, if content type matched with excluded list, 
                            # no need to check other items of that list.
                            continue
                        
                        #In case if  data is available only
                        target_index = source.get('target_index')
                        artefact = ArtefactMetadata(
                                source = self.data_source_type,
                                type = self.type,
                                artefact_id = list["id"] if "id" in list else None,
                                artefact_title = list["name"] if "name" in list else None,
                                web_url=list["webUrl"] if "webUrl" in list else None,
                                target_index=target_index,
                                last_modified_date=(  
                                    list["lastModifiedDateTime"]
                                    if "lastModifiedDateTime" in list
                                    else None
                                ),
                                properties = {                                           
                                "site_id":site_id,
                                "accessibility":source.get('url_type'),
                                "list_items":json.dumps(items)
                                }
                            )
                        artefacts.append(artefact)
                except Exception as e:
                    logging.info(f"Exception {e} raised with list-id {list["id"]} and hence continue with next list")
                    



    async def download_list_and_attachments(
        self, artefact: ArtefactMetadata
    ) -> bytes:
                
        """ Public method to download the content of sharepoint-documents.
            Args:            
                artefact (ArtefactMetadata): metadata object, include arguments required for graphapi call.
            Returns:
                bytes: Actual content.
        """
        #Attachments is not working for now.
        items = json.loads(artefact.properties['list_items'])
        data = []
        if len(items) != 0:            
            for item in items:
                try:
                    # Reading item-"field"(kind of table-row) 
                    if 'fields' in item:
                        data.append(item['fields'])
                    '''
                    #Download list-attachments not supported by graph-api
                    #https://learn.microsoft.com/en-us/answers/questions/2109253/ms-graph-api-sharepoint-list-item-attachments-usin        
                    item_id = item['id']
                    if True == item['fields']['Attachments']:
                        #if the fields have attachments only then get the attachments details
                        attach_url = f"https://graph.microsoft.com/v1.0/sites/{artefact.properties['site_id']}/lists/{artefact.artefact_id}/items/{item_id}/?expand=fields(select=Attachments)"
                        async with httpx.AsyncClient() as client:
                            attach_resp = await client.get(attach_url, headers=self.headers)
                            if 200 == attach_resp.status_code:    
                                content = attach_resp.content
                            for file in content.get("value", []):
                                filename = file["name"]
                                download_url = file["@odata.mediaReadLink"]
                                file_content = requests.get(download_url, headers=headers).content
                                with open(os.path.join("attachments", f"{item_id}_{filename}"), "wb") as f:
                                    f.write(file_content)
                    '''
                except Exception as e:
                    logging.info(f"Exception {e} raised with list-item {item['id']} and hence continue with next list-item")


        return data

