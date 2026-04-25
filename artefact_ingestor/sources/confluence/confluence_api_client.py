import logging
import requests
from datetime import datetime
from datetime import timezone
import os
from common.configuration import CONFLUENCE_BASE_URL,CONFLUENCE_TOKEN

class ConfluenceApiClient:
    def __init__(self):
        """ Initializes the Confluence API client with base URL and token.
        The base URL points to the Confluence instance and the token is used for authentication.
        """
        self.base_url = CONFLUENCE_BASE_URL
        self.token= CONFLUENCE_TOKEN

    def api_call(self,url):
        """ Makes an API call to the specified URL with the required headers.
        Args:            
            url (str): The URL to make the API call to.
        Returns:
            dict: The JSON response from the API call, or None if an error occurs.
        """
        headers = {
            "Authorization": "Bearer {}".format(self.token),
            "User-Agent": "python-script"
        }
        response = requests.get(url, headers=headers)

        if response.status_code == 200:
            return response.json()
        else:
            raise Exception("Unable to connect to comfluence api")
        
    
    def get_all_spaces(self):
        """ Retrieves all spaces from the Confluence instance.
        Returns:
            list: A list of dictionaries containing space names and keys.
        """
        spaces = []
        start = 0
        limit = 20
        while True:
            url = f"{self.base_url}/rest/api/space?type=space&start={start}&limit={limit}&expand=metadata"
            data = self.api_call(url)
            for result in data.get('results', []):
                spaces.append({
                    "space_name": result['name'],
                    "space_key": result['key']
                })
            
            if "_links" in data and "next" in data["_links"]:
                start += limit
            else:
                break
        return spaces
        
    def get_space_homepage_id(self, space_name):
        """ Retrieves the homepage ID of a given space.
        Args:
            space_name (str): The name of the space to retrieve the homepage ID for.
        Returns:
            str: The ID of the homepage for the specified space.
        """
        url = f"{self.base_url}/rest/api/space/{space_name}?expand=homepage"
        data = self.api_call(url)
        homepage_id = data['homepage']['id']
        return homepage_id
    
        
    def get_all_pages(self,space_name):    
        """ Retrieves all pages in a given space.
        Args:
            space_name (str): The name of the space to retrieve pages from.
        Returns:
            list: A list of dictionaries containing page titles, IDs, and last modified dates.
        """
        pages = []
        start = 0
        limit = 100
        while True:
            url = f'{self.base_url}/rest/api/content?spaceKey={space_name}&type=page&start={start}&limit={limit}&expand=version,metadata'        
            data = self.api_call(url)                
            for result in data.get('results', []):
                last_modified = datetime.strptime(result['version']['when'], "%Y-%m-%dT%H:%M:%S.%f%z")
                last_modified = last_modified.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                pages.append({
                    "title": result['title'],
                    "id": result['id'],
                    "lastModified": last_modified,    
                    "weburl" : f"{self.base_url}{result['_links']['webui']}"            
                })            
            if "_links" in data and "next" in data["_links"]:
                start += limit
            else:
                break
        pages = sorted(pages, key=lambda x: datetime.strptime(x['lastModified'], "%Y-%m-%d %H:%M:%S"), reverse=True)  # Sort by last modified date in descending order
        return pages

    def get_last_modified_date(self,space_name):
        """ Retrieves the last modified date of the most recently modified page in a given space.
        Args:
            space_name (str): The name of the space to check.
        Returns:
            str: The last modified date in the format "dd-mm-yyyy HH:MM".
            list: A list of dictionaries containing page titles, IDs, and last modified dates.
        """
        pages = self.get_all_pages(space_name)
        pages = sorted(pages, key=lambda x: datetime.strptime(x['lastModified'], "%Y-%m-%d %H:%M:%S"), reverse=True)  # Sort by last modified date in descending order
        last_modified = pages[0]['lastModified']
        return last_modified,pages
     
    def fetch_page_content(self,page_id):
        """ Fetches the content of a page by its ID.
        Args:
            page_id (str): The ID of the page to fetch content from.
        Returns:
            str: The HTML content of the page with images replaced by base64 encoded images.
        """
        url = f'{self.base_url}/rest/api/content/{page_id}?expand=children.page,children.attachment,body.view.value,body.storage.value'
        json_data = self.api_call(url)                       
        body_content =  json_data["body"]["view"]["value"]                                
        return body_content
            
    