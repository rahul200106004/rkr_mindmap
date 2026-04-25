import pyodbc
import struct, json, logging
from azure.identity import DefaultAzureCredential
from contextlib import contextmanager
from configuration import IS_DEVELOPMENT, AZURE_SQL_CONNECTIONSTRING
from metadata.schemas import ArtefactMetadata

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

    def add_metadata(self, metadata: ArtefactMetadata) -> int:
        with self.get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                insert into dbo.metadata (source, [type], artefact_id, artefact_title, web_url, last_modified_date, properties, associated_artefacts) 
                output inserted.id 
                values (?, ?, ?, ?,?, ?, ?, ?)
                """,
                metadata.source,
                metadata.type,
                metadata.artefact_id,
                metadata.artefact_title,
                metadata.web_url,
                metadata.last_modified_date,
                json.dumps(metadata.properties, indent=2),
                json.dumps(metadata.associated_artefacts, indent=2),
            )
            metadata_id = cursor.fetchone()[0]
            cursor.commit()
            return metadata_id

    def get_metadata(self, source: str, artefact_id: str):
        with self.get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT m.[id], m.[source], m.[type], m.[artefact_id], m.[artefact_title], m.[web_url], m.[last_modified_date], m.[properties], m.[associated_artefacts]
                FROM dbo.metadata m 
                WHERE m.[source] = ? and m.[artefact_id] = ?
                ORDER BY m.[last_modified_date] desc
                """,
                source,
                artefact_id,
            )
            metadata_list = [
                self._map_to_artefct_metadata(row) for row in cursor.fetchall()
            ]
            # Ideally there should be only one
            if len(metadata_list) == 0:
                return None
            if len(metadata_list) > 1:
                logging.warning(
                    f"More than one artefact with Id : {artefact_id} for source : {source} selecting first one only"
                )
            return metadata_list[0]

    def update_metadata_modified_date(self, id: int, last_modified_date: str):
        with self.get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE dbo.metadata SET [last_modified_date] = ? WHERE id = ?
                """,
                last_modified_date,
                id,
            )
            cursor.commit()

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
        )
