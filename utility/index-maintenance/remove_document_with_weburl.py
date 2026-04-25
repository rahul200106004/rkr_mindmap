import os
from azure.search.documents import SearchClient
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

load_dotenv()

ai_search_name = os.getenv("AI_SEARCH_NAME")
ai_search_index_name = os.getenv("AI_SEARCH_INDEX_NAME")
ai_search_key = os.getenv("AI_SEARCH_API_KEY")
web_urls_to_remove = os.getenv("WEB_URLS_TO_REMOVE", "").split(",")

source_ai_search_endpoint = f"https://{ai_search_name}.search.windows.net"

search_client = SearchClient(
    endpoint=source_ai_search_endpoint,
    index_name=ai_search_index_name,
    credential=AzureKeyCredential(ai_search_key),
)

logger.info(
    f"Removing documents from {source_ai_search_endpoint}:{ai_search_index_name}..."
)

for weburl in web_urls_to_remove:
    filter_query = f"weburl eq '{weburl}'"
    results = search_client.search(search_text="*", filter=filter_query)
    for result in results:
        search_client.delete_documents(documents=[result])
    logger.info("Documents removal completed.")
