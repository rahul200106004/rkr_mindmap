import fitz
import base64
from converters.image_to_text_converter import ImageToTextConverter
import logging


class PdfConverter:

    def __init__(self):
        self.image_converter = ImageToTextConverter()

    async def __get_images_with_bbox(self, page):
        """Returns list of (xref, bbox) for all images on the page"""
        images_info = []
        for img in page.get_images(full=True):
            xref = img[0]
            # get the rectangle of the image
            bbox = page.get_image_rects(xref)[0]  # returns list of rects
            images_info.append((xref, bbox))
        return images_info

    
    async def __estimate_fit(self, text, rect, fontname="helv", fontsize=12):
        """
        Estimate how many characters/words can fit in the given rectangle.
        """
        font = fitz.Font(fontname)
        rect_width = rect.width
        rect_height = rect.height

        # Average character width (depends on font + fontsize)
        avg_char_width = font.text_length("ABCDEFGHIJKLMNOPQRSTUVWXYZ", fontsize) / 26

        # Max chars per line
        chars_per_line = int(rect_width // avg_char_width)

        # Line height (roughly 1.2 * fontsize)
        line_height = fontsize * 1.2
        max_lines = int(rect_height // line_height)

        # Max chars total
        max_chars = chars_per_line * max_lines
        return max_chars

    async def __replace_text_at_bbox(self, page, bbox, summary_text, fontsize=8):
        """ Private method to replace the image with the text.
            Args:            
                page (obj) : Pdf page.
                bbox (obj): Box dimesnion where image  is placed.
                summary_text(str): Text which needs to be placed
                fontsize(int): Font size
            Returns:
                float: Return 0 if successfull other wise negative value.
        """
        page.add_redact_annot(bbox, fill=(1, 1, 1))  # white fill
        page.apply_redactions()
        # insert summary text inside the bbox
        return page.insert_textbox(bbox, summary_text, fontsize=fontsize, fontname="helv", align=0)
    

    async def __replace_image_with_summary_and_get_text(self, file_path_to_convert: str) -> str:
        """ Private method to process the .pdf file and replace image with the image summary.
            Args:            
                file_path_to_convert (str) : Image path.
            Returns:
                Document: Processed object.
        """
        full_text = ""
        doc = fitz.open(file_path_to_convert)        
        for page in doc:
            try:
                images = await self.__get_images_with_bbox(page)
                for xref, bbox in images:
                    try:
                        base_image = page.parent.extract_image(xref)
                        img_bytes = base_image["image"]
                        img_ext = base_image["ext"] 
                        img_base64 = base64.b64encode(img_bytes).decode("utf-8")
                        
                        # call OpenAI for summary
                        summary = "Image Summary:" + await self.__summarize_image(img_base64, img_ext) 

                        max_chars = await self.__estimate_fit(summary, bbox, fontname="helv", fontsize=8)
                        summary = summary[:max_chars]
                        # replace text at the same location
                        if await self.__replace_text_at_bbox(page, bbox, summary) < 0 :
                            #Still word count is on the higher side and can not be accomodated in the box.
                            #Give one more try with lesser words.
                            summary = summary[:(len(summary)-20)]
                            await self.__replace_text_at_bbox(page, bbox, summary)
                    except Exception as ex:
                        #Continue with next Image
                        logging.error("Pdf Ingestion Failed, continue with next image", exc_info=ex)   
                page_text = page.get_text("text")  # includes tables as raw text
                full_text += page_text
        
            except Exception as ex:
                #Continue with next page
                logging.error("Pdf Ingestion Failed, continue with next page", exc_info=ex)
        
        return full_text
    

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

    async def convert(self, file_path_to_convert: str) -> str:
        """ Public method to process the .pdf file and replace image with the image summary.
            Args:            
                file_path_to_convert (str) : Image path.
            Returns:
                PDFDocument: Processed object.
        """
        pdf_text = await self.__replace_image_with_summary_and_get_text(file_path_to_convert)
        
        return pdf_text
            

        
        