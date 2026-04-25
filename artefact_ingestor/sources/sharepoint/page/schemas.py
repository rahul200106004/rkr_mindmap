from pydantic import BaseModel, Field

class PageExtractionResults(BaseModel):
    html_contents: list[str] = Field(None)
    video_links: list[str] = Field(None)
    image_links: list[str] = Field(None)