from datetime import datetime
import pyodbc
import struct, logging
from azure.identity import DefaultAzureCredential
from contextlib import contextmanager
from configuration import IS_DEVELOPMENT, AZURE_SQL_CONNECTIONSTRING
from ai.schemas import SessionChatHistory, FeedbackRequest


class ChatHistoryDbContext:
    def __init__(self):
        self.connection_string = AZURE_SQL_CONNECTIONSTRING
        self.is_development = IS_DEVELOPMENT

    @contextmanager
    def get_conn(self):
        if IS_DEVELOPMENT == "Y":
            conn = pyodbc.connect(self.connection_string)
        else:
            credential = DefaultAzureCredential()
            token_bytes = credential.get_token(
                "https://database.windows.net/.default"
            ).token.encode("UTF-16-LE")
            token_struct = struct.pack(
                f"<I{len(token_bytes)}s", len(token_bytes), token_bytes
            )
            SQL_COPT_SS_ACCESS_TOKEN = 1256  # Defined by Microsoft in msodbcsql.h
            conn = pyodbc.connect(
                self.connection_string,
                attrs_before={SQL_COPT_SS_ACCESS_TOKEN: token_struct},
            )
        try:
            yield conn
        finally:
            conn.close()

    def create_chat_session(self, user_id: str, session_id: str, thread_id: str, channel_id: str) -> int:
        with self.get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                insert into dbo.chat_history ([session_id], [user_id], [history], [thread_id], [channel_id], [created_at], [updated_at]) 
                output inserted.id 
                values (?, ?, ?, ?, ?, GETUTCDATE(), GETUTCDATE())
                """,
                session_id,
                user_id,
                "",  # Initialize with empty history
                "",
                channel_id
            )
            chat_session_id = cursor.fetchone()[0]
            cursor.commit()
            return chat_session_id

    def get_chat_session(self, session_id) -> SessionChatHistory:
        with self.get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT ch.[id], ch.[session_id], ch.[user_id], ch.[history]
                FROM dbo.chat_history ch
                WHERE ch.[session_id] = ? 
                """,
                session_id,
            )
            chat_history = [
                self._map_to_session_chat_history(row) for row in cursor.fetchall()
            ]
            # Ideally there should be only one
            if len(chat_history) == 0:
                return None
            if len(chat_history) > 1:
                logging.warning(
                    f"More than one artefact with Session Id : {session_id}"
                )
            return chat_history[0]

    def update_history(self, id: int, history: str, thread_id: str):
        with self.get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE dbo.chat_history SET [history] = ?, [thread_id] = ?, [updated_at] = GETUTCDATE() WHERE id = ?
                """,
                history,
                thread_id,
                id,
            )
            cursor.commit()

    def insert_chat_history_with_context(
        self,
        session_id: str,
        thread_id: str,
        user_id: str,
        context_history: str,
        chat_response_time: datetime,
    ) -> int:
        with self.get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                insert into dbo.chat_history_with_context (session_id, thread_id, user_id, context_history, chat_response_time) 
                output inserted.id 
                values (?, ?, ?, ?, ?)
                """,
                session_id,
                thread_id,
                user_id,
                context_history,
                chat_response_time,
            )
            chat_session_id = cursor.fetchone()[0]
            cursor.commit()
            return chat_session_id

    def store_user_feedback(
        self, feedback_request: FeedbackRequest, user_id: str
    ) -> int:
        with self.get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                insert into dbo.chat_feedback (session_id,[response_id], [user_id], feedback, [reason], [comments], [created_at]) 
                output inserted.id 
                values (?, ?, ?, ?, ?, ?, GETUTCDATE())
                """,
                feedback_request.session_id,
                feedback_request.response_id,
                user_id,
                feedback_request.feedback,
                feedback_request.reason,
                feedback_request.comments,
            )
            chat_feedback_id = cursor.fetchone()[0]
            cursor.commit()
            return chat_feedback_id

    def _map_to_session_chat_history(self, row):
        return SessionChatHistory(
            id=row.id,
            session_id=row.session_id,
            user_id=row.user_id,
            history=row.history,
        )
