from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from metadata.schemas import (
    ArtefactMetadata,
    ArtefactMetadataResponse,
    ArtefactMetadataUpdateRequest,
    ErrorResponse,
)
from metadata.metadata_db_context import MetadataDbContext
from life_span import lifespan
from dependencies import azure_auth_scheme

router = APIRouter(lifespan=lifespan)

db_context = MetadataDbContext()


# Artefact Metadata
@router.post(
    "/artefacts/metadata",
    tags=["Creates a new artefact metadata"],
    response_model=ArtefactMetadataResponse,
    dependencies=[Depends(azure_auth_scheme)],
)
def create_artefact_metadata(request: ArtefactMetadata):
    metadata_id = db_context.add_metadata(request)
    return ArtefactMetadataResponse(metadata_id=metadata_id)


@router.get(
    "/artefacts/metadata",
    tags=["Gets the metadata from database"],
    response_model=ArtefactMetadata,
    dependencies=[Depends(azure_auth_scheme)],
)
def get_artefact_metadata(source: str = None, artefact_id: str = None):
    if source is None or artefact_id is None:
        return JSONResponse(
            status_code=400,
            content=ErrorResponse(
                message="Invalid request. Request must source and artefact_id parameters"
            ).model_dump_json(),
        )

    metadata = db_context.get_metadata(source, artefact_id)
    return metadata


@router.post(
    "/artefacts/metadata/{id}",
    tags=["Updates artefact metadata"],
    response_model=ArtefactMetadataResponse,
    dependencies=[Depends(azure_auth_scheme)],
)
def update_artefact_metadata(id: int, request: ArtefactMetadataUpdateRequest):
    if id <= 0 or request is None or request.last_modified_date is None:
        return JSONResponse(
            status_code=400,
            content=ErrorResponse(
                message="Invalid request. Request must contain valid artefact metadata id in the route, and last modified date in body"
            ).model_dump_json(),
        )
    db_context.update_metadata_modified_date(id, request.last_modified_date)
    return ArtefactMetadataResponse(metadata_id=id)
