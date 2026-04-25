from os import stat
import pyodbc
import struct, json, logging
from azure.identity import DefaultAzureCredential
from contextlib import contextmanager
from common.configuration import IS_DEVELOPMENT, AZURE_SQL_CONNECTIONSTRING
from common.schemas import ArtefactMetadata
from datetime import datetime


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
            
    @staticmethod
    def _yn(val: str) -> bool:
            return str(val or "").strip().upper() == "Y"

    def add_metadata(self, metadata: ArtefactMetadata) -> int:
        with self.get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                insert into dbo.metadata (source, [type], artefact_id, artefact_title, web_url, last_modified_date, properties, associated_artefacts,target_index) 
                output inserted.id 
                values (?, ?, ?, ?,?, ?, ?, ?,?)
                """,
                metadata.source,
                metadata.type,
                metadata.artefact_id,
                metadata.artefact_title,
                metadata.web_url,
                metadata.last_modified_date,
                json.dumps(metadata.properties, indent=2),
                json.dumps(metadata.associated_artefacts, indent=2),
                metadata.target_index,
            )
            metadata_id = cursor.fetchone()[0]
            cursor.commit()
            return metadata_id

    def get_metadata(self, source: str, artefact_id: str):
        with self.get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT m.[id], m.[source], m.[type], m.[artefact_id], m.[artefact_title], m.[web_url], m.[last_modified_date], m.[properties], m.[associated_artefacts],m.[target_index]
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
                id
            ) 
            
            cursor.commit()

    def should_ingest_artefact(
        self, source: str, artefact_id: str, last_modified_date: datetime
    ) -> tuple[bool, ArtefactMetadata | None]:
        # First check if artefact exists. If not then Return True as we need to ingest
        # If it exists, then check if the provided time-stamp is same as what is in the DB, if not then return True
        # Else False
        metadata = self.get_metadata(source, artefact_id)
        if not metadata:
            return (True, None)
        if last_modified_date > metadata.last_modified_date:
            return (True, metadata)
        logging.info(f"Artefact {artefact_id} for source {source} already exists and is up-to-date, skipping ingestion.")
        return (False, metadata)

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
            target_index=row.target_index,
        )

    def mark_artefacts_as_deleted(self, source_url: str, artefact_ids_in_source: list[str]):
        """
        Marks artefacts in the DB that are not in the provided list as deleted.
        This identifies artefacts removed from the source.
        """

        """Todo: As of now meta data wont include the source url. That's the reason, [source_url + '%'] is used
           to find the source url. Once the metadata is having source url, this logic needs to be revised.
        """
        count = 0
        if not artefact_ids_in_source:
            return count
        try:
            placeholders = ','.join('?' for _ in artefact_ids_in_source)
            with self.get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    f"""
                    UPDATE dbo.metadata 
                    SET IsDeleted = 1 
                    WHERE web_url LIKE ? AND artefact_id NOT IN ({placeholders})
                    """,
                    tuple([source_url + '%'] + artefact_ids_in_source)
                )
                cursor.commit()
                count = cursor.rowcount
                logging.info(f"Marked {count} artefacts as deleted for source {source_url}")
        except Exception as e:
            logging.error(f"Error: {e} during sharepoint-metadata table update for source:{source_url}")

        return count