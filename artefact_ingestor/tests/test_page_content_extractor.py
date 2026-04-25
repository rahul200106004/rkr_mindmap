import unittest
from msgraph.generated.models.canvas_layout import CanvasLayout
from msgraph.generated.models.text_web_part import TextWebPart
from msgraph.generated.models.standard_web_part import StandardWebPart
from msgraph.generated.models.server_processed_content import ServerProcessedContent
from msgraph.generated.models.web_part_data import WebPartData
from msgraph.generated.models.horizontal_section import HorizontalSection
from msgraph.generated.models.horizontal_section_column import HorizontalSectionColumn
from msgraph.generated.models.external_link import ExternalLink
from sources.sharepoint.page.page_content_extractor import PageContentExtractor


class TestPageContentExtractor(unittest.TestCase):
    def setUp(self):
        self.extractor = PageContentExtractor()

    # ---------------- is_valid_video_extension ----------------

    def test_is_valid_video_extension_valid(self):
        # Positive test: Valid video extension
        self.assertTrue(self.extractor._PageContentExtractor__is_valid_video_extension("video.mp4"))

    def test_is_valid_video_extension_invalid(self):
        # Negative test: Invalid video extension
        self.assertFalse(self.extractor._PageContentExtractor__is_valid_video_extension("document.txt"))

    # ---------------- extract_contents ----------------

    def test_extract_contents_with_text_web_part(self):
        # Positive test: Extract HTML content from TextWebPart
        text_web_part = TextWebPart(inner_html="&amp;amp;lt;p&amp;amp;gt;Hello World&amp;amp;lt;/p&amp;amp;gt;")
        column = HorizontalSectionColumn(webparts=[text_web_part])
        section = HorizontalSection(columns=[column])
        layout = CanvasLayout(horizontal_sections=[section])

        results = self.extractor.extract_contents(layout)
        self.assertEqual(results.html_contents, ["&amp;amp;lt;p&amp;amp;gt;Hello World&amp;amp;lt;/p&amp;amp;gt;"])
        self.assertEqual(results.video_links, [])
        self.assertEqual(results.image_links, [])

    def test_extract_contents_with_standard_web_part_video_link(self):
        # Positive test: Extract video link from StandardWebPart
        video_link = ExternalLink()
        video_link.value = "https://example.com/video.mp4"
        server_content = ServerProcessedContent(links=[video_link])
        web_part_data = WebPartData(server_processed_content=server_content)
        standard_web_part = StandardWebPart(data=web_part_data)
        column = HorizontalSectionColumn(webparts=[standard_web_part])
        section = HorizontalSection(columns=[column])
        layout = CanvasLayout(horizontal_sections=[section])

        results = self.extractor.extract_contents(layout)
        self.assertEqual(results.video_links, ["https://example.com/video.mp4"])
        self.assertEqual(results.html_contents, [])
        self.assertEqual(results.image_links, [])

    def test_extract_contents_with_standard_web_part_non_video_link(self):
        # Negative test: Non-video link should not be extracted
        non_video_link = ExternalLink()
        non_video_link.value = "https://example.com/file.txt"
        server_content = ServerProcessedContent(links=[non_video_link])
        web_part_data = WebPartData(server_processed_content=server_content)
        standard_web_part = StandardWebPart(data=web_part_data)
        column = HorizontalSectionColumn(webparts=[standard_web_part])
        section = HorizontalSection(columns=[column])
        layout = CanvasLayout(horizontal_sections=[section])

        results = self.extractor.extract_contents(layout)
        self.assertEqual(results.video_links, [])
        self.assertEqual(results.html_contents, [])
        self.assertEqual(results.image_links, [])

    def test_extract_contents_with_none_layout(self):
        # Negative test: Layout is None
        results = self.extractor.extract_contents(None)
        self.assertEqual(results.html_contents, [])
        self.assertEqual(results.video_links, [])
        self.assertEqual(results.image_links, [])


if __name__ == "__main__":
    unittest.main()
