import logging
from datetime import datetime, timezone
from datetime import datetime
from ai.schemas import (
    ChatRequest,
    ChatResponse,
    PersistedChatMessageContent,
    FeedbackRequest,
    FeedbackResponse,
)
from ai.memory_plugin import MemoryPlugin
from ai.docsavage_memory_plugin import DocSavageMemoryPlugin
from ai.traveldocs_memory_plugin import TravelDocsMemoryPlugin
from ai.code_search_plugin import CodeSearchPlugin
from ai.wiki_search_plugin import WikiSearchPlugin
from ai.chat_history_service import ChatHistoryService
from common.request_context import RequestContext
from common.kernel_utilities import initialize_kernel_and_chatagent
from ai.prompts import SYSTEM_MESSAGE, DOCSAVAGE_SYSTEM_MESSAGE, TRAVELDOCS_SYSTEM_MESSAGE
from ai.enterprise_application_plugin import EAMPlugin

class KnowledgeRetrievalAgent:
    def __init__(self):
        self.chat_history_service = ChatHistoryService()
        self.logger = logging.getLogger("uvicorn")

    async def run(self, request: ChatRequest, context: RequestContext) -> ChatResponse:
        self.logger.info(f"Processing request : {request.session_id}")
        chat_response = ChatResponse(session_id=request.session_id)

        # Construct agent and initialize kernel with plugins. We are doing this for each request to
        # avoid cross thread issues
        current_date_time = datetime.now(timezone.utc)

        if request.topics and "docssavage" in [t.lower() for t in request.topics]:
            docsavage_memory_plugin = DocSavageMemoryPlugin(context)
            ai_agent = initialize_kernel_and_chatagent(
                context,
                [docsavage_memory_plugin],
                "doc-savage-agent",
                DOCSAVAGE_SYSTEM_MESSAGE.format(current_date_time=current_date_time),
            )
        elif request.topics and "traveldocs" in [t.lower() for t in request.topics]:
            traveldocs_memory_plugin = TravelDocsMemoryPlugin(context)
            ai_agent = initialize_kernel_and_chatagent(
                context,
                [traveldocs_memory_plugin],
                "traveldoc-agent",
                TRAVELDOCS_SYSTEM_MESSAGE.format(current_date_time=current_date_time),
            )
        else:
            memory_plugin = MemoryPlugin(context)
            eam_plugin = EAMPlugin(context)
            code_search_plugin = CodeSearchPlugin()
            wiki_search_plugin = WikiSearchPlugin()
            ai_agent = initialize_kernel_and_chatagent(
                context,
                [memory_plugin, eam_plugin, code_search_plugin, wiki_search_plugin],
                "knowledge-retrieval-agent",
                SYSTEM_MESSAGE.format(current_date_time=current_date_time),
            )

        self.logger.info(
            f"Initialized Kernel and Agent for request: {request.session_id}"
        )

        # Load the current chat history from database.
        session_chat_history = self.chat_history_service.get_chat_history(
            request.session_id, context.user_id, request.channel
        )
        self.logger.info(f"Retrieved chat-session for request: {request.session_id}")

        # Create the user message. Do not add to chat history just yet.
        user_message = PersistedChatMessageContent.user_message(request.query)

        # Reconstruct the Chat History from the stored data
        thread = self.chat_history_service.get_sk_chat_history_v2(session_chat_history)
        logging.info(f"Constructred chat thread for request: {request.session_id}")

        # Pass the current question and the Chat history to agent
        response = await ai_agent.get_response(messages=request.query, thread=thread)
        self.logger.info(
            f"Obtained assitant response for request: {request.session_id}"
        )

        # Get the response
        assistant_response = f"{response}"

        # Constrcut a assistant response node
        assistant_response_message = PersistedChatMessageContent.assistant_message(
            assistant_response
        )

        # Add both user question and assistant response to chat history
        session_chat_history.add_message(user_message)
        session_chat_history.add_message(assistant_response_message)

        # Store the latest chat history
        thread = response.thread
        self.chat_history_service.update_latest_chat_history_v1(
            thread.id, session_chat_history
        )
        self.logger.info(
            f"Updated latest chat history for request: {request.session_id}"
        )

        # Set response values and return
        chat_response.response = assistant_response
        chat_response.timestamp = datetime.now()
        chat_response.response_id = assistant_response_message.id
        
        # Insert detailed log of chat history with context. Ideally good to have a config flag to turn this on/off
        self.chat_history_service.insert_chat_history_with_context(
            session_chat_history.session_id,
            thread.id,
            context.user_id,
            thread._chat_history.model_dump_json(),
            chat_response.timestamp,
        )
        await thread.delete()  # Not sure whether we can do this , not doing this keeps a connection open
        self.logger.info(f"Completed processing request: {request.session_id}")
        
        # Return response
        return chat_response

    def store_feedback(
        self, feedback_request: FeedbackRequest, user_id: str
    ) -> FeedbackResponse:
        has_feedback_recorded = self.chat_history_service.store_user_feedback(
            feedback_request, user_id
        )
        return FeedbackResponse(has_feedback_recorded=has_feedback_recorded)
