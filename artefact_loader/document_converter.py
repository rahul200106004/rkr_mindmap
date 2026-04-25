import os
import logging
from converters.html_converter import HtmlConverter
from converters.image_to_text_converter import ImageToTextConverter
from converters.video_to_text_converter import VideoToTextConverter
from converters.default_converter import DefaultConverter
from configuration import DEFAULT_FILE_TYPES, IMAGE_FILE_TYPES, VIDEO_FILE_TYPES


class DocumentConverter:
    def __init__(self):
        self.html_converter = HtmlConverter()
        self.image_converter = ImageToTextConverter()
        self.video_converter = VideoToTextConverter()
        self.default_converter = DefaultConverter()
        self.default_file_types = DEFAULT_FILE_TYPES.split(",")
        self.image_file_types = IMAGE_FILE_TYPES.split(",")
        self.video_file_types = VIDEO_FILE_TYPES.split(",")
        self.html_file_types = [".html", ".htm", ".aspx"]

    async def convert_document(self, file_path_to_convert: str) -> str:
        try:
            file_extension = os.path.splitext(file_path_to_convert)[1].lower()            
            if file_extension in self.html_file_types:
                return await self.html_converter.convert(file_path_to_convert)
            elif file_extension in self.video_file_types:
                return await self.video_converter.convert(file_path_to_convert)
            elif file_extension in self.image_file_types:
                return await self.image_converter.convert(file_path_to_convert)
            elif file_extension in self.default_file_types:
                return await self.default_converter.convert(file_path_to_convert)
            else:
                logging.warning(f"Unsupported file type: {file_extension}")
                return ""
        except Exception as e:
            logging.error(f"Error converting document: {e}")
            return ""