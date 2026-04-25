from pydantic import BaseModel, Field

class ImageToTextResponse(BaseModel):
    image_text: str = Field(default=None, description="Converted text from image")