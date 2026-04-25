from fastapi import APIRouter, UploadFile, File, HTTPException, Request, Depends
from utilities.schemas import ImageToTextResponse
from common.request_context import RequestContext
from utilities.image_to_text_converter import ImageToTextConverter
from life_span import lifespan
from dependencies import azure_auth_scheme

router = APIRouter(lifespan=lifespan)


@router.post(
    "/utilities/image-to-text/",
    tags=["Translate image to text"],
    response_model=ImageToTextResponse,
    dependencies=[Depends(azure_auth_scheme)],
)
async def image_to_text(request: Request, file: UploadFile = File(...)):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are allowed.")
    context = RequestContext(llm_http_client=request.app.llm_http_client, user_id="", user_access_token="")
    image_to_text_converter = ImageToTextConverter(context)
    return await image_to_text_converter.convert(file)
