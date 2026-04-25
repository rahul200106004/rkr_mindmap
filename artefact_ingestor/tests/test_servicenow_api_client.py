import unittest
from unittest.mock import AsyncMock, MagicMock, patch
import tempfile
import os
from datetime import datetime

from sources.servicenow.schemas import KBArticleBaseInfo, KBArticleInfo
from common.schemas import ArtefactMetadata
from sources.servicenow.servicenow_artefact_ingestor_v1 import ServiceNowArtefactIngestorV1  # Update path if needed

class TestServiceNowArtefactIngestorV1(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.ingestor = ServiceNowArtefactIngestorV1()
        self.ingestor.api_client = AsyncMock()
        self.ingestor.blob_helper = AsyncMock()
        self.ingestor.message_helper = AsyncMock()
        self.ingestor.db_context = MagicMock()

    def test_init(self):
        ingestor = ServiceNowArtefactIngestorV1()
        self.assertEqual(ingestor.source, "servicenow")
        self.assertIsNotNone(ingestor.api_client)
        self.assertIsNotNone(ingestor.blob_helper)
        self.assertIsNotNone(ingestor.message_helper)
        self.assertIsNotNone(ingestor.db_context)

    async def test_ingest_artefacts_skips_already_ingested(self):
        kb_article = KBArticleBaseInfo(sys_id="123", sys_updated_on_date=datetime.now())
        self.ingestor.api_client.get_kb_article_base_info.return_value = [kb_article]
        self.ingestor.db_context.should_ingest_artefact.return_value = (False, None)

        await self.ingestor.ingest_artefacts()
        self.ingestor.api_client.get_kb_article_content.assert_not_called()

    async def test_ingest_artefacts_processes_new_article(self):
        kb_article = KBArticleBaseInfo(sys_id="123", sys_updated_on_date=datetime.now())
        kb_article_info = KBArticleInfo(
            sys_id="123", number="KB001", short_description="Test Article",
            text="&lt;p&gt;Test&lt;/p&gt;", language="en", article_id="A1"
        )
        self.ingestor.api_client.get_kb_article_base_info.return_value = [kb_article]
        self.ingestor.db_context.should_ingest_artefact.return_value = (True, None)
        self.ingestor.api_client.get_kb_article_content.return_value = kb_article_info
        self.ingestor.api_client.enrich_html_with_attachments.return_value = ("&lt;p&gt;Enriched&lt;/p&gt;", [])
        self.ingestor.db_context.add_metadata.return_value = 1

        # Patch the internal method to return a known file path
        with tempfile.NamedTemporaryFile(delete=False, suffix=".html") as temp_file:
            temp_file.write(b"<p>Enriched</p>")
            temp_file_path = temp_file.name

        with patch.object(
            self.ingestor,
            "_ServiceNowArtefactIngestorV1__form_html_and_write",
            return_value=temp_file_path
        ):
            await self.ingestor.ingest_artefacts()

        # Validate blob upload call
        args, kwargs = self.ingestor.blob_helper.upload_document.call_args
        self.assertEqual(args[1], temp_file_path)

        # Validate message sending
        self.ingestor.message_helper.send_message.assert_called()

        # Clean up temp file
        os.remove(temp_file_path)

    async def test_ingest_artefacts_with_no_articles(self):
        self.ingestor.api_client.get_kb_article_base_info.return_value = []
        await self.ingestor.ingest_artefacts()
        self.ingestor.api_client.get_kb_article_content.assert_not_called()
        self.ingestor.blob_helper.upload_document.assert_not_called()
        self.ingestor.message_helper.send_message.assert_not_called()

    async def test_ingest_artefacts_handles_api_error(self):
        kb_article = KBArticleBaseInfo(sys_id="123", sys_updated_on_date=datetime.now())
        self.ingestor.api_client.get_kb_article_base_info.return_value = [kb_article]
        self.ingestor.db_context.should_ingest_artefact.return_value = (True, None)
        self.ingestor.api_client.get_kb_article_content.side_effect = Exception("API failure")

        with self.assertRaises(Exception):
            await self.ingestor.ingest_artefacts()

    def test_form_html_and_write_creates_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = self.ingestor._ServiceNowArtefactIngestorV1__form_html_and_write(
                "&lt;p&gt;Content&lt;/p&gt;", "123", "KB001", "Test Article", temp_dir
            )
            self.assertTrue(os.path.exists(file_path))
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
                self.assertIn("Test Article", content)
                self.assertIn("&lt;p&gt;Content&lt;/p&gt;", content)

    def test_update_metadata_creates_new_metadata(self):
        kb_article_info = KBArticleInfo(
            sys_id="123", number="KB001", short_description="Test Article",
            text="&lt;p&gt;Test&lt;/p&gt;", language="en", article_id="A1"
        )
        base_info = KBArticleBaseInfo(sys_id="123", sys_updated_on_date=datetime.now())
        self.ingestor.db_context.add_metadata.return_value = 1

        metadata = self.ingestor._ServiceNowArtefactIngestorV1__update_metadata(
            kb_article_info, None, base_info
        )
        self.assertEqual(metadata.id, 1)
        self.assertEqual(metadata.artefact_id, "123")
        self.assertEqual(metadata.source, "servicenow")

    def test_update_metadata_updates_existing(self):
        kb_article_info = KBArticleInfo(
            sys_id="123", number="KB001", short_description="Test Article",
            text="&lt;p&gt;Test&lt;/p&gt;", language="en", article_id="A1"
        )
        base_info = KBArticleBaseInfo(sys_id="123", sys_updated_on_date=datetime.now())
        existing_metadata = ArtefactMetadata(id=1, artefact_id="123")

        metadata = self.ingestor._ServiceNowArtefactIngestorV1__update_metadata(
            kb_article_info, existing_metadata, base_info
        )
        self.ingestor.db_context.update_metadata_modified_date.assert_called_with(1, base_info.sys_updated_on_date)
        self.assertEqual(metadata.id, 1)

if __name__ == "__main__":
    unittest.main()
