from datetime import datetime
from ai.chat_db_context import ChatHistoryDbContext
from semantic_kernel.contents import ChatHistory
from ai.schemas import SessionChatHistory, FeedbackRequest, FeedbackResponse
from semantic_kernel.agents import ChatHistoryAgentThread
import logging


class ChatHistoryService:
    def __init__(self):
        self.db_context = ChatHistoryDbContext()

    def get_chat_history(self, session_id: str, user_id: str, channel_id: str) -> SessionChatHistory:
        session_chat_history = self.db_context.get_chat_session(session_id=session_id)
        if session_chat_history is None:
            id = self.db_context.create_chat_session(user_id, session_id, "", channel_id)
            session_chat_history = SessionChatHistory(
                id=id, session_id=session_id, user_id=user_id, history="", thread_id=""
            )
        session_chat_history.load_chat_history()
        return session_chat_history

    def insert_chat_history_with_context(
        self,
        session_id: str,
        thread_id: str,
        user_id: str,
        context_history: str,
        timestamp: datetime,
    ):
        self.db_context.insert_chat_history_with_context(
            session_id, thread_id, user_id, context_history, timestamp
        )

    def update_latest_chat_history_v1(
        self,
        thread_id: str,
        session_chat_history: SessionChatHistory,
    ):
        self.db_context.update_history(
            session_chat_history.id,
            session_chat_history.chat_history.model_dump_json(),
            thread_id,
        )

    def get_sk_chat_history_v1(
        self,
        session_chat_history: SessionChatHistory,
    ) -> ChatHistoryAgentThread:
        if not session_chat_history.history:
            return ChatHistoryAgentThread()
        chat_history = ChatHistory.restore_chat_history(session_chat_history.history)
        for message in chat_history.messages:
            logging.info(message)
        return ChatHistoryAgentThread(chat_history, session_chat_history.thread_id)

    def get_sk_chat_history_v2(
        self,
        session_chat_history: SessionChatHistory,
    ) -> ChatHistoryAgentThread:
        if not session_chat_history.chat_history:
            return ChatHistoryAgentThread()

        chat_history = ChatHistory()
        for message in session_chat_history.chat_history.messages:
            if message.role == "user":
                chat_history.add_user_message(message.text)
            elif message.role == "assistant":
                chat_history.add_assistant_message(message.text)

        return ChatHistoryAgentThread(chat_history, None)

    def store_user_feedback(
        self,
        feedback_request: FeedbackRequest,
        user_id: str,
    ) -> bool:
        if not feedback_request.session_id or not feedback_request.feedback:
            return False
        id = self.db_context.store_user_feedback(feedback_request, user_id)
        return id > 0
