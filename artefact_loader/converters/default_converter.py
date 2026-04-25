from markitdown import MarkItDown
import logging

class DefaultConverter:

    def __init__(self):
        self.md = MarkItDown()

    async def convert(self, file_path_to_convert: str) -> str:
        logging.info(f"Converting file: {file_path_to_convert} to markdown")
        markdown = self.md.convert(file_path_to_convert)
        logging.info(f"Conversion complete for file: {file_path_to_convert}")
        return markdown.text_content
