import unittest
from unittest.mock import patch, MagicMock, mock_open, AsyncMock
import importlib
import tempfile
import os
from bs4 import BeautifulSoup

class TestConfluenceArtefactsIngestor(unittest.IsolatedAsyncioTestCase):

    @classmethod
    def setUpClass(cls):
        # Patch the config before importing the module
        cls.config_patch = patch("sources.confluence.confluence_artefact_ingestor.CONFLUENCE_PAGES_TO_INGEST", "123")
        cls.config_patch.start()

        # Dynamically import the module after patching
        global ConfluenceArtefactsIngestor
        module = importlib.import_module("sources.confluence.confluence_artefact_ingestor")
        ConfluenceArtefactsIngestor = module.ConfluenceArtefactsIngestor

    @classmethod
    def tearDownClass(cls):
        cls.config_patch.stop()

    def setUp(self):
        self.ingestor = ConfluenceArtefactsIngestor()

    # --- download_and_encode_image ---

    @patch("sources.confluence.confluence_artefact_ingestor.requests.get")
    def test_download_and_encode_image_success(self, mock_get):
        """Test successful image download and encoding."""
        mock_response = MagicMock(status_code=200, content=b"fake_image_data")
        mock_get.return_value = mock_response
        encoded = self.ingestor.download_and_encode_image("http://example.com/image.png")
        self.assertIsInstance(encoded, str)

    @patch("sources.confluence.confluence_artefact_ingestor.requests.get")
    def test_download_and_encode_image_failure(self, mock_get):
        """Test image download failure with 404 status code."""
        mock_response = MagicMock(status_code=404)
        mock_get.return_value = mock_response
        with self.assertRaises(Exception):
            self.ingestor.download_and_encode_image("http://example.com/image.png")

    @patch("sources.confluence.confluence_artefact_ingestor.requests.get")
    def test_download_and_encode_image_invalid_content(self, mock_get):
        """Test image download with None content."""
        mock_response = MagicMock(status_code=200, content=None)
        mock_get.return_value = mock_response
        with self.assertRaises(Exception):
            self.ingestor.download_and_encode_image("http://example.com/image.png")

    # --- replace_img ---

    def test_replace_img_success(self):
        """Test successful image replacement in HTML."""
        self.ingestor.api_client = MagicMock()
        self.ingestor.api_client.base_url = "http://example.com"
        with patch.object(ConfluenceArtefactsIngestor, "download_and_encode_image", return_value="encoded_image_data"):
            html = '<html><body><img src="/download/attachments/123/image.png"/></body></html>'
            modified_html = self.ingestor.replace_img(html)
            soup = BeautifulSoup(modified_html, "html.parser")
            self.assertIsNotNone(soup.find("img"))

    def test_replace_img_with_download_failure(self):
        """Test image replacement when image download fails."""
        self.ingestor.api_client = MagicMock()
        self.ingestor.api_client.base_url = "http://example.com"
        with patch.object(ConfluenceArtefactsIngestor, "download_and_encode_image", side_effect=Exception("Image error")):
            html = '<html><body><img src="/download/attachments/123/image.png"/></body></html>'
            modified_html = self.ingestor.replace_img(html)
            soup = BeautifulSoup(modified_html, "html.parser")
            self.assertIsNotNone(soup.find("h2"))
            self.assertIn("Image not available", soup.find("h2").text)

    # --- process_page ---

    def test_process_page_success(self):
        """Test successful page processing."""
        self.ingestor.api_client = MagicMock()
        self.ingestor.api_client.fetch_page_content.return_value = "<html><body>Content</body></html>"
        self.ingestor.replace_img = MagicMock(return_value="<html><body>Modified</body></html>")
        result = self.ingestor.process_page("123")
        self.assertEqual(result, "<html><body>Modified</body></html>")

    def test_process_page_with_none_content(self):
        """Test page processing when content is None."""
        self.ingestor.api_client = MagicMock()
        self.ingestor.api_client.fetch_page_content.return_value = None
        with self.assertRaises(Exception):
            self.ingestor.process_page("123")

    # --- __form_html_and_write ---

    @patch("builtins.open", new_callable=mock_open)
    @patch("os.path.join", return_value="/tmp/123.html")
    def test_form_html_and_write_success(self, mock_path_join, mock_file):
        """Test successful HTML file creation."""
        result_path = self.ingestor._ConfluenceArtefactsIngestor__form_html_and_write("123", "Test Page", "<p>Test</p>", "/tmp")
        mock_file().write.assert_called_once()
        self.assertEqual(result_path, "/tmp/123.html")

    @patch("builtins.open", new_callable=mock_open)
    @patch("os.path.join", return_value="/tmp/123.html")
    def test_form_html_and_write_io_error(self, mock_path_join, mock_file):
        """Test HTML file creation failure due to IOError."""
        mock_file.side_effect = IOError("File write error")
        with self.assertRaises(IOError):
            self.ingestor._ConfluenceArtefactsIngestor__form_html_and_write("123", "Test Page", "<p>Test</p>", "/tmp")

    # --- ingest_artefacts ---

    @patch("sources.confluence.confluence_artefact_ingestor.uuid.uuid4", return_value="uuid123")
    async def test_ingest_artefacts_success(self, mock_uuid):
        """Test successful artefact ingestion."""
        with tempfile.TemporaryDirectory() as temp_dir:
            self.ingestor.api_client = MagicMock()
            self.ingestor.api_client.get_all_spaces.return_value = [{"space_name": "Hosting Framework", "space_key": "HF"}]
            self.ingestor.api_client.get_all_pages.return_value = [{
                "id": "123", "title": "Test Page", "lastModified": "2025-07-28 10:00:00", "weburl": "http://example.com/page"
            }]
            self.ingestor.api_client.fetch_page_content.return_value = "<html><body>Content</body></html>"
            self.ingestor.db_context = MagicMock()
            self.ingestor.db_context.get_metadata.return_value = None
            self.ingestor.db_context.add_metadata.return_value = "meta123"
            self.ingestor.blob_helper = AsyncMock()
            self.ingestor.message_helper = AsyncMock()
            self.ingestor.replace_img = MagicMock(return_value="<html><body>Modified</body></html>")
            self.ingestor._ConfluenceArtefactsIngestor__form_html_and_write = MagicMock(return_value=os.path.join(temp_dir, "123.html"))
            await self.ingestor.ingest_artefacts()
            self.ingestor.db_context.add_metadata.assert_called_once()
            self.ingestor.blob_helper.upload_document.assert_awaited_once()
            self.ingestor.message_helper.send_message.assert_awaited_once()

    @patch("sources.confluence.confluence_artefact_ingestor.uuid.uuid4", return_value="uuid123")
    async def test_ingest_artefacts_schema_mismatch(self, mock_uuid):
        """Test artefact ingestion skips spaces with missing keys."""
        self.ingestor.api_client = MagicMock()
        self.ingestor.api_client.get_all_spaces.return_value = [{"space_name": "Hosting Framework"}]  # Missing 'space_key'
        self.ingestor.api_client.get_all_pages = MagicMock()

        await self.ingestor.ingest_artefacts()

        
        self.ingestor.api_client.get_all_pages.assert_not_called()

if __name__ == "__main__":
    unittest.main()
