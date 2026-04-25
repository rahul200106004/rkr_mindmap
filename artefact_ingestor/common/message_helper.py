from azure.identity import DefaultAzureCredential
from azure.storage.queue import QueueClient, BinaryBase64EncodePolicy
from common.schemas import ArtefactIndexRequest
from common.configuration import (
    AZURE_STORAGE_CONNECTIONSTRING,
    AZURE_STORAGE_ACCOUNT_NAME,
    AZURE_STORAGE_ARTEFACT_LOAD_QUEUE_NAME,
    IS_DEVELOPMENT,
)


class MessageHelper:
    def __init__(self):
        self.queue_client = None
        self.credential = None

    def _initialize_client(self):
        if self.queue_client is None:
            if IS_DEVELOPMENT == "Y":
                self.queue_client = QueueClient.from_connection_string(
                    conn_str=AZURE_STORAGE_CONNECTIONSTRING,
                    queue_name=AZURE_STORAGE_ARTEFACT_LOAD_QUEUE_NAME,
                    message_encode_policy=BinaryBase64EncodePolicy(),
                )
            else:
                self.credential = DefaultAzureCredential()
                self.queue_client = QueueClient(
                    account_url=f"https://{AZURE_STORAGE_ACCOUNT_NAME}.queue.core.windows.net",
                    queue_name=AZURE_STORAGE_ARTEFACT_LOAD_QUEUE_NAME,
                    credential=self.credential,
                    message_encode_policy=BinaryBase64EncodePolicy(),
                )

    async def send_message(
        self, index_request: ArtefactIndexRequest, visibility_timeout: int = 0
    ):
        self._initialize_client()
        self.queue_client.send_message(
            str.encode(index_request.model_dump_json(), "utf-8"),
            visibility_timeout=visibility_timeout,
        )
