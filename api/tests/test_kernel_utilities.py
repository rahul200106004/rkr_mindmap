import pytest
from unittest.mock import patch, MagicMock
from common.kernel_utilities import (
    initialize_embedding_client,
    initialize_chat_client,
    initialize_kernel_and_chatagent,
)
from common.request_context import RequestContext

@patch("common.kernel_utilities.AsyncAzureOpenAI")
def test_initialize_embedding_client(mock_async_azure_openai):
    context = MagicMock(spec=RequestContext)
    # Add llm_http_client attribute to mock context to avoid AttributeError
    context.llm_http_client = MagicMock()
    client = initialize_embedding_client(context)
    mock_async_azure_openai.assert_called_once_with(
        azure_deployment=mock_async_azure_openai.call_args[1]['azure_deployment'],
        azure_endpoint=mock_async_azure_openai.call_args[1]['azure_endpoint'],
        api_version=mock_async_azure_openai.call_args[1]['api_version'],
        api_key=mock_async_azure_openai.call_args[1]['api_key'],
        http_client=context.llm_http_client,
    )
    assert client == mock_async_azure_openai.return_value

@patch("common.kernel_utilities.AsyncAzureOpenAI")
def test_initialize_chat_client(mock_async_azure_openai):
    context = MagicMock(spec=RequestContext)
    # Add llm_http_client attribute to mock context to avoid AttributeError
    context.llm_http_client = MagicMock()
    client = initialize_chat_client(context)
    mock_async_azure_openai.assert_called_once_with(
        azure_deployment=mock_async_azure_openai.call_args[1]['azure_deployment'],
        azure_endpoint=mock_async_azure_openai.call_args[1]['azure_endpoint'],
        api_version=mock_async_azure_openai.call_args[1]['api_version'],
        api_key=mock_async_azure_openai.call_args[1]['api_key'],
        http_client=context.llm_http_client,
    )
    assert client == mock_async_azure_openai.return_value

@patch("common.kernel_utilities.Kernel")
@patch("common.kernel_utilities.initialize_chat_client")
@patch("common.kernel_utilities.AzureChatCompletion")
@patch("common.kernel_utilities.ChatCompletionAgent")
def test_initialize_kernel_and_chatagent(mock_agent, mock_azure_chat, mock_initialize_chat_client, mock_kernel):
    context = MagicMock(spec=RequestContext)
    plugins = []
    agent_name = "agent"
    system_prompt = "prompt"

    mock_kernel_instance = mock_kernel.return_value
    mock_initialize_chat_client.return_value = MagicMock()

    agent = initialize_kernel_and_chatagent(context, plugins, agent_name, system_prompt)

    mock_kernel.assert_called_once()
    mock_initialize_chat_client.assert_called_once_with(context)
    mock_azure_chat.assert_called_once()
    mock_agent.assert_called_once()
    assert agent == mock_agent.return_value
