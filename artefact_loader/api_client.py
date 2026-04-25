import httpx
import logging
from configuration import API_URL

class ImageToTextApi:
    def __init__(self):
        self.image_to_text_api = httpx.AsyncClient(timeout=60.0)

    async def convert_image_to_text(self, file_bytes: bytes, file_name: str):
        headers = {}
        files = {'file': (file_name, file_bytes)}
        api_url = API_URL.rstrip("/") + "/utilities/image-to-text/"
        logging.info(f"Request URL: {api_url}")

        try:
            image_to_text_response = await self.image_to_text_api.post(
                url=api_url,
                headers=headers,
                files=files,
            )
            logging.info(f"Response content: {image_to_text_response.text}")

            response = image_to_text_response.json()
            return response
        except Exception as e:
            logging.error(f"Error during image to text conversion: {e}")
            return {"error": str(e)}

class VideoToTextApi:
    def __init__(self):
        self.video_to_text_api = httpx.AsyncClient(timeout=60.0)

    async def convert_video_to_text(self, file_bytes: bytes, file_name: str, content_type: str):
        headers = {}
        files = {"file": (file_name, file_bytes, content_type)}
        api_url = API_URL.rstrip("/") + "/utilities/video-to-text/"
        logging.info(f"Request URL: {api_url}")

        try:
            video_to_text_response = await self.video_to_text_api.post(
                url=api_url,
                headers=headers,
                files=files,
            )
            logging.info(f"Response content: {video_to_text_response.text}")

            response = video_to_text_response.json()
            return response
        except Exception as e:
            logging.error(f"Error during video to text conversion: {e}")
            return {"error": str(e)}
