CREATE TABLE [dbo].[sharepoint_config]
(
    [id] INT IDENTITY(1,1) PRIMARY KEY,
    [site_url] [nvarchar](2000) NULL,
    [url_type] [nvarchar](50) NULL,
    [exclude_file_exts] [nvarchar](max) NULL,
    [exclude_list_types] [nvarchar](max) NULL,
    [exclude_drives] [nvarchar](max) NULL,
    [exclude_archives] [nvarchar](max) NULL,
    [target_index] [nvarchar](100) NULL,
    [has_metadata] [char](1) NOT NULL CHECK ([has_metadata] IN ('Y','N')),
    [ingest_documents] [char](1) NOT NULL CHECK ([ingest_documents] IN ('Y','N')),
    [ingest_list] [char](1) NOT NULL CHECK ([ingest_list] IN ('Y','N')),
    [ingest_page] [char](1) NOT NULL CHECK ([ingest_page] IN ('Y','N')),
    [ingest_users] [char](1) NOT NULL CHECK ([ingest_users] IN ('Y','N')) DEFAULT 'N',
    [delete_archive] [char](1) NOT NULL CHECK ([delete_archive] IN ('Y','N')) DEFAULT 'Y',
    [max_documents] INT NOT NULL DEFAULT 500   
)
