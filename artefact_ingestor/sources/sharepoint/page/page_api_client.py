from typing import List, Dict, Any
import logging, os
import json
from azure.identity.aio import ClientSecretCredential
from msgraph import GraphServiceClient
from msgraph.generated.sites.item.pages.graph_site_page.graph_site_page_request_builder import (
    GraphSitePageRequestBuilder,
)
from kiota_abstractions.base_request_configuration import RequestConfiguration
from common.schemas import ArtefactMetadata
from sources.sharepoint.page.page_content_extractor import PageContentExtractor
from common.configuration import (
    SHAREPOINT_AZURE_CLIENT_ID,
    SHAREPOINT_AZURE_TENANT_ID,
    SHAREPOINT_AZURE_CLIENT_SECRET,
    IS_DEVELOPMENT,
) 
import asyncio
from sources.sharepoint.common.fetch_permitted_users import get_page_permissions, clear_permissions_cache 

class PageApiClient:
    def __init__(self):
        """ Initialize various Id's required to access sharepoint-pages.
        """
        self.pages = []
        self.tenant_id = SHAREPOINT_AZURE_TENANT_ID
        self.client_id = SHAREPOINT_AZURE_CLIENT_ID
        self.client_secret = SHAREPOINT_AZURE_CLIENT_SECRET
        self.scope = ["https://graph.microsoft.com/.default"]
        self.credentials = ClientSecretCredential(
            self.tenant_id, self.client_id, self.client_secret
        )
        self.graph_client = GraphServiceClient(
            credentials=self.credentials, scopes=self.scope
        )
        self.page_extractor = PageContentExtractor()
        self.data_source_type = "sharepoint"
        self.type = "aspx"

    async def __get_headers(self):
        """ Private method to get the header.
        Args:            
            None.
        Returns:
            str: Return token or error string.
        """
        access_token = await self.credentials.get_token(*self.scope)
        return {
            "Authorization": f"Bearer {access_token.token}",
            "Accept": "application/json",
        }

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
        site = await self.graph_client.sites.by_site_id(f"{hostname}:{path}").get()
        return site.id

    async def __get_all_subsites(self, site_url: str) -> List[str]:
        """ Private helper method to fetch the subsites.
        Args:            
            site_url (str): URL for which subsites nedd to be fetched.
        Returns:
            list: List of sites
        """
        site_id = await self.__get_site_id(site_url)
        subsites = [site_url]
        children = await self.graph_client.sites.by_site_id(site_id).sites.get()
        for child in getattr(children, "value", []):
            web_url = getattr(child, "web_url", None) or getattr(child, "webUrl", None)
            if web_url:
                subsites.extend(await self.__get_all_subsites(web_url))
        return subsites

    async def fetch_artefacts(self, source: Dict, 
                                    content_type: str) -> List[ArtefactMetadata]:
        """ Public method to fetch the sharepoint-pages.
        Args:            
            source (dict): Dictionary object which contains the basic configuration to fetch the
                           right content for ingestion.
        Returns:
            list: List of pages
        """
        artefacts = []
        pages_metadata = await self.__fetch_site_page_metadata(source)
        logging.info(f"Obtained {len(pages_metadata)} pages from the url {source}")
        artefacts.extend(pages_metadata)
        return artefacts    
    
    async def __fetch_site_page_metadata(self, source: Dict) -> List[ArtefactMetadata]:
        """ Private main helper method to fetch the page meta data.
        Args:            
            source (dict): Dictionary object which contains the basic configuration to fetch the
                           right content for ingestion.
        Returns:
            list: List of page meta-data.
        """  
        all_pages = []
        site_url = source.get('url')
        ingest_users = source.get('ingest_users', False)  # Whether to ingest user/permission data; default False so users are only ingested when explicitly enabled in the source config
        loop = asyncio.get_event_loop()
        for url in await self.__get_all_subsites(site_url):
            try:
                site_id = await self.__get_site_id(url)
                pages = await self.graph_client.sites.by_site_id(site_id).pages.get()
                for page in pages.value:
                    try:
                        if page.web_url is None:
                            logging.info(f"Skipping as there is no web_url for {page.title}")
                            continue
                        if not page.web_url.lower().endswith(".aspx"):
                            logging.info(f"Skipping as {page.web_url} is not an aspx page")
                            continue
                        if len(self.pages) > 0:  # Only for debug
                            if page.web_url not in self.pages:
                                logging.info(f"Skipping as {page.web_url} is not local debug")
                                continue
                        target_index = source.get('target_index')
                        artefact_metadata = ArtefactMetadata(
                                                source = self.data_source_type,
                                                type = self.type,
                                                artefact_id = page.id if hasattr(page, "id") else None,
                                                artefact_title = page.title if hasattr(page, "title") else None,
                                                web_url = page.web_url if hasattr(page, "web_url") else None,
                                                target_index = target_index,
                                                last_modified_date=(  
                                                    page.last_modified_date_time
                                                    if hasattr(page, "last_modified_date_time")
                                                    else None
                                                ),
                                                properties = {                                           
                                                "site_id":site_id,
                                                "accessibility":source.get('url_type')
                                                }
                                            )
                        permitted_users = []
                        try:
                            # Check if we should ingest users (boolean value from config)
                            if ingest_users:  # This is now a boolean True/False
                                list_item_id = page.id
                                page_permissions = []
                                if list_item_id:
                                    logging.info(f"Getting permissions for {page.name} using listItemId: {list_item_id}")
                                    page_permissions = await loop.run_in_executor(None, get_page_permissions,site_url,page.name)
                                else:
                                    logging.warning(f"No listItemId found for {page.name}")
                                
                                if page_permissions:
                                    logging.info(f"Permissions found for {page.name}: {len(page_permissions)} entries")
                                    user_access = page_permissions[0]['permissions'] if page_permissions else {"groups": [], "users": []}
                                    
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
                                        logging.info(f"PAGE {page.name} has 'Everyone except external users' permission")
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
                                        logging.info(f"Processed {len(unique_groups)} unique groups and {len(unique_users)} unique users for {page.name}")
                                else:
                                    logging.warning(f"No permissions returned for {page.name} (ID: {page.id})")
                            else:
                                # When ingest_users is False, use default permission
                                permitted_users = [{"name": "Everyone except external users"}]
                                logging.info(f"ingest_users is disabled, using default permission for {page.name}")
                                    
                        except Exception as perm_e:
                            logging.warning(f"Error getting permissions for {page.name} (ID: {page.id}): {perm_e}")
                            # Continue processing without permissions - use default
                            permitted_users = [{"name": "Everyone except external users"}]
                        
                        artefact_metadata.properties["permitted_users"] = permitted_users
                        all_pages.append(artefact_metadata)
                    except Exception as e:
                        logging.info(f"Exception {e} raised with page-id {page.id} and hence continue with next page")
                        continue
            except Exception as e:
                logging.info(f"Exception {e} raised with page url {url} and hence continue with next URL")
                continue
    
        return all_pages

    async def fetch_site_page_content(self, artefact_metadata: ArtefactMetadata):         
        """ Public method to read the content of sharepoint-page.
            Args:            
                artefact_metadata (ArtefactMetadata): metadata object, include arguments required for graphapi call.
            Returns:
                bytes: Actual content.
        """
        try:
            if not artefact_metadata.type == "aspx":
                logging.info("Can only retrieve the contents of aspx pages")
                return ""
            # Get the Page Details
            query_params = (
                GraphSitePageRequestBuilder.GraphSitePageRequestBuilderGetQueryParameters(
                    expand=["canvasLayout"]
                )
            )
            request_configuration = RequestConfiguration(
                query_parameters=query_params,
            )
            graph_site_page = (
                await self.graph_client.sites.by_site_id(artefact_metadata.properties['site_id'])
                .pages.by_base_site_page_id(artefact_metadata.artefact_id)
                .graph_site_page.get(request_configuration=request_configuration)
            )

            if graph_site_page.canvas_layout is None:
                logging.info(f"Content is not present in page - {graph_site_page.title}")
                return ""

            results = self.page_extractor.extract_contents(graph_site_page.canvas_layout)
            all_contents = []
            all_contents.extend(results.html_contents)
            all_contents.extend(results.video_links)
            return all_contents
        except Exception as e:
           logging.info(f"Exception raised and hence continue with next page content - {e}")
           return None
                 