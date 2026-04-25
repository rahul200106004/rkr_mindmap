from msgraph.generated.models.canvas_layout import CanvasLayout
from msgraph.generated.models.text_web_part import TextWebPart
from msgraph.generated.models.standard_web_part import StandardWebPart
from sources.sharepoint.page.schemas import PageExtractionResults
import pathlib


class PageContentExtractor:
    def __init__(self):
        self.video_extensions = [".mp4", ".mov", ".avi", ".wmv", ".webm", ".mkv"]

    def __is_valid_video_extension(self, path):
        extension = pathlib.Path(path).suffix
        if not extension:
            return False
        for val in self.video_extensions:
            if extension.startswith(val):
                return True
        return False

    def extract_contents(self, canvas_layout: CanvasLayout) -> PageExtractionResults:
        results = PageExtractionResults(
            html_contents=[], video_links=[], image_links=[]
        )
        
        if canvas_layout is not None and canvas_layout.horizontal_sections is not None:
            for section in canvas_layout.horizontal_sections:
                if section.columns is not None:
                    for column in section.columns:
                        if column.webparts is not None:
                            for webpart in column.webparts:
                                if isinstance(webpart, TextWebPart):
                                    text_web_part = webpart
                                    if text_web_part.inner_html:
                                        results.html_contents.append(
                                            text_web_part.inner_html
                                        )
                                if isinstance(webpart, StandardWebPart):
                                    standard_web_part = webpart
                                    if (
                                        standard_web_part.data is not None
                                        and standard_web_part.data.server_processed_content
                                        is not None
                                        and standard_web_part.data.server_processed_content.links
                                        is not None
                                    ):
                                        for (
                                            link
                                        ) in (
                                            standard_web_part.data.server_processed_content.links
                                        ):
                                            if (
                                                link.value
                                                and self.__is_valid_video_extension(
                                                    link.value
                                                )
                                            ):
                                                results.video_links.append(link.value)

        return results