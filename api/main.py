from fastapi import FastAPI
import logging
from fastapi.middleware.cors import CORSMiddleware
from configuration import (
    ALLOWED_ORIGINS,
    AZURE_AD_SPA_CLIENT_ID,
    AZURE_AD_SCOPE,
    IS_DEVELOPMENT,
    APPLICATIONINSIGHTS_CONNECTION_STRING,
)
from life_span import lifespan
from health.routes import router as health_router
from metadata.routes import router as metadata_router
from utilities.routes import router as utilities_router
from search.routes import router as search_router
from ai.routes import router as ai_router 

logging.basicConfig(level=logging.INFO)

logging.getLogger("azure.core").setLevel(logging.WARNING)
logging.getLogger("azure.identity").setLevel(logging.WARNING)
logging.getLogger("urllib3").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("msal").setLevel(logging.WARNING)
logging.getLogger("fastapi_azure_auth").setLevel(logging.WARNING)

logger = logging.getLogger("uvicorn")

# Enable Open API and Swagger Pages only for Development.
openapi_url = "/openapi.json"
docs_url = "/docs"
redoc_url = "/redoc"

app = FastAPI(
    swagger_ui_oauth2_redirect_url="/oauth2-redirect",
    swagger_ui_init_oauth={
        "usePkceWithAuthorizationCodeGrant": True,
        "clientId": AZURE_AD_SPA_CLIENT_ID,
        "scopes": AZURE_AD_SCOPE,
    },
    lifespan=lifespan,
    openapi_url=openapi_url,
    docs_url=docs_url,
    redoc_url=redoc_url,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS.split(";"),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(health_router)
app.include_router(metadata_router)
app.include_router(utilities_router)
app.include_router(search_router)
app.include_router(ai_router)

