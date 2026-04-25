import logging
import requests
import json
from datetime import datetime
from datetime import timezone
from bs4 import BeautifulSoup
import base64
import os,tempfile, uuid
from sources.confluence.confluence_api_client import ConfluenceApiClient
import traceback
from common.message_helper import MessageHelper
from common.blob_api_client import BlobHelper
from common.schemas import ArtefactIndexRequest,ArtefactMetadata
from common.metadata_db_context import MetadataDbContext
from common.configuration import CONFLUENCE_PAGES_TO_INGEST

class ConfluenceArtefactsIngestor():
    def __init__(self):
        """Initializes the Confluence artefacts ingestor."""
        self.api_client = ConfluenceApiClient()
        self.blob_helper = BlobHelper()
        self.message_helper = MessageHelper()
        self.db_context = MetadataDbContext()
        self.export_spaces = ['Hosting Framework']
        self.source = "confluence"
        self.target_blob_path = (
                f"{self.source}/{datetime.today().strftime('%Y-%m-%d-%H-%M-%S')}"
        )
        self.pages_to_ingest = CONFLUENCE_PAGES_TO_INGEST.split(';') if CONFLUENCE_PAGES_TO_INGEST!="" else None
        
    def download_and_encode_image(self,src):
        """
        Downloads an image from the given src URL and encodes it in base64.
        Args:
            src (str): The URL of the image to download.
        Returns:
            str: The base64 encoded string of the image.
        """
        headers = {
                "Authorization": "Bearer {}".format(self.api_client.token),
                "User-Agent": "python-script"
            }
        
        response = requests.get(src,headers=headers)
        if response.status_code==200:
            encoded_image = base64.b64encode(response.content).decode('utf-8')        
            return encoded_image
        else:
            raise Exception("Unable to connect to source url")
    
    def replace_img(self,html):
        """
        Replaces each <img> tag in the HTML with an <h2> tag whose text is the image's alt attribute,
        and the image itself is embedded as a base64 encoded <img> inside the header.
        Args:
            html (str): The HTML content containing <img> tags.
        Returns:
            str: The modified HTML content with <img> tags replaced.
        """
        soup = BeautifulSoup(html, "html.parser")
        img_tags = soup.find_all("img")
        image_counter = 0 
        for img in img_tags:
            if "/download/attachments/" in img.get("src"):
                if "http" not in img.get("src"):
                    src = self.api_client.base_url+img.get("src")
                else:
                    src = img.get("src")
            else:
                continue
            alt = img.get("alt", "")
            if alt == "":
                alt = f"Image-{image_counter + 1}"
                image_counter += 1
            try:
                encoded_img = self.download_and_encode_image(src)                
                if '.' in src:
                    ext = src.split('.')[-1].lower()
                    if ext in ['jpg', 'jpeg']:
                        img_type = 'jpeg'
                    elif ext == 'gif':
                        img_type = 'gif'
                    else:
                        img_type = 'png'
                else:
                    img_type = 'png'
                # Create header and image tags separately
                header = soup.new_tag("h2")
                header.string = alt
                img_tag = soup.new_tag('img', 
                                    src=f"data:image/{img_type};base64,{encoded_img}",
                                        alt=alt,width=str(700),height=str(500))
                # Replace the original img with header and img_tag
                img.insert_before(header)
                img.insert_before(img_tag)
                img.decompose()
            except Exception as e:
                # If image can't be fetched, replace with header with alt only
                logging.error(f"Error fetching image {src}: {e}")
                header = soup.new_tag("h2")
                header.string = f"{alt} (Image not available)"
                img.replace_with(header)
        return str(soup)

    def __form_html_and_write(self,page_id,page_title,page_content,folder_path: str):
        html_content = f""""
        <!DOCTYPE html>
        <html>
            <head>
                <title>{page_title}</title>
            </head>
            <body> 
                {page_content}
            </body>
        </html>
        """
        file_path = os.path.join(folder_path, f"{page_id}.html")
        with open(file_path, "wb") as converted_file:
            converted_file.write(html_content.encode("utf-8"))
        return file_path
    
    def process_page(self,page_id):
        page_html_content = self.api_client.fetch_page_content(page_id) 
        page_html_content = self.replace_img(page_html_content) 
        return page_html_content
    
    async def ingest_artefacts(self):
        """Ingests artefacts from Confluence.
        This function retrieves all spaces, checks if they are in the export list,
        and processes each space based on the specified mode (full or update).
        It fetches pages from each space, retrieves their content, and replaces images with base64 encoded versions.
        The processed HTML content can then be saved to Azure Blob Storage"""
        try:
            spaces = self.api_client.get_all_spaces()            
            logging.info(f"Retrieved {len(spaces)} spaces from Confluence.")
            logging.info(f"PAGES TO INGEST : {self.pages_to_ingest}")
            with tempfile.TemporaryDirectory() as temp_dir:
                for space in spaces:
                    if space['space_name'] not in self.export_spaces:
                        continue
                    else:                          
                        pages = self.api_client.get_all_pages(space_name=space['space_key'])
                        for page in pages:                                                      
                            page_id = page['id']                            
                            if self.pages_to_ingest!=None and page_id not in self.pages_to_ingest:
                                continue
                            title = page['title']  
                            page_last_updated = page['lastModified'] 
                            page_last_updated = datetime.strptime(page_last_updated, "%Y-%m-%d %H:%M:%S")                            
                            web_url = page['weburl']
                            logging.info(f"Processing page: {title} (ID: {page_id})")                             
                            page_meta_db_data = self.db_context.get_metadata(source=self.source,artefact_id=f"{page_id}")
                            if not page_meta_db_data:                                
                                logging.info(f"New record found Inserting metadata to db Space Name : {space['space_name']} Page ID : {page_id}")
                                # Define target_index with fallback logic
                                target_index = "serviceagents-confluence"
                                metadata = ArtefactMetadata(
                                    source=self.source,
                                    type="html",
                                    artefact_id=f"{page_id}",
                                    artefact_title=title,
                                    web_url=web_url,
                                    last_modified_date=page_last_updated,
                                    target_index=target_index,
                                    properties={
                                        "SpaceName": space["space_name"],
                                        "SpaceKey": space["space_key"]
                                        }
                                        )


                                metadata_db_id = self.db_context.add_metadata(metadata)
                                wikipage_html_content = self.process_page(page_id=page_id)
                                # Save in temp directory
                                html_content_path = self.__form_html_and_write(
                                    page_id=page_id,
                                    page_title=title,
                                    page_content=wikipage_html_content,
                                    folder_path=temp_dir,
                                )
                                # Add to Blob Store
                                blob_file_path = f"{self.target_blob_path}/{uuid.uuid4()}/{page_id}.html"
                                await self.blob_helper.upload_document(
                                    blob_file_path, html_content_path
                                )
                                # Finally Publish Message to Ingest
                                index_request = ArtefactIndexRequest(
                                    source=self.source,
                                    metadata_id=metadata_db_id,
                                    blob_path=blob_file_path,
                                    multi_file=False,  # here if we consider attachments, then download everything to a folder and set this True
                                )
                                await self.message_helper.send_message(index_request)
                                logging.info(f"Completed Processing article {page_id}")
                            else:
                                page_db_last_updated = page_meta_db_data.last_modified_date
                                page_db_last_updated = page_db_last_updated.strftime("%Y-%m-%d %H:%M:%S")
                                page_db_last_updated = datetime.strptime(page_db_last_updated, "%Y-%m-%d %H:%M:%S")
                                if page_last_updated <= page_db_last_updated:
                                    logging.info(f"No updates found in the space: {space['space_name']} page : {page_id} so skipping.")
                                else:                                   
                                    self.db_context.update_metadata_modified_date(id=page_meta_db_data.id, last_modified_date=page_last_updated)
                                    logging.info(f"Updates found in the space: {space['space_name']} page : {page_id}.")
                                    wikipage_html_content = self.process_page(page_id=page_id)
                                    # Save in temp directory
                                    html_content_path = self.__form_html_and_write(
                                        page_id=page_id,
                                        page_title=title,
                                        page_content=wikipage_html_content,
                                        folder_path=temp_dir,
                                    )
                                    # Add to Blob Store
                                    blob_file_path = f"{self.target_blob_path}/{uuid.uuid4()}/{page_id}.html"
                                    await self.blob_helper.upload_document(
                                        blob_file_path, html_content_path
                                    )
                                    # Finally Publish Message to Ingest
                                    index_request = ArtefactIndexRequest(
                                        source=self.source,
                                        metadata_id=page_meta_db_data.id,
                                        blob_path=blob_file_path,
                                        multi_file=False,  # here if we consider attachments, then download everything to a folder and set this True
                                    )
                                    await self.message_helper.send_message(index_request)
                                    logging.info(f"Completed Processing article {page_id}")
                            # break
                # return queue_messages
        except Exception as e:
            logging.error(f"Error during Confluence artefacts ingestion: {e}")
            logging.error(traceback.format_exc())
    