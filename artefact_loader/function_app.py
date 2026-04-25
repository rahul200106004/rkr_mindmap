import azure.functions as func
import logging, traceback
import tempfile
from blob_helper import BlobHelper
from document_converter import DocumentConverter
from docsavage_document_converter import DocSavageDocumentConverter
from schemas import ArtefactLoadRequest, ArtefactIndexRequest
from metadata_db_context import MetadataDbContext
from document_processor import DocumentProcessor


app = func.FunctionApp()

logging.basicConfig(level=logging.DEBUG)


@app.queue_trigger(
    arg_name="azqueue",
    queue_name="%AZURE_STORAGE_ARTEFACT_LOAD_QUEUE_NAME%",
    connection="AzureWebJobsStorage",
)
async def artefact_loader(azqueue: func.QueueMessage):
    request_json = azqueue.get_json()
    if request_json is None:
        logging.error(
            "Invalid content type for the message. Received message is: %s",
            azqueue.get_body().decode("utf-8"),
        )
        raise TypeError("Only json messages are allowed")

    logging.info("Processing message: %s", request_json)
    artefact_request = ArtefactIndexRequest.model_validate(request_json)
    if "delete_artefact" == artefact_request.action:
        logging.info("Delete Artefacts")
        await process_deleted_artefacts()
    else:
        # Normal ingestion 
        #artefact_request.action == "update_artefacts"
        logging.info("Load Artefacts")
        await process_document(artefact_request)

async def _get_document_converter_for_source(app_source):
    if "docsavage" == app_source:
        logging.info(f"DocSavageDocumentConverter initailized for source:{app_source}")
        return DocSavageDocumentConverter()
    else:
        logging.info(f"DocumentConverter initailized for source:{app_source}")
        return DocumentConverter()
                         
async def process_document(artefact_request: ArtefactIndexRequest):
    # Initialize objects
    db_context = MetadataDbContext()
    blob_helper = BlobHelper()
    # Get artefact metadata from database
    metadata = db_context.get_metadata(artefact_request.metadata_id)
    document_converter = await _get_document_converter_for_source(metadata.target_index.split("-")[-1])
    document_processor = DocumentProcessor()
    with tempfile.TemporaryDirectory() as temp_dir:
        try:
            logging.info(f"Downloading from path : {artefact_request.blob_path}")
            document_paths = await blob_helper.download_files(
                artefact_request, temp_dir
            )
            document_contents = []
            # Convert the document into markdown
            for document_path in document_paths:
                logging.info(f"Converting document: {document_path}")
                markdown_content = await document_converter.convert_document(
                    document_path
                )
                if not markdown_content or markdown_content.strip().isspace():
                    logging.warning(f"No content converted for {document_path}")
                    continue
                document_contents.append(markdown_content)

            logging.info(f"Document conversion to markdown completed: {document_path}")

            if document_contents and len(document_contents) > 0:
                logging.info(f"Processing document: {document_path}")
                await document_processor.process_document(document_contents, metadata)
                logging.info("Document Ingestion completed")
                await blob_helper.delete_files(artefact_request)     
            else:
                logging.warning("No document content found for processing")                 
        except Exception as ex:
            logging.error("Document Ingestion Failed", exc_info=ex)
        finally:
            # Ensure sessions are closed in case of exceptions.
            await blob_helper.close()

async def process_deleted_artefacts():
    """
    Processes artefacts marked as deleted: deletes them from the index and marks as purged.
    """
    db_context = MetadataDbContext()
    document_processor = DocumentProcessor()
    
    # Get artefacts that are deleted but not purged
    deleted_artefacts = db_context.get_deleted_artefacts_not_purged()
    
    for artefact in deleted_artefacts:
        artefact_id = artefact.artefact_id  # artefact_id
        target_index = artefact.target_index  # target_index
        
        try:
            # Delete from index
            await document_processor.delete_artefact_from_index(target_index, artefact_id)
            # Mark as purged
            db_context.mark_artefact_as_purged(artefact[0])  #get id
            logging.info(f"Purged artefact {artefact_id} from index {target_index}")
        except Exception as ex:
            logging.error(f"Failed to purge artefact {artefact_id}", exc_info=ex)
