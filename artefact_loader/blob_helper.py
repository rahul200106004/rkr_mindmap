import os
import logging
from azure.identity.aio import DefaultAzureCredential
from azure.storage.blob.aio import BlobServiceClient
from configuration import (
    AZURE_STORAGE_CONNECTIONSTRING,
    AZURE_STORAGE_ACCOUNT_NAME,
    IS_DEVELOPMENT,
    AZURE_STORAGE_CONTAINER_NAME,
)
from schemas import ArtefactIndexRequest


class BlobHelper:
    def __init__(self):
        self.blob_service_client = None
        self.credential = None

    async def close(self):
        """Close all open connections and clean up resources."""
        if self.blob_service_client is not None:
            await self.blob_service_client.close()
        if self.credential is not None:
            await self.credential.close()
            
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

    async def download_files(
        self,
        index_request: ArtefactIndexRequest,
        temp_folder: str,
    ) -> list[str]:
        logging.info(
            f"Downloading files from blob path: {index_request.blob_path} to temp folder: {temp_folder}"
        )
        await self._initialize_client()
        downloaded_files = []
        # Get the container client
        container_client = self.blob_service_client.get_container_client(
            AZURE_STORAGE_CONTAINER_NAME
        )
        folder_path = os.path.dirname(index_request.blob_path)
        blob_properties = container_client.list_blobs(name_starts_with=folder_path)
        blobs_in_folder = []
        async for blob in blob_properties:
            blobs_in_folder.append(blob.name)

        for blob_name in blobs_in_folder:
            local_file_path = await self.__download_single_file(
                container_client, blob_name, temp_folder
            )
            downloaded_files.append(local_file_path)
        logging.info(f"Completed downloading files: {downloaded_files}")
        return downloaded_files

    async def __download_single_file(
        self, container_client, blob_path: str, temp_folder: str
    ) -> str:
        blob_client = container_client.get_blob_client(blob_path)
        file_name = os.path.basename(blob_path)
        local_file_path = os.path.join(temp_folder, file_name)
        logging.info(f"Writing to {local_file_path}")

        with open(local_file_path, "wb") as download_file:
            stream = await blob_client.download_blob()
            data = await stream.readall()
            download_file.write(data)

        return local_file_path

    async def delete_files(self, index_request: ArtefactIndexRequest):
        logging.info(f"Deleting files from blob path: {index_request.blob_path}")
        await self._initialize_client()
        # Get the container client
        container_client = self.blob_service_client.get_container_client(
            AZURE_STORAGE_CONTAINER_NAME
        )
        folder_path = os.path.dirname(index_request.blob_path)
        blob_properties = container_client.list_blobs(name_starts_with=folder_path)
        blobs_in_folder = []
        async for blob in blob_properties:
            blobs_in_folder.append(blob.name)

        for blob_name in blobs_in_folder:
            await container_client.delete_blob(blob_name, delete_snapshots="include")
            logging.info(f"Deleted blob: {blob_name}")

        logging.info(
            f"Completed deleting files from blob path: {index_request.blob_path}"
        )
