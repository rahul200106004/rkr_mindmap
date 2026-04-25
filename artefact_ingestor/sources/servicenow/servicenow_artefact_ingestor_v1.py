import os, tempfile, logging, uuid
from datetime import datetime
from sources.servicenow.servicenow_api_client_v1 import ServiceNowApiClientV1
from sources.servicenow.schemas import KBArticleInfo, KBArticleBaseInfo
from common.blob_api_client import BlobHelper
from common.message_helper import MessageHelper
from common.schemas import ArtefactIndexRequest, ArtefactMetadata
from common.metadata_db_context import MetadataDbContext
from common.configuration import SERVICENOW_UI_BASE_URL
 
 
class ServiceNowArtefactIngestorV1:
    def __init__(self):
        self.api_client = ServiceNowApiClientV1()
        self.blob_helper = BlobHelper()
        self.message_helper = MessageHelper()
        self.db_context = MetadataDbContext()
        self.source = "servicenow"
 
    async def ingest_artefacts(self):
        # Create a Temp File for Processing
        with tempfile.TemporaryDirectory() as temp_dir:
 
            # Create a blobpath
            target_blob_path = (
                f"{self.source}/{datetime.today().strftime('%Y-%m-%d-%H-%M-%S')}"
            )
 
            # Get KB Article metadata first
            kb_articles_to_ingest = await self.api_client.get_kb_article_base_info()
 
            for kb_article in kb_articles_to_ingest:
               
                logging.info(f"Processing article {kb_article}")

                # Check in db whether this article needs to be ingested
                (should_ingest, metadata) = self.db_context.should_ingest_artefact(
                    self.source, kb_article.sys_id, kb_article.sys_updated_on_date
                )
 
                if should_ingest == False:
                    logging.info(
                        f"Skipping Service Now KB Article with Id :{kb_article.sys_id} is already ingested and has no modifications"
                    )
                    continue
 
                # if needs to be ingested
                kb_article_text = await self.api_client.get_kb_article_content(
                    kb_article
                )
 
                if kb_article_text is not None:
 
                    enriched_html, extracted_attachments = await self.api_client.enrich_html_with_attachments(
                        kb_article_text.text, kb_article_text.sys_id)
                     
                    # Save Content as HTML
                    html_content_path = self.__form_html_and_write(
                        enriched_html,kb_article_text.sys_id, kb_article_text.number, kb_article_text.short_description,
                        temp_dir,
                    )
                   
                    # Add to Blob Store. Making a specifc path for each article so that 
                    # related attachments can be stored in the same folder
                    kb_article_blob_path = f"{target_blob_path}/{uuid.uuid4()}"
                    blob_file_path = f"{kb_article_blob_path}/{kb_article_text.sys_id}.html"
                    
                    await self.blob_helper.upload_document(
                        blob_file_path, html_content_path
                    )
 
                    # Upload extracted video/pdf attachments to blob
                    for filename, content in extracted_attachments:
                        attachment_blob_path = f"{kb_article_blob_path}/{filename}"
                        await self.blob_helper.upload_bytes(attachment_blob_path, content)
 
                    # Update Metadata DB
                    metadata = self.__update_metadata(
                        kb_article_text, metadata, kb_article
                    )
 
                    # Finally Publish Message to Ingest
                    index_request = ArtefactIndexRequest(
                        source=self.source,
                        metadata_id=metadata.id,
                        blob_path=blob_file_path,
                        multi_file=len(extracted_attachments) > 0,  # here if we consider attachments, then download everything to a folder and set this True
                    )
                    await self.message_helper.send_message(index_request)
                    logging.info(f"Completed Processing article {kb_article}")
                else:
                    logging.warning(
                        f"Unable to get text from KB Article :{kb_article.sys_id}"
                    )
 
    def __form_html_and_write(self, html_content: str, sys_id: str, number: str, short_desc: str, folder_path: str):
        title = f"{number}-{short_desc}"    
        html_template = f""""
        <!DOCTYPE html>
        <html>
            <head>
                <title>{title}</title>
            </head>
            <body>
                {html_content}
            </body>
        </html>
        """
        file_path = os.path.join(folder_path, f"{sys_id}.html")
        with open(file_path, "wb") as converted_file:
            converted_file.write(html_template.encode("utf-8"))
        return file_path
 
    def __update_metadata(
        self,
        kb_article_text: KBArticleInfo,
        metadata: ArtefactMetadata,
        base_info: KBArticleBaseInfo,
    ):
        # New Record insert metadata
        if not metadata:
            logging.info(
                f"Metadata for ServiceNow KB Article {kb_article_text.sys_id} does not exists. Creating now"
            )
            metadata = ArtefactMetadata(
                source=self.source,
                type="html",
                artefact_id=kb_article_text.sys_id,
                artefact_title=f"{kb_article_text.number}-{kb_article_text.short_description}",
                web_url=f"{SERVICENOW_UI_BASE_URL}{kb_article_text.sys_id}",
                last_modified_date=base_info.sys_updated_on_date,
                target_index="serviceagents-servicenow",
                properties={"number": kb_article_text.number,
                            "language": kb_article_text.language,
                            "article_id": kb_article_text.article_id, },
                            )

            metadata_id = self.db_context.add_metadata(metadata)
            metadata.id = metadata_id
        else:
            logging.info(
                f"Metadata for ServiceNow KB Article {kb_article_text.sys_id} already exists, updating the modified date"
            )
            self.db_context.update_metadata_modified_date(
                metadata.id, base_info.sys_updated_on_date
            )
        return metadata
 