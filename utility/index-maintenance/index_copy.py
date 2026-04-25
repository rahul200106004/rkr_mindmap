import os
from azure.search.documents import SearchClient
from azure.core.credentials import TokenCredential, AccessToken, AzureKeyCredential
from azure.search.documents import IndexDocumentsBatch
from azure.search.documents._generated.models import IndexAction, IndexActionType
from dotenv import load_dotenv
import time
from typing import Any, Optional, Protocol, runtime_checkable, TypedDict
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

load_dotenv()


def get_userids_and_groupids_based_on_weburl(weburl: str):
    url = weburl.lower()
    # access_map = {
    # "wiki.intranet.uniper.energy/": ("", "0b54b3e9-f74e-42ed-8b18-86c0d0fc914e"),
    # "service-now.com/": ("all", "all"),
    # "https://uniper.sharepoint.com/sites/cio-unipedia/": ("", ""),
    # "https://uniper.sharepoint.com/sites/cloudworks/": ("", ""),
    # "https://uniper.sharepoint.com/sites/cloudworksteam/": ("", ""),
    # "https://uniper.sharepoint.com/sites/cloudworkstecblog/": ("", ""),
    # "https://uniper.sharepoint.com/sites/azuredevops/": ("", ""),
    # "https://uniper.sharepoint.com/sites/docsavagetravelsecurity/": ("all", "all"),
    # "https://uniper.sharepoint.com/sites/doc_savage_team/": ("all", "all"),
    # }

    access_map = {
        "wiki.intranet.uniper.energy/": ("", "0b54b3e9-f74e-42ed-8b18-86c0d0fc914e")
    }

    userids = []
    groupids = []

    for pattern, (user, group) in access_map.items():
        if pattern in url:
            if user:
                userids.append(user)
            if group:
                groupids.append(group)
            break
    return (userids, groupids)


def get_snow_prod_urls(weburl: str, source: str):
    if target_environment.lower() == "prd":
        if source.lower() == "servicenow":
            return weburl.replace(
                "unipertest.service-now.com/", "uniperprod.service-now.com/"
            )
    return weburl


def copy_documents(source_client: SearchClient, target_client: SearchClient):
    logger.info("Testing access")
    doc_count = source_client.get_document_count()
    logger.info(f"Document count in source index: {doc_count}")
    results = source_client.search(search_text="*")
    for result_page in results.by_page():
        documents = []
        logger.info("Processing a page now")
        for doc in result_page:
            weburl = doc.get("weburl", "")
            source = doc.get("source", "")
            userids, groupids = get_userids_and_groupids_based_on_weburl(weburl)
            if len(userids) > 0 or len(groupids) > 0:
                if len(userids) > 0:
                    doc["users"] = userids
                else:
                    doc["users"] = []
                if len(groupids) > 0:
                    doc["groups"] = groupids
                else:
                    doc["groups"] = []
                
            doc["weburl"] = get_snow_prod_urls(weburl, source)
            documents.append(doc)

        if documents:
            target_client.upload_documents(documents=documents)
        # Reset for next page
        logger.info("Completed Processing a page moving to next")


source_ai_search_name = os.getenv("SOURCE_AI_SEARCH_NAME")
source_ai_search_index_name = os.getenv("SOURCE_AI_SEARCH_INDEX_NAME")
source_ai_search_key = os.getenv("SOURCE_AZURE_SEARCH_API_KEY")

target_ai_search_name = os.getenv("TARGET_AI_SEARCH_NAME")
target_ai_search_index_name = os.getenv("TARGET_AI_SEARCH_INDEX_NAME")
target_ai_search_key = os.getenv("TARGET_AZURE_SEARCH_API_KEY")
target_environment = os.getenv("TARGET_ENVIRONMENT")

source_ai_search_endpoint = f"https://{source_ai_search_name}.search.windows.net"
target_ai_search_endpoint = f"https://{target_ai_search_name}.search.windows.net"


source_client = SearchClient(
    endpoint=source_ai_search_endpoint,
    index_name=source_ai_search_index_name,
    credential=AzureKeyCredential(source_ai_search_key),
)

target_client = SearchClient(
    endpoint=target_ai_search_endpoint,
    index_name=target_ai_search_index_name,
    credential=AzureKeyCredential(target_ai_search_key),
)

logger.info(
    f"Copying documents from {source_ai_search_endpoint}:{source_ai_search_index_name} to {target_ai_search_endpoint}:{target_ai_search_index_name}..."
)

copy_documents(source_client, target_client)
logger.info("Documents copy completed.")
