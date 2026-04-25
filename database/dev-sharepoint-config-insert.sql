-- Write your own SQL object definition here, and it'll be included in your package.
IF '$(Environment)' = 'dev'
    BEGIN
        -- Declare a table variable to hold the source data
        DECLARE @sharepoint_configs TABLE (
            [site_url] [nvarchar](2000),
            [url_type] [nvarchar](50),
            [exclude_file_exts] [nvarchar](max),
            [exclude_list_types] [nvarchar](max),
            [exclude_drives] [nvarchar](max),
            [exclude_archives] [nvarchar](max),
            [target_index] [nvarchar](100),
            [has_metadata] [char](1),
            [ingest_documents] [char](1),
            [ingest_list] [char](1),
            [ingest_page] [char](1),
            [ingest_users] [char](1),
            [delete_archive] [char](1),
            [max_documents] [INT]
        );
        -- Insert the default configuration values
        INSERT INTO @sharepoint_configs (
            [site_url],
            [url_type],
            [exclude_file_exts],
            [exclude_list_types],
            [exclude_drives],
            [exclude_archives],
            [target_index],
            [has_metadata],
            [ingest_documents],
            [ingest_list],
            [ingest_page],
            [ingest_users],
            [delete_archive],
            [max_documents]
        ) VALUES         
        (
            'https://uniper.sharepoint.com/sites/cpserviceagentstest/',
            'teams',
            '.zip;.msg',
            'Document;Folder;Sharing Links;Preserved Item;Error Page;Enterprise Wiki Page;Image;Page Output Cache;Reusable HTML;Access Requests;Web Template Extensions',
            'test',
            'archive;old',
            'serviceagents-test',
            'N',
            'Y',
            'N',
            'Y',
            'Y',
            'N',
            5
        ), 
        (
            'https://uniper.sharepoint.com/sites/CIO-Unipedia',
            '.aspx',
            '.mp4;.png;.jpg;.jpeg;.csv;.doc;.xls;.ppt;.vsdx;.zip;.msg;.aspx;.loop;.tscproj;.url;.pbix;.7z;.xml;.thmx;.htm;.drawio;.agent;.har;.ppsx;.dotx;.ps1txt;.pfx;.ps1;.gz;.ai;.xmind;.lnk;.xlsb;.mmap;.mpp;.mm;.tsv;.trec;.wdp;.tps;.dat',
            'Document;Folder;Sharing Links;Preserved Item;Error Page;Enterprise Wiki Page;Image;Page Output Cache;Reusable HTML;Access Requests;Web Template Extensions',
            'Archive_one',
            'archive;old',
            'serviceagents-sharepoint',
            'N',
            'N',
            'N',
            'Y',
            'Y',
            'N',
            500
        ), 
        (
            'https://uniper.sharepoint.com/sites/CloudWorksTeam',
            'teams',
            '.mp4;.png;.jpg;.jpeg;.csv;.doc;.xls;.ppt;.vsdx;.zip;.msg;.aspx;.loop;.tscproj;.url;.pbix;.7z;.xml;.thmx;.htm;.drawio;.agent;.har;.ppsx;.dotx;.ps1txt;.pfx;.ps1;.gz;.ai;.xmind;.lnk;.xlsb;.mmap;.mpp;.mm;.tsv;.trec;.wdp;.tps;.dat',
            'Document;Folder;Sharing Links;Preserved Item;Error Page;Enterprise Wiki Page;Image;Page Output Cache;Reusable HTML;Access Requests;Web Template Extensions',
            'Archive;ES Archive;0-HaCT-DRBCM-Archive',
            'archive;old',
            'serviceagents-sharepoint',
            'N',
            'N',
            'N',
            'Y',
            'Y',
            'N',
            500
        ),
        (
            'https://uniper.sharepoint.com/sites/cloudworks',
            'hub',
            '.mp4;.png;.jpg;.jpeg;.csv;.doc;.xls;.ppt;.vsdx;.zip;.msg;.aspx;.loop;.tscproj;.url;.pbix;.7z;.xml;.thmx;.htm;.drawio;.agent;.har;.ppsx;.dotx;.ps1txt;.pfx;.ps1;.gz;.ai;.xmind;.lnk;.xlsb;.mmap;.mpp;.mm;.tsv;.trec;.wdp;.tps;.dat',
            'Document;Folder;Sharing Links;Preserved Item;Error Page;Enterprise Wiki Page;Image;Page Output Cache;Reusable HTML;Access Requests;Web Template Extensions',
            'Archive',
            'archive;old',
            'serviceagents-sharepoint',
            'N',
            'N',
            'N',
            'Y',
            'Y',
            'N',
            500
        ),
        (
            'https://uniper.sharepoint.com/sites/CloudWorksServices',
            'hub',
            '.mp4;.png;.jpg;.jpeg;.csv;.doc;.xls;.ppt;.vsdx;.zip;.msg;.aspx;.loop;.tscproj;.url;.pbix;.7z;.xml;.thmx;.htm;.drawio;.agent;.har;.ppsx;.dotx;.ps1txt;.pfx;.ps1;.gz;.ai;.xmind;.lnk;.xlsb;.mmap;.mpp;.mm;.tsv;.trec;.wdp;.tps;.dat',
            'Document;Folder;Sharing Links;Preserved Item;Error Page;Enterprise Wiki Page;Image;Page Output Cache;Reusable HTML;Access Requests;Web Template Extensions',
            'old',
            'archive;old',
            'serviceagents-sharepoint',
            'N',
            'N',
            'N',
            'Y',
            'Y',
            'N',
            500
        ), 
        (
            'https://uniper.sharepoint.com/sites/AzureDevOps',
            'hub',
            '.mp4;.png;.jpg;.jpeg;.csv;.doc;.xls;.ppt;.vsdx;.zip;.msg;.aspx;.loop;.tscproj;.url;.pbix;.7z;.xml;.thmx;.htm;.drawio;.agent;.har;.ppsx;.dotx;.ps1txt;.pfx;.ps1;.gz;.ai;.xmind;.lnk;.xlsb;.mmap;.mpp;.mm;.tsv;.trec;.wdp;.tps;.dat',
            'Document;Folder;Sharing Links;Preserved Item;Error Page;Enterprise Wiki Page;Image;Page Output Cache;Reusable HTML;Access Requests;Web Template Extensions',
            'Archive',
            'archive;old',
            'serviceagents-sharepoint',
            'N',
            'N',
            'N',
            'Y',
            'Y',
            'N',
            500
        ),
        (
            'https://uniper.sharepoint.com/sites/CloudWorksTecBlog',
            'hub',
            '.mp4;.png;.jpg;.jpeg;.csv;.doc;.xls;.ppt;.vsdx;.zip;.msg;.aspx;.loop;.tscproj;.url;.pbix;.7z;.xml;.thmx;.htm;.drawio;.agent;.har;.ppsx;.dotx;.ps1txt;.pfx;.ps1;.gz;.ai;.xmind;.lnk;.xlsb;.mmap;.mpp;.mm;.tsv;.trec;.wdp;.tps;.dat',
            'Document;Folder;Sharing Links;Preserved Item;Error Page;Enterprise Wiki Page;Image;Page Output Cache;Reusable HTML;Access Requests;Web Template Extensions',
            'Archive',
            'archive;old',
            'serviceagents-sharepoint',
            'N',
            'N',
            'N',
            'Y',
            'Y',
            'N',
            500
        ), 
        (
            'https://uniper.sharepoint.com/sites/DocSavageTravelSecurity',
            'teams',
            '.mp4;.png;.jpg;.jpeg;.csv;.doc;.xls;.ppt;.vsdx;.zip;.msg;.aspx;.loop;.tscproj;.url;.pbix;.7z;.xml;.thmx;.htm;.drawio;.agent;.har;.ppsx;.dotx;.ps1txt;.pfx;.ps1;.gz;.ai;.xmind;.lnk;.xlsb;.mmap;.mpp;.mm;.tsv;.trec;.wdp;.tps;.dat',
            'Document;Folder;Sharing Links;Preserved Item;Error Page;Enterprise Wiki Page;Image;Page Output Cache;Reusable HTML;Access Requests;Web Template Extensions',
            'German Version;Archive',
            'archive;old',
            'serviceagents-travel',
            'N',
            'N',
            'N',
            'N',
            'N',
            'N',
            500
        ),
        (
            'https://uniper.sharepoint.com/sites/doc_savage_team/',
            'teams',
            '.mp4;.png;.jpg;.jpeg;.csv;.doc;.xls;.ppt;.mp4;.md;.vsdx;.zip;.msg;.aspx;.loop;.tscproj;.url;.pbix;.7z;.xml;.thmx;.htm;.drawio;.agent;.har;.ppsx;.dotx;.ps1txt;.pfx;.ps1;.gz;.ai;.xmind;.lnk;.xlsb;.mmap;.mpp;.mm;.tsv;.trec;.wdp;.tps;.dat',
            'Document;Folder;Sharing Links;Preserved Item;Error Page;Enterprise Wiki Page;Image;Page Output Cache;Reusable HTML;Access Requests;Web Template Extensions',
            'doc_savage_other;doc_savage_channel;Archive',
            'archive;old',
            'serviceagents-docsavage',
            'N',
            'N',
            'N',
            'N',
            'N',
            'N',
            500
        );
        

        -- Perform the MERGE operation
        MERGE [dbo].[sharepoint_config] AS [target]
        USING @sharepoint_configs AS [source]
        ON [source].[site_url] = [target].[site_url]

        -- For Inserts
        WHEN NOT MATCHED BY TARGET THEN
            INSERT (
                [site_url],
                [url_type],
                [exclude_file_exts],
                [exclude_list_types],
                [exclude_drives],
                [exclude_archives],
                [target_index],
                [has_metadata],
                [ingest_documents],
                [ingest_list],
                [ingest_page],
                [ingest_users],
                [delete_archive],
                [max_documents]
            )
            VALUES (
                [source].[site_URL],
                [source].[url_type],
                [source].[exclude_file_exts],
                [source].[exclude_list_types],
                [source].[exclude_drives],
                [source].[exclude_archives],
                [source].[target_index],
                [source].[has_metadata],
                [source].[ingest_documents],
                [source].[ingest_list],
                [source].[ingest_page],
                [source].[ingest_users],
                [source].[delete_archive],
                [source].[max_documents]
            )

        -- For Updates
        WHEN MATCHED THEN
            UPDATE SET
                [target].[url_type] = [source].[url_type],
                [target].[exclude_file_exts] = [source].[exclude_file_exts],
                [target].[exclude_list_types] = [source].[exclude_list_types],
                [target].[exclude_drives] = [source].[exclude_drives],
                [target].[exclude_archives] = [source].[exclude_archives],
                [target].[target_index] = [source].[target_index],
                [target].[has_metadata] = [source].[has_metadata],
                [target].[ingest_documents] = [source].[ingest_documents],
                [target].[ingest_list] = [source].[ingest_list],
                [target].[ingest_page] = [source].[ingest_page],
                [target].[ingest_users] = [source].[ingest_users],
                [target].[delete_archive] = [source].[delete_archive],
                [target].[max_documents] = [source].[max_documents];
    END;
