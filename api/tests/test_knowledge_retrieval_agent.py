import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from ai.knowledge_retrieval_agent import KnowledgeRetrievalAgent
from ai.schemas import ChatRequest, ChatResponse
from common.request_context import RequestContext

@pytest.mark.asyncio
@patch("ai.knowledge_retrieval_agent.ChatHistoryService")
@patch("ai.knowledge_retrieval_agent.MemoryPlugin")
@patch("ai.knowledge_retrieval_agent.initialize_kernel_and_chatagent")
async def test_run_success(mock_initialize_kernel, mock_memory_plugin, mock_chat_history_service):
    # Setup mocks
    mock_agent = AsyncMock()
    mock_agent.get_response = AsyncMock(return_value=AsyncMock(thread=AsyncMock(id="thread1", delete=AsyncMock())))
    mock_initialize_kernel.return_value = mock_agent

    mock_chat_history = MagicMock()
    mock_chat_history.get_chat_history.return_value = mock_chat_history
    mock_chat_history.get_sk_chat_history_v2.return_value = "thread"
    mock_chat_history.update_latest_chat_history_v1 = MagicMock()

    mock_chat_history_service.return_value = mock_chat_history
    mock_memory_plugin.return_value = MagicMock()

    # Create instance and inputs
    agent = KnowledgeRetrievalAgent()
    request = ChatRequest(session_id="sess1", query="Hello")
    # Provide a mock llm_http_client to RequestContext constructor
    mock_llm_http_client = AsyncMock()
    mock_eam_http_client = AsyncMock()
    context = RequestContext(
        user_id="user1",
        llm_http_client=mock_llm_http_client,
        eam_http_client=mock_eam_http_client,
        user_access_token="fake_token",
    )

    # Run method
    response = await agent.run(request, context)

    # Assertions
    assert isinstance(response, ChatResponse)
    assert response.session_id == "sess1"
    assert response.response is not None
    assert response.timestamp is not None

    # Verify mocks called
    mock_initialize_kernel.assert_called_once()
    mock_chat_history.get_chat_history.assert_called_once_with("sess1", "user1", None)
    mock_chat_history.update_latest_chat_history_v1.assert_called_once()

@pytest.mark.asyncio
@patch("ai.knowledge_retrieval_agent.ChatHistoryService")
@patch("ai.knowledge_retrieval_agent.MemoryPlugin")
@patch("ai.knowledge_retrieval_agent.initialize_kernel_and_chatagent")
async def test_run_empty_query(mock_initialize_kernel, mock_memory_plugin, mock_chat_history_service):
    # Test edge case with empty query string
    mock_agent = AsyncMock()
    mock_agent.get_response = AsyncMock(return_value=AsyncMock(thread=AsyncMock(id="thread1", delete=AsyncMock())))
    mock_initialize_kernel.return_value = mock_agent

    mock_chat_history = MagicMock()
    mock_chat_history.get_chat_history.return_value = mock_chat_history
    mock_chat_history.get_sk_chat_history_v2.return_value = "thread"
    mock_chat_history.update_latest_chat_history_v1 = MagicMock()

    mock_chat_history_service.return_value = mock_chat_history
    mock_memory_plugin.return_value = MagicMock()

    agent = KnowledgeRetrievalAgent()
    request = ChatRequest(session_id="sess1", query="")
    # Provide a mock llm_http_client to RequestContext constructor
    mock_llm_http_client = AsyncMock()
    mock_eam_http_client = AsyncMock()
    context = RequestContext(
        user_id="user1",
        llm_http_client=mock_llm_http_client,
        eam_http_client=mock_eam_http_client,
        user_access_token="fake_token",
    )

    response = await agent.run(request, context)

    assert isinstance(response, ChatResponse)
    assert response.session_id == "sess1"
    assert response.response is not None
