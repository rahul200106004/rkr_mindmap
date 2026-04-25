from dataclasses import dataclass


@dataclass
class AISearchDocument:
    id: str
    source: str
    artefact_id: str
    tags: list[str]
    chunk_content: str
    weburl: str
    related_artefacts: list[str]
    embedding: list[float]
    last_modified_date: str | None
    users: list[str] | None = None
    groups: list[str] | None = None
