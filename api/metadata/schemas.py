from pydantic import BaseModel, Field
from typing import List, Dict
from datetime import datetime

class ArtefactMetadata(BaseModel):
    id: int | None = Field(
        default=None,
        description="Unique id for the artefact metadata. Please note this is not the unique id in the source system",
    )
    source: str = Field(
        default=None, description="Artefact source (sharepoint, servicenow)"
    )
    type: str = Field(default=None, description="Artefact type (document, page)")
    artefact_id: str = Field(
        default=None, description="Unique id for the artefact in source"
    )
    artefact_title: str = Field(
        default=None, description="Name / Title of the artefact"
    )
    web_url: str | None = Field(
        default=None, description="Web URL to the orginal artefact"
    )
    last_modified_date: datetime = Field(
        default=None, description="Last modified datetime"
    )
    properties: Dict[str, str] | None = Field(
        default=None, description="Additional source specific properties"
    )
    associated_artefacts: List[str] | None = Field(
        default=None, description="Associated artefacts"
    )


class ArtefactMetadataResponse(BaseModel):
    metadata_id: int = Field(
        default=None,
        description="Unique id for the artefact metadata. Please note this is not the unique id in the source system",
    )


class ErrorResponse(BaseModel):
    message: str = Field(default=None, description="The error message")


class ArtefactMetadataUpdateRequest(BaseModel):
    last_modified_date: str = Field(
        default=None,
        description="Last modified date",
    )