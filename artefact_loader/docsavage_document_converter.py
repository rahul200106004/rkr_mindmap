import os
import logging
from converters.docx_converter import DocxConverter
from converters.pdf_converter import PdfConverter

class DocSavageDocumentConverter:
    def __init__(self):
        self.docx_converter = DocxConverter()
        self.pdf_converter = PdfConverter()
        
    async def convert_document(self, file_path_to_convert: str) -> str:
        try:
            if file_path_to_convert.lower().endswith(".docx"):
                return await self.docx_converter.convert(file_path_to_convert)
            elif file_path_to_convert.lower().endswith(".pdf"):
                return await self.pdf_converter.convert(file_path_to_convert)
            else:
                logging.warning(f"Unsupported file type: {os.path.splitext(file_path_to_convert)[1].lower() }")
                return ""
        except Exception as e:
            logging.error(f"Error converting document: {e}")
            return ""
