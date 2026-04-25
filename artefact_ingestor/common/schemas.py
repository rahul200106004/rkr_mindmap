from pydantic import BaseModel, Field
from typing import List, Dict, Any
from datetime import datetime


class ArtefactIndexRequest(BaseModel):
    source: str = Field(default="", description="Source")
    metadata_id: str | int = Field(default="", description="Metadata identifier")
    blob_path: str = Field(default="", description="Location in blob store")
    multi_file: bool = Field(
        default=None, description="Indicates if there are more files"
    )
    source_url: str = Field(default="", description="Source url get it from config file")
    # Change: Added action to support special requests such as deletion handling
    # This keeps the ingestor and loader message contract consistent.
    action: str = Field(default="update_artefact", description="Action to perform, e.g., update_artefact or delete_artefact")


class ArtefactMetadata(BaseModel):
    id: int | None = Field(
        default=None,
        description="Unique id for the artefact metadata. Please note this is not the unique id in the source system",
    )
    source: str = Field(
        default=None, description="Artefact source (sharepoint, confluence, servicenow)"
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
    properties: Dict[str, Any] | None = Field(
        default=None, description="Additional source specific properties"
    )
    associated_artefacts: List[str] | None = Field(
        default=None, description="Associated artefacts"
    )
    target_index: str = Field(
        default=None, description="Target index (sharepoint, confluence, servicenow)"
    )