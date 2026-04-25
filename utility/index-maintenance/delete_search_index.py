import os
from azure.search.documents.indexes import SearchIndexClient
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv

load_dotenv()

service_endpoint = f"https://{os.environ["AZURE_SEARCH_NAME"]}.search.windows.net" 
index_name = os.environ["AZURE_SEARCH_INDEX_NAME"]
key = os.environ["AZURE_SEARCH_API_KEY"]

index_client = SearchIndexClient(
    endpoint=service_endpoint, credential=AzureKeyCredential(key)
)

existing_indexs = index_client.list_index_names()

if not index_name in existing_indexs:
    print(f"Index '{index_name}' does not exists. Can't delete non-existing index.")
else:
    print(f"Index '{index_name}' already exists. Deleting index.")
    index_client.delete_index(index_name)
    print(f"Index '{index_name}' deleted successfully.")