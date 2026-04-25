from semantic_kernel.data.vector import (
    VectorStoreField,
    FieldTypes,
    vectorstoremodel,
)
from dataclasses import dataclass
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime

@vectorstoremodel
class ArtefactModel(BaseModel):
    id: Annotated[str, VectorStoreField(field_type=FieldTypes.KEY)]
    artefact_id: Annotated[str, VectorStoreField(field_type=FieldTypes.DATA)]
    tags: Annotated[list[str], VectorStoreField(field_type=FieldTypes.DATA)]
    chunk_content: Annotated[str, VectorStoreField(field_type=FieldTypes.DATA)]
    weburl: Annotated[str, VectorStoreField(field_type=FieldTypes.DATA)]
    related_artefacts: Annotated[
        list[str] | None, VectorStoreField(field_type=FieldTypes.DATA)
    ]
    embedding: Annotated[
        list[float] | None,
        VectorStoreField(field_type=FieldTypes.VECTOR, dimensions=3072),
    ]
    score: float | None = Field(default=0.0, description="Search score")
    model_config = ConfigDict(extra="ignore")


@dataclass
class ArtefactSearchResult:
    tags: list[str]
    chunk_content: str
    weburl: str
    source: str
    artefact_id: str
    score: float | None

@dataclass
class ArtefactMinimalMetadata:
    tags: list[str] 
    weburl: str
    source: str 
    last_modified_date: datetime | None