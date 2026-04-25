from openai import AsyncAzureOpenAI
from configuration import (
    AZURE_OPENAI_KEY,
    AZURE_OPENAI_ENDPOINT,
    AZURE_OPENAI_CHAT_API_VERSION,
    AZURE_OPENAI_CHAT_MODEL,
)
import base64
import logging

SYSTEM_MESSAGE = """
You are a highly precise technical visual interpreter. 
Your task is to analyze any technical image—such as system architecture diagrams, process flows, dashboards, application screenshots, or UI wireframes.
Return a summary of the image in under 200 words.
If the image is not clear, return a message indicating that the image could not be processed.
 - If the image is a standalone logo just return name of the logo no need to describe.
 - Try to return a concise summary of the image, focusing on key elements and their relationships.
"""


class ImageToTextConverter:
    """
    A class to convert HTML content to a markdown format.
    """

    def __init__(self):
        self.azure_open_ai_client = AsyncAzureOpenAI(
            azure_endpoint=AZURE_OPENAI_ENDPOINT,
            api_key=AZURE_OPENAI_KEY,
            api_version=AZURE_OPENAI_CHAT_API_VERSION,
        )

    async def convert(self, file_path_to_convert: str) -> str:
        logging.info(f"converting image file: {file_path_to_convert} to text")
        with open(file_path_to_convert, "rb", encoding="utf-8") as file:
            image_content = file.read()
            base64_image = base64.b64encode(image_content).decode("utf-8")
            image_type = file_path_to_convert.split(".")[-1].lower()
            return await self.convert_base64(base64_image, image_type)

    async def convert_base64(self, base64_data: str, image_type: str) -> str:
        image_description = ""
        logging.info("converting base64 image to text")
        try:
            response = await self.azure_open_ai_client.chat.completions.create(
                model=AZURE_OPENAI_CHAT_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_MESSAGE},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/{image_type};base64,{base64_data}"
                                },
                            }
                        ],
                    },
                ],
            )
            if response:
                image_description = response.choices[0].message.content
                if image_description:
                    logging.info("successfully converted image to text.")
                    image_description = image_description.replace("```", "").strip()
            else:
                logging.warning("No image to text response was received from Open AI.")
                image_description = "Image is provided but could not process the image"
        except Exception as e:
            logging.error(f"Error converting image to text: {e}")
            image_description = "Unexpected error occurred while processing the image."

        return image_description
