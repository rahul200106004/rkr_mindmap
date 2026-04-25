from docx import Document
from PIL import Image
import base64
import io
from converters.image_to_text_converter import ImageToTextConverter
import logging

class DocxConverter:

    def __init__(self):
        self.image_converter = ImageToTextConverter()

    async def __summarize_image(self, img_base64, img_ext):
        """ Private method to get the summary of an image.
            Args:            
                img_base64 (str) : Image data in base64 format.
                img_ext (str): Extension of an image.
            Returns:
                str: Image description.
        """
        image_description = await self.image_converter.convert_base64(
                                                        img_base64, img_ext)
        return image_description

    async def __replace_image_with_summary(self, file_path_to_convert: str) -> str:
        """ Private method to process the .docx file and replace image with the image summary.
            Args:            
                file_path_to_convert (str) : Image path.
            Returns:
                Document: Processed object.
        """
        doc = Document(file_path_to_convert)
        for paragraph in doc.paragraphs:
            try:
                for run in paragraph.runs:
                    blip_elements = run.element.xpath('.//a:blip')
                    if not blip_elements:
                        continue

                    rId = blip_elements[0].get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')
                    image_part = doc.part.related_parts[rId]
                    image_data = image_part.blob

                    # Open & encode image
                    try:
                        image = Image.open(io.BytesIO(image_data))
                        img_ext = image.format.lower() if image.format else "png"
                    except Exception:
                        img_ext = "png"

                    img_base64 = base64.b64encode(image_data).decode("utf-8")

                    # Summarize
                    summary = "Image Summary: " + await self.__summarize_image(img_base64, img_ext)

                    run.clear()
                    run.add_text(summary)
            except Exception as ex:
                logging.error("Docx ingestion failed, skipping paragraph", exc_info=ex)
        return doc

    async def __get_text(self, doc):
        """ Private method to read the contents of the file.
            Args:            
                doc (Document) : Document that needs to read. 
            Returns:
                full_text(str): Document text.
        """
        full_text = ""
        # Normal paragraphs
        for para in doc.paragraphs:
            if para.text.strip():
                full_text += para.text + " "
            
        # Tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        full_text += para.text + " "

        return full_text

    async def convert(self, file_path_to_convert: str) -> str:
        doc = await self.__replace_image_with_summary(file_path_to_convert)
        doc_text = await self.__get_text(doc)
        return doc_text