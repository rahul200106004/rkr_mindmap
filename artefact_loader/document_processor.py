from schemas import ArtefactMetadata
import tiktoken, logging
from configuration import (
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    AZURE_AI_SEARCH_INDEX,
    AZURE_AI_SEARCH_NAME,
    AZURE_OPENAI_KEY,
    AZURE_OPENAI_ENDPOINT,
    AZURE_OPENAI_EMBEDDING_API_VERSION,
    AZURE_OPENAI_EMBEDDING_MODEL,
    AZURE_AI_SEARCH_KEY,
    IS_DEVELOPMENT
)
from openai import AzureOpenAI
from azure.search.documents import SearchClient
from azure.identity import DefaultAzureCredential
from azure.core.credentials import AzureKeyCredential
from dataclasses import asdict
from artefact_data_model import AISearchDocument
import uuid
from markitdown import MarkItDown
from typing import Dict


class DocumentProcessor:

    def __init__(self):
        self.md = MarkItDown()
        self.chunk_size = int(CHUNK_SIZE)
        self.chunk_overlap = int(CHUNK_OVERLAP)
        self.azure_open_ai_client = AzureOpenAI(
            azure_endpoint=AZURE_OPENAI_ENDPOINT,
            api_key=AZURE_OPENAI_KEY,
            api_version=AZURE_OPENAI_EMBEDDING_API_VERSION,
        )

    async def process_document(
        self, document_contents: list[str], metadata: ArtefactMetadata
    ) -> str:
        search_client = self.__get_search_client(metadata)
        logging.info("Checking for existing documents")
        self.__delete_existing_documents(metadata, search_client)
        logging.info("Existing documents checked and deleted if any")
        for document_content in document_contents:
            logging.info(f"Processing document content : {document_content}")
            chunks = self.__chunk_markdown(document_content)
            logging.info(f"Chunked document to {len(chunks)}")
            embeddings = self.__vectorize_chunks(chunks)
            logging.info("Vectorized data")
            self.__upload_to_ai_search(chunks, embeddings, metadata, search_client)
            logging.info("Uploaded to search index")

    def __get_search_client(self, metadata: ArtefactMetadata) -> SearchClient:
        search_index_name = (
            f"{metadata.target_index}"            
        )
        credential = AzureKeyCredential(AZURE_AI_SEARCH_KEY) if IS_DEVELOPMENT == "Y" else DefaultAzureCredential()
        return SearchClient(
            endpoint=f"https://{AZURE_AI_SEARCH_NAME}.search.windows.net",
            index_name=search_index_name,
            credential=credential,
        )

    def __chunk_markdown(self, markdown: str) -> list[str]:
        enc = tiktoken.get_encoding("cl100k_base")
        tokens = enc.encode(markdown)
        chunks: list[str] = []
        i = 0
        while i < len(tokens):
            chunk_tokens = tokens[i : i + self.chunk_size]
            chunk = enc.decode(chunk_tokens)
            chunks.append(chunk)
            i += self.chunk_size - self.chunk_overlap
        return chunks

    def __vectorize_chunks(self, chunks: list[str]) -> list[list[float]]:
        embeddings: list[list[float]] = []
        batch_size = 16
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i : i + batch_size]
            response = self.azure_open_ai_client.embeddings.create(
                input=batch, model=AZURE_OPENAI_EMBEDDING_MODEL
            )
            batch_embeddings = [e.embedding for e in response.data]
            embeddings.extend(batch_embeddings)
        return embeddings

    def __upload_to_ai_search(
        self,
        chunks: list[str],
        embeddings: list[list[float]],
        metadata: ArtefactMetadata,
        search_client: SearchClient,
    ):
        """
        Uploads chunks and their embeddings to Azure AI Search.
        Each chunk is a document with a vector field.
        """
        logging.info(
            f"Uploading {len(chunks)} chunks to AI Search for {metadata.source} and {metadata.artefact_id}"
        )

        tags = [
            f"__artefact_type:{metadata.type}",
            f"__artefact_title:{metadata.artefact_title}",
        ]
        related_artefacts = (
            metadata.associated_artefacts if metadata.associated_artefacts else []
        )

        users = ["all"]  # Default to all for public access
        groups = ["all"]  # Default to all for public access

        if metadata.properties:
            for property_key in metadata.properties:
                if property_key != "permitted_users":  # Skip permitted_users as we'll handle it separately
                    tags.append(f"{property_key}:{metadata.properties[property_key]}")
            
            # Check if the document is accessible to everyone
            is_public = any(
                isinstance(item, dict) and item.get("name") == "Everyone except external users"
                for item in metadata.properties.get("permitted_users", [])
            )
            
            if not is_public:
                # Separate users and groups based on type for restricted access
                unique_users = set()
                unique_groups = set()
                
                for item in metadata.properties.get("permitted_users", []):
                    # Handle both string IDs and object formats
                    if isinstance(item, str):
                        # String items represent Azure object IDs of individual users
                        unique_users.add(item)
                    elif isinstance(item, dict):
                        if item.get("azure_object_id"):
                            item_type = item.get("type", "").lower()
                            if item_type == "azure_ad_group":
                                unique_groups.add(item["azure_object_id"])
                            else:
                                unique_users.add(item["azure_object_id"])
                
                # Set final users and groups based on found permissions
                if unique_users or unique_groups:
                    # If any permissions are specified, set to empty lists for unspecified categories
                    users = list(unique_users) if unique_users else []
                    groups = list(unique_groups) if unique_groups else []

                    #AI Search have limitations on number of users/groups per document
                    users = users[:31]
                    groups = groups[:31]

                # If no permissions are found, keep default ["all"] as fallback
            # For public documents, keep default ["all"]

        docs: list[dict[str, object]] = []
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            doc_tags = tags + [f"__order:{i}"]
            doc = AISearchDocument(
                id=str(uuid.uuid4()),
                source=metadata.source.lower(),
                artefact_id=metadata.artefact_id.lower(),
                tags=doc_tags,
                chunk_content=chunk,
                weburl=metadata.web_url,
                related_artefacts=related_artefacts,
                embedding=embedding,
                last_modified_date=(
                    metadata.last_modified_date.strftime("%Y-%m-%dT%H:%M:%SZ")
                    if metadata.last_modified_date
                    else None
                ),
                users=users,
                groups=groups,
            )
            docs.append(asdict(doc))

        search_client.upload_documents(documents=docs)

    def __get_existing_documents(
        self, metadata: ArtefactMetadata, search_client: SearchClient
    ) -> list[Dict]:
        existing_documents = []
        logging.info(
            f"Fetching existing documents for {metadata.source} and {metadata.artefact_id}"
        )
        search_results = search_client.search(
            search_text="",
            filter=f"source eq '{metadata.source.lower()}' and artefact_id eq '{metadata.artefact_id.lower()}'",
            include_total_count=True,
            top=100,
            headers={"x-ms-enable-elevated-read": "true"},
        )
        for search_result in search_results:
            existing_documents.append(search_result)
        logging.info(
            f"Found {len(existing_documents)} existing documents for {metadata.source} and {metadata.artefact_id}"
        )
        return existing_documents

    def __delete_existing_documents(
        self, metadata: ArtefactMetadata, search_client: SearchClient
    ):
        existing_documents = self.__get_existing_documents(metadata, search_client)
        if existing_documents:
            logging.info(
                f"Deleting {len(existing_documents)} existing documents for {metadata.source} and {metadata.artefact_id}"
            )
            search_client.delete_documents(documents=existing_documents)
            logging.info("Deletion complete")
        else:
            logging.info("No existing documents to delete")
    
    async def delete_artefact_from_index(self, target_index: str, artefact_id: str):
        """
        Deletes all documents for a given artefact_id from the specified index.
        """
        credential = AzureKeyCredential(AZURE_AI_SEARCH_KEY) if IS_DEVELOPMENT == "Y" else DefaultAzureCredential()
        search_client = SearchClient(
            endpoint=f"https://{AZURE_AI_SEARCH_NAME}.search.windows.net",
            index_name=target_index,
            credential=credential
        )
        
        # Find documents with the artefact_id
        search_results = search_client.search(
            search_text="",
            filter=f"artefact_id eq '{artefact_id.lower()}'",
            select=["id"],
            top=100,
            headers={"x-ms-enable-elevated-read": "true"},
        )
        ids_to_delete = [result['id'] for result in search_results]
        
        if ids_to_delete:
            search_client.delete_documents(documents=[{"id": id} for id in ids_to_delete])
            logging.info(f"Deleted {len(ids_to_delete)} documents for artefact_id {artefact_id}")
        else:
            logging.info(f"No documents found for artefact_id {artefact_id}")
