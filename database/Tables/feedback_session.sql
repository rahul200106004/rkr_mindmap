CREATE TABLE [dbo].[feedback_session]
(
	[session_id] [uniqueidentifier] PRIMARY KEY NOT NULL,
	[user_id] [nvarchar](255) NOT NULL,
	[created_at] [datetime] NOT NULL,
	[status] [nvarchar](20) NULL
)