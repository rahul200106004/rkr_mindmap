CREATE TABLE [dbo].[chat_feedback]
(
  [Id] INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
  [session_id] [uniqueidentifier] NOT NULL,
  [response_id] [nvarchar](255) NULL,
	[user_id] [nvarchar](255) NOT NULL,
  [feedback] [nvarchar](10) NOT NULL,
  [reason] [nvarchar](150) NULL,
  [comments] [nvarchar](1000) NULL,
  [created_at] [datetime] NOT NULL DEFAULT GETUTCDATE()
)
