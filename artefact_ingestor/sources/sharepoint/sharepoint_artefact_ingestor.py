import tempfile
import os
import logging
import json, uuid
from datetime import datetime
import pandas as pd
from bs4 import BeautifulSoup
import re
from sources.sharepoint.document.document_api_client import DocumentApiClient
from sources.sharepoint.list.list_api_client import ListApiClient
from sources.sharepoint.page.page_api_client import PageApiClient
from common.metadata_db_context import MetadataDbContext
from common.blob_api_client import BlobHelper
from common.message_helper import MessageHelper
from common.schemas import ArtefactIndexRequest


class SharePointArtefactsIngestor:
    def __init__(self):
        """ Initalize the objects of various helper class. """
        self.data_ingestion_config = None

        self.source = "sharepoint"
        self.db_context          = MetadataDbContext()
        self.document_api_client = DocumentApiClient()
        self.list_api_client     = ListApiClient()
        self.page_api_client     = PageApiClient()
        self.blob_helper         = BlobHelper()
        self.message_helper      = MessageHelper()

        # Load SharePoint source definitions from SQL (dbo.sharepoint_config)
        self.data_ingestion_config = {"sources": self._load_sources_from_db()}

    def _load_sources_from_db(self):
        """
        Reads SharePoint source rows from SQL table [dbo].[sharepoint_config] and returns
        a list of dicts matching the previous JSON structure, plus ingest flags.
        """
        # Fixed to your DDL defaults — no extra env required
        schema = "dbo"
        table = "sharepoint_config"

        def _split_to_list(val):
            if not val:
                return []
            parts = str(val).replace(",", ";").split(";")
            return [p.strip() for p in parts if p and p.strip()]

        sources = []
        query = f"""
            SELECT
                site_url,
                url_type,
                exclude_file_exts,
                exclude_list_types,
                exclude_drives,
                exclude_archives,
                ingest_documents,
                ingest_list,
                ingest_page,
                ingest_users,
                target_index,
                delete_archive,
                max_documents
            FROM [{schema}].[{table}]
        """

        try:
            with self.db_context.get_conn() as conn:
                cur = conn.cursor()
                cur.execute(query)
                rows = cur.fetchall()
                cols = [c[0] for c in cur.description]

                for r in rows:
                    rec = dict(zip(cols, r))

                    url = (rec.get("site_url") or "").rstrip("/")
                    name = url or "sharepoint-source"
                    url_type = (rec.get("url_type") or "").strip().lower() or "teams"

                    exclude_file_exts = _split_to_list(rec.get("exclude_file_exts"))
                    exclude_list_types = _split_to_list(rec.get("exclude_list_types"))
                    exclude_drives = _split_to_list(rec.get("exclude_drives"))
                    exclude_archives = _split_to_list(rec.get("exclude_archives"))

                    ingest_documents = self.db_context._yn(rec.get("ingest_documents"))
                    ingest_list      = self.db_context._yn(rec.get("ingest_list"))
                    ingest_page      = self.db_context._yn(rec.get("ingest_page"))
                    ingest_users     = self.db_context._yn(rec.get("ingest_users"))
                    target_index = rec.get("target_index")
                    delete_archive   = self.db_context._yn(rec.get("delete_archive"))
                    max_documents     = rec.get("max_documents")
                    
                    sources.append(
                        {
                            "name": name,
                            "url": url,
                            "url_type": url_type,
                            "exclude_file_exts": exclude_file_exts,
                            "exclude_list_types": exclude_list_types,
                            "exclude_drives": exclude_drives,
                            "exclude_archives":exclude_archives,
                            "ingest_documents": ingest_documents,
                            "ingest_list": ingest_list,
                            "ingest_page": ingest_page,
                            "ingest_users": ingest_users,
                            "target_index": target_index,
                            "delete_archive":delete_archive,
                            "max_documents":max_documents
                        }
                    )
        except Exception as e:
            logging.error(f"Error loading SharePoint config from SQL [{schema}].[{table}]: {e}")

        if not sources:
            logging.warning("No SharePoint sources found in SQL table; ingestion will be a no-op.")

        return sources

    def __save_file(self, content, file_path = None):
        """ Private method to save the content of file at file_path.
        Args:
            content (str): Actual content that needs to be saved.
            file_path (str): Path of the file where the content to be saved.
        Returns:
            None.
        """
        with open(file_path, "wb") as file:
            file.write(content)

    def _safe_filename(self, filename: str) -> str:
        """
        Sanitize filename to create a safe file name by replacing invalid
        characters and trimming whitespace.
        """
        if filename is not None:
            # Replace Windows-invalid chars: \ / : * ? " < > | and control chars
            filename = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "_", filename)
            filename = filename.rstrip(" .")
            # If sanitization results in an empty or whitespace-only name, use a default
            if not filename or not filename.strip():
                return "untitled"
            return filename
        else:
            return "untitled"

    async def __document_ingerstor(self, source, artefact_ids_processed):
        """ A private method compose the functionality for sharepoint-document ingestion.
        Args:
            source (dict): Dictionary object which contains the basic configuration to fetch the
                           right content for ingestion.
            artefact_ids_processed (set): Set to collect valid artefact_ids processed.
        Returns:
            None.
        """
        try:
            artefacts_metadata = await self.document_api_client.fetch_artefacts(source, "document")

            # Create a blobpath
            target_blob_path = (
                f"{self.source}/{datetime.today().strftime('%Y-%m-%d-%H-%M-%S')}"
            )
            with tempfile.TemporaryDirectory() as temp_dir:
                for artefact_metadata in artefacts_metadata:
                    artefact_ids_processed.add(artefact_metadata.artefact_id)
                    try:
                        unique_id = None  # Initialize at start of try block
                        (should_ingest, metadata) = self.db_context.should_ingest_artefact(
                                                self.source,
                                                artefact_metadata.artefact_id,
                                                artefact_metadata.last_modified_date.replace(tzinfo=None)
                                                )
                        if should_ingest == False:
                            logging.info(f"Skipping ingestion for document {artefact_metadata.artefact_title} as it already exists in metadata.")
                            continue

                        file_content = await self.document_api_client.download_file(
                                                artefact_metadata.properties['download_url'],
                                                artefact_metadata.properties['site_id'],
                                                artefact_metadata.properties['drive_id'],
                                                artefact_metadata.artefact_id,
                                                )
                        if file_content:
                            file_name = self._safe_filename(artefact_metadata.artefact_title)
                            file_path = os.path.join(temp_dir, file_name)
                            self.__save_file(file_content, file_path)
                            blob_file_path = f"{target_blob_path}/{uuid.uuid4()}/{file_name}"
                            await self.blob_helper.upload_document(
                                                    blob_file_path, file_path
                                                )
                            
                            if metadata is None:
                                unique_id = self.db_context.add_metadata(artefact_metadata)
                            else:
                                self.db_context.update_metadata_modified_date(
                                                    metadata.id,
                                                    artefact_metadata.last_modified_date
                                                )
                                unique_id = metadata.id
                            # Finally Publish Message to Ingest
                            index_request = ArtefactIndexRequest(
                                source=self.source,
                                metadata_id=unique_id,
                                blob_path=blob_file_path,
                                multi_file=False,
                            )
                            await self.message_helper.send_message(index_request)
                            logging.info(f"Sharepoint-document message sent for id : {unique_id}")
                        else:
                            logging.warning(f"No file content downloaded for {artefact_metadata.artefact_title}, skipping blob upload and indexing")
                    except Exception as e:
                        logging.error(f"Error: {e} during sharepoint-document ingestion for id:{unique_id}")
        except Exception as e:
            logging.error(f"Error during sharepoint-document ingestion: {e}")

    async def __list_ingestor(self, source, artefact_ids_processed):
        """ A private method compose the functionality for sharepoint-list ingestion.
        Args:
            source (dict): Dictionary object which contains the basic configuration to fetch the
                           right content for ingestion.
            artefact_ids_processed (set): Set to collect valid artefact_ids processed.
        Returns:
            None.
        """
        try:
            artefacts_metadata = await self.list_api_client.fetch_artefacts(source, "List")
            # Create a blobpath
            target_blob_path = (
                f"{self.source}/{datetime.today().strftime('%Y-%m-%d-%H-%M-%S')}"
            )

            with tempfile.TemporaryDirectory() as temp_dir:
                for artefact_metadata in artefacts_metadata:
                    try:
                        unique_id = None  # Initialize at start of try block
                        artefact_ids_processed.add(artefact_metadata.artefact_id)
                        (should_ingest, metadata) = self.db_context.should_ingest_artefact(
                                                self.source,
                                                artefact_metadata.artefact_id,
                                                artefact_metadata.last_modified_date.replace(tzinfo=None)
                                                )
                        if should_ingest == False:
                            logging.info(f"Skipping ingestion for list {artefact_metadata.artefact_title} as it already exists in metadata.")
                            continue

                        fields = await self.list_api_client.download_list_and_attachments(artefact_metadata)
                        if fields is not None and len(fields):
                            file_path = os.path.join(temp_dir, artefact_metadata.artefact_title+".csv")
                            del artefact_metadata.properties['list_items']
                            df = pd.json_normalize(fields)
                            df.to_csv(file_path, index=False)
                            blob_file_path = f"{target_blob_path}/{uuid.uuid4()}/{artefact_metadata.artefact_title+'.csv'}"
                            await self.blob_helper.upload_document(
                                                    blob_file_path, file_path
                                                )
                            
                            if metadata is None:
                                unique_id = self.db_context.add_metadata(artefact_metadata)
                            else:
                                self.db_context.update_metadata_modified_date(
                                                    metadata.id,
                                                    artefact_metadata.last_modified_date
                                                )
                                unique_id = metadata.id

                            index_request = ArtefactIndexRequest(
                                source=self.source,
                                metadata_id=unique_id,
                                blob_path=blob_file_path,
                                multi_file=False,
                            )
                            await self.message_helper.send_message(index_request)
                            logging.info(f"Sharepoint-list message sent for id : {unique_id}")
                        else:
                            logging.warning(f"No list data found for {artefact_metadata.artefact_title}, skipping processing")
                    except Exception as e:
                        logging.error(f"Error: {e} during sharepoint-list ingestion for id:{unique_id}")
        except Exception as e:
            logging.error(f"Error during sharepoint-list ingestion: {e}")

    async def __page_ingestor(self, source, artefact_ids_processed):
        """ A private method compose the functionality for sharepoint-page ingestion.
        Args:
            source (dict): Dictionary object which contains the basic configuration to fetch the
                           right content for ingestion.
            artefact_ids_processed (set): Set to collect valid artefact_ids processed.
        Returns:
            None.
        """
        try:
            artefacts_metadata = await self.page_api_client.fetch_artefacts(source, "aspx")
            # Create a blobpath
            target_blob_path = (
                f"{self.source}/{datetime.today().strftime('%Y-%m-%d-%H-%M-%S')}"
            )
            with tempfile.TemporaryDirectory() as temp_dir:
                for artefact_metadata in artefacts_metadata:
                    try:
                        unique_id = None  # Initialize at start of try block
                        artefact_ids_processed.add(artefact_metadata.artefact_id)
                        (should_ingest, metadata) = self.db_context.should_ingest_artefact(
                                                self.source,
                                                artefact_metadata.artefact_id,
                                                artefact_metadata.last_modified_date.replace(tzinfo=None)
                                                )
                        if should_ingest == False:
                            logging.info(f"Skipping ingestion for page {artefact_metadata.artefact_title} as it already exists in metadata.")
                            continue
                        html_content = await self.page_api_client.fetch_site_page_content(artefact_metadata)
                        if html_content:
                            # Join all HTML parts
                            body_content = "\n".join(html_content)

                            # Wrap with basic HTML structure
                            full_html = f"""
                            <!DOCTYPE html>
                            <html lang="en">
                            <head>
                                <meta charset="UTF-8">
                                <title>Extracted SharePoint Page</title>
                            </head>
                            <body>
                                {body_content}
                            </body>
                            </html>
                            """
                            soup = BeautifulSoup(full_html, "html.parser")
                            if soup.find():
                                logging.info(f"Valid file content read")
                                file_name = self._safe_filename(artefact_metadata.artefact_title)
                                file_path = os.path.join(temp_dir, file_name+".html")
                                with open(file_path, "w", encoding="utf-8") as f:
                                    f.write(str(soup))
                                blob_file_path = f"{target_blob_path}/{uuid.uuid4()}/{file_name+'.html'}"
                                await self.blob_helper.upload_document(
                                                        blob_file_path, file_path
                                                    )
                                
                                if metadata is None:
                                    unique_id = self.db_context.add_metadata(artefact_metadata)
                                else:
                                    self.db_context.update_metadata_modified_date(
                                                        metadata.id,
                                                        artefact_metadata.last_modified_date
                                                    )
                                    unique_id = metadata.id

                                index_request = ArtefactIndexRequest(
                                    source=self.source,
                                    metadata_id=unique_id,
                                    blob_path=blob_file_path,
                                    multi_file=False,
                                )
                                await self.message_helper.send_message(index_request)
                                logging.info(f"Sharepoint-page message sent for id : {unique_id}")
                            else:
                                logging.info(f"Not valid html content")
                    except Exception as e:
                        logging.error(f"Error: {e} during sharepoint-page ingestion for id:{unique_id}")
        except Exception as e:
            logging.error(f"Error during sharepoint-page ingestion: {e}")

    async def ingest_artefacts(self):
        """ A public method to initiate the ingestion process. """
        logging.info("Starting Sharepoint artefacts ingestion")
        for source in self.data_ingestion_config.get('sources', []):
            # Run each ingestor only if the corresponding flag is 'Y' (mapped to True)
            artefact_ids_processed = set()  # Collect all artefact_ids processed in this run
            if source.get("ingest_documents", False):
                await self.__document_ingerstor(source, artefact_ids_processed)
            if source.get("ingest_list", False):
                await self.__list_ingestor(source, artefact_ids_processed)
            if source.get("ingest_page", False):
                await self.__page_ingestor(source, artefact_ids_processed)
            logging.info(f"Sharepoint Ingestion completed for URL : {source.get('url')}")

            # Handling to delete archive/obsolete contents
            # In case delete_archive flag is set for this source url.
            if (source.get("delete_archive", False) and len(artefact_ids_processed) > 0):
                logging.info(f"Sharepoint deletion process triggered for URL : {source.get('url')}")
                url = source.get('url')
                if not url.endswith("/"):
                    url = url + "/"
                rows_updated = self.db_context.mark_artefacts_as_deleted(url, list(artefact_ids_processed))
                if rows_updated > 0 :
                    # Change: Publish message to loader to process deletions
                    delete_request = ArtefactIndexRequest(source_url = source.get('url'), action="delete_artefact")
                    await self.message_helper.send_message(delete_request)
                    logging.info("Published delete message to loader")

'''
import asyncio
obj = SharePointArtefactsIngestor()
asyncio.run(obj.ingest_artefacts())
'''

