import logging, os
from azure.identity.aio import DefaultAzureCredential
from azure.storage.blob.aio import BlobServiceClient 
from common.configuration import (
    AZURE_STORAGE_CONNECTIONSTRING,
    AZURE_STORAGE_CONTAINER_NAME,
    AZURE_STORAGE_ACCOUNT_NAME,
    IS_DEVELOPMENT,
)

class BlobHelper:
    def __init__(self):
        self.blob_service_client = None
        self.credential = None

    async def _initialize_client(self):
        if self.blob_service_client is None:
            if IS_DEVELOPMENT == "Y":
                self.blob_service_client = BlobServiceClient.from_connection_string(
                    AZURE_STORAGE_CONNECTIONSTRING
                )
            else:
                self.credential = DefaultAzureCredential()
                self.blob_service_client = BlobServiceClient(
                    account_url=f"https://{AZURE_STORAGE_ACCOUNT_NAME}.blob.core.windows.net",
                    credential=self.credential,
                )

    async def upload_document(self, blob_path: str, file_path: str) -> str:
        await self._initialize_client()
        logging.info(f"Uploading document to blob: {blob_path}")
        container_client = self.blob_service_client.get_container_client(
            AZURE_STORAGE_CONTAINER_NAME
        )
        blob_client = container_client.get_blob_client(blob_path)
        async with blob_client:
            with open(file=file_path, mode="rb") as data:
                await blob_client.upload_blob(data=data, overwrite=True)
  
    async def upload_bytes(self, blob_path: str, file_bytes: bytes) -> str:
        await self._initialize_client()
        logging.info(f"Uploading in-memory bytes to blob: {blob_path}")
        container_client = self.blob_service_client.get_container_client(
            AZURE_STORAGE_CONTAINER_NAME
        )
        blob_client = container_client.get_blob_client(blob_path)
        async with blob_client:
            await blob_client.upload_blob(data=file_bytes, overwrite=True)
