from ai.artefact_model import ArtefactSearchResult, ArtefactMinimalMetadata
from configuration import (
    AZURE_AI_SEARCH_KEY,
    AZURE_AI_SEARCH_NAME,
    AZURE_AI_SEARCH_INDEX,
    AZURE_OPENAI_EMBEDDING_MODEL,
    AI_SOURCES,
    DEFAULT_AI_SOURCES    
)
from azure.search.documents.aio import SearchClient
from azure.core.credentials import AzureKeyCredential
from azure.search.documents.models import VectorizedQuery
import logging
import re
from common.kernel_utilities import initialize_embedding_client
from common.request_context import RequestContext
 
 
class AISearchClient:

    def __init__(self, context: RequestContext):
        self.embedding_client = initialize_embedding_client(context)
        self.search_clients = {}
        self.__initialize_search_clients()
        self.user_token = context.user_access_token
        self.abbreviation_map = None  # Cache abbreviation map
        self.ABBREVIATIONS_FILE_NAME = 'acronyms.xlsx'  # TODO: Verify this filename matches the actual file name in the SharePoint index
    
    def __initialize_search_clients(self):
        sources = AI_SOURCES.split(";")
        for source in sources:
            self.search_clients[source] = self.__build_search_client(source)
    
    def __build_search_client(self, index_name: str):
        return SearchClient(
            endpoint=f"https://{AZURE_AI_SEARCH_NAME}.search.windows.net",
            credential=AzureKeyCredential(AZURE_AI_SEARCH_KEY),
            index_name=f"{AZURE_AI_SEARCH_INDEX}-{index_name}",
        )
    
    async def __generate_question_embedding(self, query: str):
        embedding = await self.embedding_client.embeddings.create(
            input=query, model=AZURE_OPENAI_EMBEDDING_MODEL
        )
        return embedding.data[0].embedding

    def __enrich_query(self, query: str, abbr_map: dict, reverse_map: dict) -> str:
        """
        Enrich query by replacing first occurrence of abbreviation or full form with 'Full (ABBR)' if not already present.
        """
        for abbr, full in abbr_map.items():
            canonical = f"{full} ({abbr})"
            if canonical.lower() in query.lower():
                continue
            if re.search(rf"\b{re.escape(abbr)}\b", query, re.IGNORECASE):
                return re.sub(rf"\b{re.escape(abbr)}\b", canonical, query, count=1, flags=re.IGNORECASE)
            if re.search(rf"\b{re.escape(full)}\b", query, re.IGNORECASE):
                return re.sub(rf"\b{re.escape(full)}\b", canonical, query, count=1, flags=re.IGNORECASE)
        return query
    
    async def __load_abbreviations_from_sharepoint_index(self) -> dict:
        """Load abbreviation mappings from abbreviation artefact in 'sharepoint' index."""
        if self.abbreviation_map is not None:
            return self.abbreviation_map  # Use cached map
 
        abbreviation_map = {}
        try:
            ai_indexes = self.__get_ai_indexes(source="sharepoint")
            for index in ai_indexes:
                logging.info(f"Fetching abbreviation artefact from index: {index._index_name}")
                # Fetch up to 1000 chunks from the acronyms.xlsx file.
                # Adjust 'top' if the number of abbreviations is expected to exceed 1000, or if the file grows.
                search_results = await index.search(
                    search_text=self.ABBREVIATIONS_FILE_NAME,  # Look for the abbreviations artefact
                    select=["chunk_content"],
                    top=1000,
                    headers={"x-ms-query-source-authorization": self.user_token},
                )
                # Collect all chunk_contents from all artefacts
                all_contents = []
                async for result in search_results:
                    content = result.get("chunk_content", "")
                    if content:
                        all_contents.append(content)
                # Merge all contents into one string, then split into lines
                merged_content = "\n".join(all_contents)
                logging.info(f"Merged abbreviation artefact content length: {len(merged_content)}")
                if not merged_content.strip():
                    logging.warning(f"No abbreviation content found in index: {index._index_name}")
                    continue
                lines = [line.strip() for line in merged_content.split("\n") if line.strip()]
                for line in lines:
                    # Support separators: tab (\t), colon (:), or pipe (|) for different data sources (Excel, manual edits, legacy formats).
                    # The regex splits on any of these characters, handling multiple consecutive ones by filtering empty parts.
                    parts = re.split(r"[\t:|]", line)
                    # Remove empty strings from split results
                    parts = [p for p in parts if p.strip()]
                    if len(parts) >= 2:
                        abbreviation_map[parts[0].strip().upper()] = parts[1].strip()
                await index.close()
            logging.info(f"Abbreviation map loaded: {abbreviation_map}")
        except Exception as e:
            logging.error(f"Failed to load abbreviations: {e}")
            abbreviation_map = {}
 
        self.abbreviation_map = abbreviation_map
        return abbreviation_map
   
    def __build_reverse_abbreviation_map(self, abbr_map: dict) -> dict:
        """Builds a reverse map: full form (lowercase) -> abbreviation."""
        reverse_map = {}
        for abbr, full in abbr_map.items():
            key = full.strip().lower()
            # Prefer shorter abbreviations if duplicate full forms
            if key not in reverse_map or len(abbr) < len(reverse_map[key]):
                reverse_map[key] = abbr
        return reverse_map
 
    async def search(self, query: str, source: str | None) -> list[str]:
        """Perform search using a single enriched query that covers both abbreviation and full form mapping."""
        default_memory_source = ",".join(DEFAULT_AI_SOURCES.split(";"))
        if not source or source.strip().upper() == "NA":
            source = default_memory_source

        abbreviation_map = await self.__load_abbreviations_from_sharepoint_index()
        reverse_map = self.__build_reverse_abbreviation_map(abbreviation_map)
        enriched_query = self.__enrich_query(query, abbreviation_map, reverse_map)
        logging.info(f"Final enriched query: {enriched_query}")

        ai_indexes = self.__get_ai_indexes(source=source.lower() if source else None)
        logging.info(f"Targeting indexes: {[index._index_name for index in ai_indexes]}")

        question_vector = await self.__generate_question_embedding(enriched_query)
        vector_query = VectorizedQuery(
            vector=question_vector, k_nearest_neighbors=50, fields="embedding"
        )
        search_result_list = []
        for index in ai_indexes:
            logging.info(f"Searching index : {index._index_name} with query: {enriched_query}")
            search_results = await index.search(
                search_text=None,
                vector_queries=[vector_query],
                select=["tags", "weburl", "chunk_content", "source", "artefact_id"],
                top=3,
                headers={"x-ms-query-source-authorization": self.user_token},
            )
            async for search_result in search_results:
                artefact = ArtefactSearchResult(
                    weburl=search_result["weburl"],
                    tags=search_result["tags"],
                    chunk_content=search_result["chunk_content"],
                    source=search_result["source"],
                    artefact_id=search_result["artefact_id"],
                    score=search_result["@search.score"],
                )
                search_result_list.append(artefact)
            await index.close()

        search_result_list.sort(key=lambda x: x.score, reverse=True)
        formatted_results = self.__format_results(search_result_list)
        logging.info(f"Returning {len(formatted_results)} search results. Enriched='{enriched_query}'")
        return formatted_results
    
    async def get_latest_records(self, source: str | None) -> list[str]:
        search_result_list = []
        ai_indexes = self.__get_ai_indexes(source=source.lower() if source else None)
        for index in ai_indexes:
            logging.info(f"Fetching latest records from index: {index._index_name}")
            search_results = await index.search(
                search_text="*",
                select=["tags", "source", "weburl", "last_modified_date"],
                order_by=["last_modified_date desc"],
                top=50,
                headers={"x-ms-query-source-authorization": self.user_token},
            )
            async for search_result in search_results:
                artefact = ArtefactMinimalMetadata(
                    tags=search_result.get("tags", []),
                    weburl=search_result.get("weburl", ""),
                    source=search_result.get("source", ""),
                    last_modified_date=search_result.get("last_modified_date", None),
                )
                if any(x.weburl == artefact.weburl for x in search_result_list):
                    logging.info(f"Skipping artefact with weburl: {artefact.weburl}")
                else:
                    search_result_list.append(artefact)

            await index.close()
        return self.__format_metadata(search_result_list)
 
    def __get_ai_indexes(self, source: str) -> list[SearchClient]:
        ai_indexes = []
        if source:
            normalized_source = source.lower()
            known_sources = list(self.search_clients.keys())
 
            if "," in normalized_source:
                requested_sources = [s.strip() for s in normalized_source.split(",")]
                for req_source in requested_sources:
                    if req_source in known_sources:
                        ai_indexes.append(self.search_clients[req_source])
            else:
                for known_source in known_sources:
                    if re.search(rf"\b{re.escape(known_source.lower())}\b", normalized_source):
                        ai_indexes.append(self.search_clients[known_source])
 
            if not ai_indexes:
                ai_indexes = list(self.search_clients.values())
        else:
            ai_indexes = list(self.search_clients.values())
        return ai_indexes
 
    def __format_results(self, search_results: list[ArtefactSearchResult]) -> list[str]:
        search_results.sort(key=lambda x: x.score, reverse=True)
        formatted_results = []
        for result in search_results:
            title = self.__get_artefact_title(result.tags)
            source = f"Source: {result.source}"
            artefact_identifier = f"Artefact Identifier: {result.artefact_id}"
            reference = f"Reference : {title} [{result.weburl}]"
            formatted_results.append(
                f"{result.chunk_content} \n {source} \n {artefact_identifier} \n {reference}"
            )
        return formatted_results
    
    def __format_metadata(
        self, search_results: list[ArtefactMinimalMetadata]
    ) -> list[str]:
        logging.info(f"{search_results}")
        formatted_results = []
        for result in search_results:
            title = self.__get_artefact_title(result.tags)
            formatted_results.append(
                f"[{title}] ({result.weburl}) - {result.last_modified_date}"
                if title
                else f"{result.weburl} - {result.last_modified_date}"
            )
        return formatted_results
 
    def __get_artefact_title(self, tags: list[str]) -> str:
        for tag in tags:
            if tag.startswith("__artefact_title:"):
                return tag.split(":", 1)[1].strip()
        return ""