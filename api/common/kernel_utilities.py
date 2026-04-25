from datetime import datetime
from typing import Any
from semantic_kernel import Kernel
from semantic_kernel.agents import ChatCompletionAgent
from semantic_kernel.connectors.ai import FunctionChoiceBehavior
from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion
from semantic_kernel.functions import KernelArguments
from datetime import datetime, timezone
from configuration import (
    AZURE_OPENAI_CHAT_MODEL,
    AZURE_OPENAI_CHAT_MODEL_API_VERSION,
    AZURE_OPENAI_ENDPOINT,
    AZURE_OPENAI_KEY,
    AZURE_OPENAI_EMBEDDING_API_VERSION,
    AZURE_OPENAI_EMBEDDING_MODEL,
)
from openai import AsyncAzureOpenAI
from common.request_context import RequestContext


def initialize_embedding_client(context: RequestContext):
    return AsyncAzureOpenAI(
        azure_deployment=AZURE_OPENAI_EMBEDDING_MODEL,
        azure_endpoint=AZURE_OPENAI_ENDPOINT,
        api_version=AZURE_OPENAI_EMBEDDING_API_VERSION,
        api_key=AZURE_OPENAI_KEY,
        http_client=context.llm_http_client,
    )


def initialize_chat_client(context: RequestContext):
    return AsyncAzureOpenAI(
        azure_deployment=AZURE_OPENAI_CHAT_MODEL,
        azure_endpoint=AZURE_OPENAI_ENDPOINT,
        api_version=AZURE_OPENAI_CHAT_MODEL_API_VERSION,
        api_key=AZURE_OPENAI_KEY,
        http_client=context.llm_http_client,
    )


def initialize_kernel_and_chatagent(
    context: RequestContext, plugins: list[Any], agent_name: str, system_prompt: str
):
    service_id = "chat_completion"

    # Create a SK Kernel instance
    kernel = Kernel()

    # Resuing the httpx asyncclient to prevent request exhaustion errors on app service.
    # This should just use the default httpx pool to reuse the connections.
    async_client = initialize_chat_client(context)

    # Add the Chat completion service to it
    kernel.add_service(
        AzureChatCompletion(
            service_id=service_id,
            endpoint=AZURE_OPENAI_ENDPOINT,
            api_key=AZURE_OPENAI_KEY,
            deployment_name=AZURE_OPENAI_CHAT_MODEL,
            api_version=AZURE_OPENAI_CHAT_MODEL_API_VERSION,
            async_client=async_client,
        )
    )

    # Set the Function calling to auto, so that agent can invoke the plugins
    settings = kernel.get_prompt_execution_settings_from_service_id(
        service_id=service_id
    )
    settings.function_choice_behavior = FunctionChoiceBehavior.Auto()

    agent = ChatCompletionAgent(
        kernel=kernel,
        name=agent_name,
        instructions=system_prompt,
        arguments=KernelArguments(settings=settings),
        plugins=plugins,
    )

    return agent
