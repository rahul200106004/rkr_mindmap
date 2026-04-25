CREATE TABLE [dbo].[chat_history]
(
	[id] [int] IDENTITY(1,1) PRIMARY KEY NOT NULL,
	[session_id] [uniqueidentifier] NOT NULL,
	[user_id] [nvarchar](255) NOT NULL,
	[history] [nvarchar](max) NULL,
	[thread_id] [nvarchar](100) NULL,
	[channel_id] [nvarchar](100) NULL,
	[created_at] [datetime] NULL DEFAULT GETUTCDATE(),
	[updated_at] [datetime] NULL
)