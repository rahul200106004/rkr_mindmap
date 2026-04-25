CREATE TABLE [dbo].[feedback_session_files]
(
	[id] [int] IDENTITY(1,1) PRIMARY KEY NOT NULL,
	[session_id] [uniqueidentifier] NOT NULL,
	[file_name] [nvarchar](100) NOT NULL,
)