CREATE TABLE [dbo].[chat_history_with_context]
(
	[id] [int] IDENTITY(1,1) PRIMARY KEY NOT NULL,
	[session_id] [nvarchar](100) NULL,
	[thread_id] [nvarchar](255) NULL,
	[user_id] [nvarchar](255) NOT NULL,
	[context_history] [nvarchar](max) NULL,
	[chat_response_time] [datetime] NOT NULL,
)