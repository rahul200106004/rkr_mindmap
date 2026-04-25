import pytest
from unittest.mock import MagicMock, patch
from common.message_helper import MessageHelper
from common.schemas import ArtefactIndexRequest


class TestMessageHelper:

    @patch("common.message_helper.QueueClient")
    @patch("common.message_helper.IS_DEVELOPMENT", "Y")
    def test_initialize_client_dev(self, mock_queue_client):
        helper = MessageHelper()
        helper._initialize_client()
        mock_queue_client.from_connection_string.assert_called_once()

    @patch("common.message_helper.QueueClient")
    @patch("common.message_helper.DefaultAzureCredential")
    @patch("common.message_helper.IS_DEVELOPMENT", "N")
    def test_initialize_client_prod(self, mock_credential, mock_queue_client):
        helper = MessageHelper()
        helper._initialize_client()
        mock_credential.assert_called_once()
        mock_queue_client.assert_called_once()

    @patch("common.message_helper.QueueClient")
    @patch("common.message_helper.IS_DEVELOPMENT", "Y")
    def test_initialize_client_reuse(self, mock_queue_client):
        helper = MessageHelper()
        helper.queue_client = MagicMock()
        helper._initialize_client()
        mock_queue_client.from_connection_string.assert_not_called()


@pytest.mark.asyncio
class TestMessageHelperAsync:

    @patch("common.message_helper.MessageHelper._initialize_client")
    async def test_send_message(self, mock_init_client):
        helper = MessageHelper()
        helper.queue_client = MagicMock()
        index_request = ArtefactIndexRequest(artefact_id="123", artefact_type="pdf", source="test")

        await helper.send_message(index_request)
        helper.queue_client.send_message.assert_called_once()

    @patch("common.message_helper.MessageHelper._initialize_client")
    async def test_send_message_with_visibility_timeout(self, mock_init_client):
        helper = MessageHelper()
        helper.queue_client = MagicMock()
        index_request = ArtefactIndexRequest(artefact_id="123", artefact_type="pdf", source="test")

        await helper.send_message(index_request, visibility_timeout=30)
        helper.queue_client.send_message.assert_called_once_with(
            str.encode(index_request.model_dump_json(), "utf-8"),
            visibility_timeout=30,
        )

    @patch("common.message_helper.MessageHelper._initialize_client")
    async def test_send_message_invalid_request(self, mock_init_client):
        helper = MessageHelper()
        helper.queue_client = MagicMock()
        invalid_request = "not a valid ArtefactIndexRequest"

        with pytest.raises(AttributeError):
            await helper.send_message(invalid_request)

    @patch("common.message_helper.MessageHelper._initialize_client")
    async def test_send_message_queue_failure(self, mock_init_client):
        helper = MessageHelper()
        helper.queue_client = MagicMock()
        helper.queue_client.send_message.side_effect = Exception("Queue error")
        index_request = ArtefactIndexRequest(artefact_id="123", artefact_type="pdf", source="test")

        with pytest.raises(Exception, match="Queue error"):
            await helper.send_message(index_request)

    @patch("common.message_helper.MessageHelper._initialize_client")
    async def test_send_message_empty_request(self, mock_init_client):
        helper = MessageHelper()
        helper.queue_client = MagicMock()
        empty_request = ArtefactIndexRequest(artefact_id="", artefact_type="", source="")

        await helper.send_message(empty_request)
        helper.queue_client.send_message.assert_called_once()
