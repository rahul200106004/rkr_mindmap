import os
from dotenv import load_dotenv

load_dotenv()


def get_env_variable(var_name: str) -> str:
    try:
        return os.environ[var_name]
    except KeyError:
        error_msg = "Environment variable {} not set".format(var_name)
        raise EnvironmentError(error_msg)


# Azure Open AI
AZURE_OPENAI_ENDPOINT = get_env_variable("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_KEY = get_env_variable("AZURE_OPENAI_KEY")
AZURE_OPENAI_CHAT_MODEL = get_env_variable("AZURE_OPENAI_CHAT_MODEL")
AZURE_OPENAI_CHAT_MODEL_API_VERSION = get_env_variable(
    "AZURE_OPENAI_CHAT_MODEL_API_VERSION"
)
AZURE_OPENAI_EMBEDDING_MODEL = get_env_variable("AZURE_OPENAI_EMBEDDING_MODEL")
AZURE_OPENAI_EMBEDDING_API_VERSION = get_env_variable("AZURE_OPENAI_EMBEDDING_API_VERSION")

# Database
AZURE_SQL_CONNECTIONSTRING = get_env_variable("AZURE_SQL_CONNECTIONSTRING")
IS_DEVELOPMENT = get_env_variable("IS_DEVELOPMENT")

# Github & ADO 
GITHUB_TOKEN = get_env_variable("GIT_TOKEN")
GITHUB_ORGS = get_env_variable("GIT_ORGS")

ADO_AZURE_TOKEN = get_env_variable("ADO_AZURE_TOKEN")
ADO_AZURE_ORGS = get_env_variable("ADO_AZURE_ORGS")

# Authentication
ALLOWED_ORIGINS = get_env_variable("ALLOWED_ORIGINS")
AZURE_AD_SPA_CLIENT_ID = get_env_variable("AZURE_AD_SPA_CLIENT_ID")
AZURE_AD_CLIENT_ID = get_env_variable("AZURE_AD_CLIENT_ID")
AZURE_AD_CLIENT_SECRET = get_env_variable("AZURE_AD_CLIENT_SECRET")
AZURE_AD_TENANT_ID = get_env_variable("AZURE_AD_TENANT_ID")
AZURE_AD_SCOPE = get_env_variable("AZURE_AD_SCOPE")
AZURE_AD_SCOPE_DESCRIPTION = get_env_variable("AZURE_AD_SCOPE_DESCRIPTION")
AZURE_USER_ID_CLAIM = get_env_variable("AZURE_USER_ID_CLAIM")

# AI Search
AZURE_AI_SEARCH_NAME = get_env_variable("AZURE_AI_SEARCH_NAME")
AZURE_AI_SEARCH_KEY = get_env_variable("AZURE_AI_SEARCH_KEY")
AZURE_AI_SEARCH_INDEX = get_env_variable("AZURE_AI_SEARCH_INDEX")
AI_SOURCES = get_env_variable("AI_SOURCES")
DEFAULT_AI_SOURCES = get_env_variable("DEFAULT_AI_SOURCES")
# Logging
APPLICATIONINSIGHTS_CONNECTION_STRING = get_env_variable("APPLICATIONINSIGHTS_CONNECTION_STRING")

# EAM API
EAM_API_URL = get_env_variable("EAM_API_URL")
EAM_API_KEY = get_env_variable("EAM_API_KEY")