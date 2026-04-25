import os
from dotenv import load_dotenv

load_dotenv()


def get_env_variable(var_name: str) -> str:
    try:
        return os.environ[var_name]
    except KeyError:
        error_msg = "Environment variable {} not set".format(var_name)
        raise EnvironmentError(error_msg)


IS_DEVELOPMENT = get_env_variable("IS_DEVELOPMENT")

# Azure SQL
AZURE_SQL_CONNECTIONSTRING = get_env_variable("AZURE_SQL_CONNECTIONSTRING")

# Storage (Blob ad Queue)
AZURE_STORAGE_CONNECTIONSTRING = get_env_variable("AZURE_STORAGE_CONNECTIONSTRING")
AZURE_STORAGE_ACCOUNT_NAME = get_env_variable("AZURE_STORAGE_ACCOUNT_NAME")
AZURE_STORAGE_CONTAINER_NAME = get_env_variable("AZURE_STORAGE_CONTAINER_NAME")
AZURE_STORAGE_ARTEFACT_LOAD_QUEUE_NAME = get_env_variable(
    "AZURE_STORAGE_ARTEFACT_LOAD_QUEUE_NAME"
)

# AI Search
AZURE_AI_SEARCH_NAME = get_env_variable("AZURE_AI_SEARCH_NAME")
AZURE_AI_SEARCH_INDEX = get_env_variable("AZURE_AI_SEARCH_INDEX")
AZURE_AI_SEARCH_KEY = get_env_variable("AZURE_AI_SEARCH_KEY")

# Document Chunk
CHUNK_SIZE = get_env_variable("CHUNK_SIZE")
CHUNK_OVERLAP = get_env_variable("CHUNK_OVERLAP")

# Azure Open AI
AZURE_OPENAI_ENDPOINT = get_env_variable("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_KEY = get_env_variable("AZURE_OPENAI_KEY")
AZURE_OPENAI_EMBEDDING_MODEL = get_env_variable("AZURE_OPENAI_EMBEDDING_MODEL")
AZURE_OPENAI_EMBEDDING_API_VERSION = get_env_variable(
    "AZURE_OPENAI_EMBEDDING_API_VERSION"
)
AZURE_OPENAI_CHAT_MODEL = get_env_variable("AZURE_OPENAI_CHAT_MODEL")
AZURE_OPENAI_CHAT_API_VERSION = get_env_variable(
    "AZURE_OPENAI_CHAT_API_VERSION"
)

API_URL = get_env_variable("API_URL")

AZURE_SPEECH_KEY = get_env_variable("AZURE_SPEECH_KEY")
AZURE_SPEECH_REGION = get_env_variable("AZURE_SPEECH_REGION")

# File Types
DEFAULT_FILE_TYPES = get_env_variable("DEFAULT_FILE_TYPES") 
IMAGE_FILE_TYPES = get_env_variable("IMAGE_FILE_TYPES")
VIDEO_FILE_TYPES = get_env_variable("VIDEO_FILE_TYPES")
