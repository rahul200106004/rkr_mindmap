from fastapi import Request
from fastapi_azure_auth import SingleTenantAzureAuthorizationCodeBearer
from configuration import ( 
    AZURE_AD_CLIENT_ID,
    AZURE_AD_TENANT_ID,
    AZURE_USER_ID_CLAIM,
    AZURE_AD_CLIENT_SECRET
)
import logging
from azure.identity import OnBehalfOfCredential


OID_CLAIM = "oid"
AI_SEARCH_SCOPE = "https://search.azure.com/.default"

logger = logging.getLogger("uvicorn")

azure_auth_scheme = SingleTenantAzureAuthorizationCodeBearer(
    app_client_id=AZURE_AD_CLIENT_ID,
    tenant_id=AZURE_AD_TENANT_ID,
)

def get_user(request: Request) -> str:    
    if not request.state.user:
        raise Exception("Unable to find user information. Ensure you are authentated")
    user = request.state.user.dict()

    if AZURE_USER_ID_CLAIM in user:
        return user[AZURE_USER_ID_CLAIM]
    else:
        logger.warning(
            f"Unable to find claim {AZURE_USER_ID_CLAIM} in user claims. Using oid instead. Full user claims: {user}"
        )
        return user[OID_CLAIM]
    

def get_user_access_token(request: Request) -> str:
    if not request.state.user:
        raise Exception("Unable to find user information. Ensure you are authentated")
    auth_header = request.headers.get("Authorization")
    if auth_header:
        return auth_header.replace("Bearer ", "").strip()
    else:
        logging.warning(f"Unable to find claim {OID_CLAIM} in user claims.")
        return ""
    
def get_token_on_behalf_of_user(request: Request, scope: str = AI_SEARCH_SCOPE) -> str:
    # First get the current access token from the request
    user_access_token = get_user_access_token(request)

    # Create an on-behalf of credentials
    credential = OnBehalfOfCredential(
        client_id=AZURE_AD_CLIENT_ID,
        client_secret=AZURE_AD_CLIENT_SECRET,
        tenant_id=AZURE_AD_TENANT_ID,
        user_assertion=user_access_token,
    )

    token = credential.get_token(scope)
    return token.token