from pydantic import BaseModel, Field
from datetime import datetime
import time
from typing import List, Literal
from uuid import uuid4


class ChatRequest(BaseModel):
    session_id: str | None = Field(default=None, description="The ID of the user")
    query: str = (Field(default=None, description="User query"),)
    topics: List[str] = Field(
        default_factory=list, description="List of topics docsavage,traveldocs,rkr"
    )
    channel: str | None = Field(
        default=None,
        description="The channel from which the request originated, Teams, Copilot etc.",
    )


class ChatResponse(BaseModel):
    response: str = Field(default=None, description="Response from the agent")
    session_id: str = Field(default=None, description="Session ID for the chat")
    timestamp: datetime = Field(default=None, description="Timestamp of the response")
    response_id: str | None = Field(
        default=None, description="Unique ID for the particular response message"
    )


class PersistedChatMessageContent(BaseModel):
    role: str = Field(default=None, description="Role (assistant/ user)")
    text: str = Field(default=None, description="User query / agent response")
    created: float = Field(default=None, description="epoch timestamp")
    id: str | None = Field(default=None, description="Message content Id)")

    @staticmethod
    def user_message(message: str):
        if not message:
            message = " - "
        return PersistedChatMessageContent(
            role="user", text=message, created=time.time()
        )

    @staticmethod
    def assistant_message(message: str):
        if not message:
            message = " - "
        return PersistedChatMessageContent(
            role="assistant", text=message, created=time.time(), id=str(uuid4())
        )


class PersistedChatHistory(BaseModel):
    messages: list[PersistedChatMessageContent] = Field(
        default=None, description="messages"
    )


class SessionChatHistory(BaseModel):
    id: int = Field(default=None, description="Database identifier")
    session_id: str = Field(default=None, description="Session id")
    user_id: str = Field(default=None, description="User id")
    history: str = Field(default=None, description="Chat History")
    thread_id: str = Field(default=None, description="The thread id")
    chat_history: PersistedChatHistory | None = Field(
        default=None, description="Persisted chat history"
    )

    def load_chat_history(self):
        if not self.history:
            self.chat_history = PersistedChatHistory(messages=[])
        else:
            self.chat_history = PersistedChatHistory.model_validate_json(self.history)
            self.chat_history.messages.sort(key=lambda x: x.created)

    def add_message(self, role: str, message: str):
        if self.chat_history:
            message_content = PersistedChatMessageContent(
                role=role, text=message, created=time.time()
            )
            self.chat_history.messages.append(message_content)

    def add_message(self, message_content: PersistedChatMessageContent):
        if self.chat_history:
            self.chat_history.messages.append(message_content)


class FeedbackRequest(BaseModel):
    session_id: str = Field(default=None, description="The session id")
    feedback: Literal["up", "down"]
    reason: str | None = Field(default=None, description="Reason for the feedback")
    comments: str | None = Field(default=None, description="User comments")
    response_id: str | None = Field(
        default=None, description="The response id for which feedback is given"
    )


class FeedbackResponse(BaseModel):
    has_feedback_recorded: bool = Field(
        default=None, description="Has the feedback been recorded"
    )


class ApplicationMinimalMetadata(BaseModel):
    id: str | int = Field(default=None, description="Application ID")
    name: str = Field(default=None, description="Application Name")
    url: str = Field(default=None, description="Application URL")


class ApplicationMetadataList(BaseModel):
    data: list[ApplicationMinimalMetadata] | None = Field(
        default=None, description="List of application metadata"
    )
    totalItems: int = Field(default=0, description="Total number of items")
    currentPage: int = Field(default=0, description="Current page number")
    pageSize: int = Field(default=0, description="Number of items per page")
    totalPages: int = Field(default=0, description="Total number of pages")
    hasNextPage: bool = Field(default=False, description="Is there a next page")
    hasPreviousPage: bool = Field(default=False, description="Is there a previous page")
