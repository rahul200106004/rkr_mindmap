from configuration import (
    AZURE_OPENAI_CHAT_MODEL,
)
from fastapi import UploadFile
import logging, base64
from utilities.schemas import ImageToTextResponse
from common.kernel_utilities import initialize_chat_client
from common.request_context import RequestContext

SYSTEM_MESSAGE = """
You are a highly precise technical visual interpreter. Your task is to analyze any technical image—such as system architecture diagrams, process flows, dashboards, application screenshots, or UI wireframes—and return a **Markdown-formatted** response that includes:

1. ## Title
   - A concise, descriptive heading summarizing the image's purpose or content.

2. ## Detailed Description
   - Describe **every visible element** in the image with technical accuracy.
   - Include:
     - **UI Components, Cloud Services, Servers, Process Flows, Users**
     - **Text content**, including tooltips, annotations, and embedded notes
     - **System components**, such as databases, APIs, services, queues, or containers
     - **Connections and flows**, including arrows, data paths, and control logic
     - **Color coding**, layout structure, and grouping logic
     - **Status indicators**, metrics, or alerts if present
   - Maintain a **neutral, objective tone**.
   - Do **not** summarize—describe **everything** visible.
   - Use **bold** for key elements and *italics* for inferred or subtle cues.

**Formatting Rules**:
- Use `##` for the title.
- Use bullet points or subheadings to organize the description.
- Always return clean, readable **Markdown**.

Your goal is to ensure that a technically proficient reader can fully understand the image without seeing it.
"""


class ImageToTextConverter:
    def __init__(self, context: RequestContext):
        self.azure_open_ai_client = initialize_chat_client(context)

    async def convert(self, image_file: UploadFile) -> ImageToTextResponse:
        image_response = ImageToTextResponse(image_text="")
        try:
            file_data = await image_file.read()
            content_type = (
                image_file.content_type if image_file.content_type else "image/jpeg"
            )
            base64_image = base64.b64encode(file_data).decode("utf-8")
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
                                    "url": f"data:{content_type};base64,{base64_image}"
                                },
                            }
                        ],
                    },
                ],
            )
            if response:
                image_response.image_text = (
                    response.choices[0].message.content.replace("```", "").strip()
                )
            else:
                image_response.image_text = (
                    "Could not process the image and convert to text"
                )
        except Exception as e:
            logging.error("Error processing images", exc_info=e)
            image_response.image_text = "Error while processing image to text"
        return image_response
