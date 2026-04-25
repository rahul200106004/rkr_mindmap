CREATE TABLE [dbo].[metadata]
(
	[id] INT IDENTITY(1,1) PRIMARY KEY,
	[source] [nvarchar](255) NOT NULL,
	[type] [nvarchar](255) NOT NULL,
	[artefact_id] [nvarchar](1000) NOT NULL,
	[artefact_title] [nvarchar](1000) NOT NULL,
	[web_url] [nvarchar](2000) NOT NULL,
	[last_modified_date] DATETIME NULL,
	[properties] [nvarchar](max) NULL,
	[associated_artefacts] [nvarchar](2000) NULL,
	[target_index] [nvarchar](100) NULL,
	[IsDeleted] BIT NOT NULL DEFAULT 0,
	[IsPurged] BIT NOT NULL DEFAULT 0,
	[PurgedDate] DATETIME NULL
)
