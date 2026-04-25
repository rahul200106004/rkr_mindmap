import pyodbc
import struct, logging, json
from azure.identity import DefaultAzureCredential
from contextlib import contextmanager
from configuration import IS_DEVELOPMENT, AZURE_SQL_CONNECTIONSTRING
from schemas import ArtefactMetadata


class MetadataDbContext:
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

    def get_metadata(self, metadata_id: str | int) -> ArtefactMetadata:
        with self.get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT m.[id], m.[source], m.[type], m.[artefact_id], m.[artefact_title], m.[web_url], m.[last_modified_date], m.[properties], m.[associated_artefacts],m.[target_index]
                FROM dbo.metadata m 
                WHERE m.[id] = ?
                """,
                metadata_id,
            )
            metadata_list = [
                self._map_to_artefct_metadata(row) for row in cursor.fetchall()
            ]
            # Ideally there should be only one
            if len(metadata_list) == 0:
                logging.warning(f"Unable to find metadata with id : {metadata_id}")
                return None
            return metadata_list[0]

    def _map_to_artefct_metadata(self, row):
        return ArtefactMetadata(
            id=row.id,
            source=row.source,
            type=row.type,
            artefact_id=row.artefact_id,
            artefact_title=row.artefact_title,
            web_url=row.web_url,
            last_modified_date=row.last_modified_date,
            properties=json.loads(row.properties),
            associated_artefacts=json.loads(row.associated_artefacts),
            target_index=row.target_index
        )
    
    def get_deleted_artefacts_not_purged(self):
        """
        Retrieves artefacts that are marked as deleted but not yet purged.
        """
        with self.get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT id, source, artefact_id, target_index
                FROM dbo.metadata 
                WHERE IsDeleted = 1 AND IsPurged = 0
                """
            )
            return cursor.fetchall()
        

    def mark_artefact_as_purged(self, id: int):
        """
        Marks an artefact as purged after deleting from index.
        """
        with self.get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE dbo.metadata 
                SET IsPurged = 1, PurgedDate = GETDATE() 
                WHERE id = ?
                """,
                id
            )
            cursor.commit()


