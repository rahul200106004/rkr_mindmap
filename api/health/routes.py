from fastapi import APIRouter
from health.schemas import HealthCheckResponse
import logging
from datetime import datetime
from life_span import lifespan

logger = logging.getLogger("uvicorn")
router = APIRouter(lifespan=lifespan)


@router.get(
    "/health",
    tags=["Ensures API is up and running"],
    response_model=HealthCheckResponse,
)
async def healthcheck():
    # Ensures the API is up and running
    logger.info("Healthcheck")
    heathCheckResponse = HealthCheckResponse()
    heathCheckResponse.status = "ok"
    heathCheckResponse.at = datetime.now().isoformat()
    return heathCheckResponse
