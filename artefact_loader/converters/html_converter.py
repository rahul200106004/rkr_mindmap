from markitdown import MarkItDown
from bs4 import BeautifulSoup
from converters.image_to_text_converter import ImageToTextConverter
import logging, os, uuid


class HtmlConverter:
    """
    A class to convert HTML content to a markdown format.
    """

    def __init__(self):
        self.image_converter = ImageToTextConverter()
        self.md = MarkItDown()

    async def convert(self, file_path_to_convert: str) -> str:
        logging.info(f"Converting HTML file: {file_path_to_convert} to markdown")

        if not os.path.exists(file_path_to_convert):
            logging.error(f"File {file_path_to_convert} does not exist.")
            return ""

        with open(file_path_to_convert, "r", encoding="utf-8") as file:
            html_content = file.read()

        soup = BeautifulSoup(html_content, "html.parser")

        for img_tag in soup.find_all("img"):
            src = img_tag.get("src", "")
            try:
                if src.startswith("data:image") and "base64," in src:                    
                    base64_data = src.split("base64,")[1]
                    image_type = src.split("base64,")[0].replace("data:image/", "").replace(";", "").strip()
                    image_description = await self.image_converter.convert_base64(
                        base64_data, image_type
                    )
                    img_tag.replace_with(
                        f"<img src='#' alt='{image_description}' />"
                    )
                else:
                    logging.warning(
                        f"Image source {src} is not a base64 encoded image."
                    )
            except Exception as e:
                logging.error(f"Error processing image tag {img_tag}: {e}")

        html_with_image_description = soup.prettify()

        # Write the modified HTML to a new file
        folder_path = os.path.dirname(file_path_to_convert)
        target_file_path = os.path.join(folder_path, f"{uuid.uuid4()}.html")
        with open(target_file_path, "w", encoding="utf-8") as file:
            file.write(html_with_image_description)

        markdown = self.md.convert(target_file_path)
        return markdown.text_content
