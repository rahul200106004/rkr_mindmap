import pytest
import tempfile
import os
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime

from sources.servicenow.schemas import KBArticleBaseInfo, KBArticleInfo
from common.schemas import ArtefactMetadata, ArtefactIndexRequest
from sources.servicenow.servicenow_artefact_ingestor_v1 import ServiceNowArtefactIngestorV1


@pytest.fixture
def ingestor():
    ingestor = ServiceNowArtefactIngestorV1()
    ingestor.api_client = AsyncMock()
    ingestor.blob_helper = AsyncMock()
    ingestor.message_helper = AsyncMock()
    ingestor.db_context = MagicMock()
    return ingestor


def test_update_metadata_new_record(ingestor):
    kb_info = KBArticleInfo(
        sys_id="abc123",
        number="KB001",
        short_description="Test Article",
        language="en",
        article_id="ART123",
        text="Some content"
    )
    base_info = KBArticleBaseInfo(
        sys_id="abc123",
        sys_updated_on_date=datetime.now()
    )

    ingestor.db_context.add_metadata.return_value = 1
    metadata = None

    updated_metadata = ingestor._ServiceNowArtefactIngestorV1__update_metadata(
        kb_info, metadata, base_info
    )

    assert updated_metadata.id == 1
    assert updated_metadata.artefact_id == "abc123"
    assert updated_metadata.properties["language"] == "en"


def test_update_metadata_existing_record(ingestor):
    kb_info = KBArticleInfo(
        sys_id="abc123",
        number="KB001",
        short_description="Test Article",
        language="en",
        article_id="ART123",
        text="Some content"
    )
    base_info = KBArticleBaseInfo(
        sys_id="abc123",
        sys_updated_on_date=datetime.now()
    )
    metadata = ArtefactMetadata(
        id=1,
        source="servicenow",
        type="html",
        artefact_id="abc123",
        artefact_title="KB001-Test Article",
        web_url="http://example.com",
        last_modified_date=datetime.now(),
        properties={}
    )

    updated_metadata = ingestor._ServiceNowArtefactIngestorV1__update_metadata(
        kb_info, metadata, base_info
    )

    ingestor.db_context.update_metadata_modified_date.assert_called_once_with(
        1, base_info.sys_updated_on_date
    )
    assert updated_metadata.id == 1


@pytest.mark.asyncio
async def test_ingest_artefacts(ingestor):
    kb_base_info = KBArticleBaseInfo(
        sys_id="abc123",
        sys_updated_on_date=datetime.now()
    )
    kb_article_info = KBArticleInfo(
        sys_id="abc123",
        number="KB001",
        short_description="Test Article",
        language="en",
        article_id="ART123",
        text="&amp;lt;p&amp;gt;Sample Content&amp;lt;/p&amp;gt;"
    )

    ingestor.api_client.get_kb_article_base_info.return_value = [kb_base_info]
    ingestor.db_context.should_ingest_artefact.return_value = (True, None)
    ingestor.api_client.get_kb_article_content.return_value = kb_article_info
    ingestor.api_client.enrich_html_with_attachments.return_value = (
        "&amp;lt;p&amp;gt;Enriched Content&amp;lt;/p&amp;gt;", [("video.mp4", b"video content")]
    )
    ingestor.db_context.add_metadata.return_value = 1

    await ingestor.ingest_artefacts()

    assert ingestor.blob_helper.upload_document.called
    assert ingestor.blob_helper.upload_bytes.called
    assert ingestor.message_helper.send_message.called

    args, _ = ingestor.message_helper.send_message.call_args
    artefact_request = args[0]

    # Attribute-based assertions instead of isinstance
    assert hasattr(artefact_request, "source")
    assert artefact_request.source == "servicenow"
    assert hasattr(artefact_request, "multi_file")
    assert artefact_request.multi_file is True
    assert hasattr(artefact_request, "metadata_id")
    assert artefact_request.metadata_id == 1


@pytest.mark.asyncio
async def test_ingest_skips_if_no_content(ingestor):
    kb_base_info = KBArticleBaseInfo(
        sys_id="abc123",
        sys_updated_on_date=datetime.now()
    )

    ingestor.api_client.get_kb_article_base_info.return_value = [kb_base_info]
    ingestor.db_context.should_ingest_artefact.return_value = (True, None)
    ingestor.api_client.get_kb_article_content.return_value = None

    await ingestor.ingest_artefacts()

    assert not ingestor.blob_helper.upload_document.called
    assert not ingestor.message_helper.send_message.called


@pytest.mark.asyncio
async def test_ingest_skips_if_already_ingested(ingestor):
    kb_base_info = KBArticleBaseInfo(
        sys_id="abc123",
        sys_updated_on_date=datetime.now()
    )

    ingestor.api_client.get_kb_article_base_info.return_value = [kb_base_info]
    ingestor.db_context.should_ingest_artefact.return_value = (False, None)

    await ingestor.ingest_artefacts()

    assert not ingestor.api_client.get_kb_article_content.called
    assert not ingestor.blob_helper.upload_document.called
    assert not ingestor.message_helper.send_message.called
