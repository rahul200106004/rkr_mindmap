import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from ai.ai_search_client import AISearchClient
from ai.artefact_model import ArtefactSearchResult
from common.request_context import RequestContext


@pytest.fixture
def mock_context():
    """Create a mock RequestContext for testing."""
    context = MagicMock(spec=RequestContext)
    context.user_access_token = "test_token"
    return context


@pytest.fixture
def mock_embedding_client():
    """Create a mock embedding client."""
    client = AsyncMock()
    embedding_response = MagicMock()
    embedding_response.data = [MagicMock(embedding=[0.1, 0.2, 0.3])]
    client.embeddings.create = AsyncMock(return_value=embedding_response)
    return client


@pytest.fixture
@patch("ai.ai_search_client.initialize_embedding_client")
@patch("ai.ai_search_client.AI_SOURCES", "sharepoint;wiki")
def ai_search_client(mock_init_embedding, mock_context, mock_embedding_client):
    """Create an AISearchClient instance with mocked dependencies."""
    mock_init_embedding.return_value = mock_embedding_client
    with patch("ai.ai_search_client.SearchClient"):
        client = AISearchClient(mock_context)
    return client


class TestAISearchClient:
    """Test suite for AISearchClient class."""


    # Enrichment Query Tests
    def test_enrich_query_abbreviation(self, ai_search_client):
        """Test __enrich_query replaces abbreviation with canonical form."""
        abbr_dict = {"ESL": "Enterprise Systems Library", "API": "Application Programming Interface"}
        reverse_map = {"enterprise systems library": "ESL", "application programming interface": "API"}
        query = "What is ESL and API"
        result = ai_search_client._AISearchClient__enrich_query(query, abbr_dict, reverse_map)
        # Accept either replacement, since only first match is replaced
        assert result in [
            "What is Enterprise Systems Library (ESL) and API",
            "What is ESL and Application Programming Interface (API)"
        ]

    def test_enrich_query_full_form(self, ai_search_client):
        """Test __enrich_query replaces full form with canonical form."""
        abbr_dict = {"ESL": "Enterprise Systems Library"}
        reverse_map = {"enterprise systems library": "ESL"}
        query = "What is Enterprise Systems Library"
        result = ai_search_client._AISearchClient__enrich_query(query, abbr_dict, reverse_map)
        assert result == "What is Enterprise Systems Library (ESL)"

    def test_enrich_query_canonical_present(self, ai_search_client):
        """Test __enrich_query does not duplicate canonical form."""
        abbr_dict = {"ESL": "Enterprise Systems Library"}
        reverse_map = {"enterprise systems library": "ESL"}
        query = "What is Enterprise Systems Library (ESL)"
        result = ai_search_client._AISearchClient__enrich_query(query, abbr_dict, reverse_map)
        assert result == "What is Enterprise Systems Library (ESL)"

    def test_enrich_query_no_match(self, ai_search_client):
        """Test __enrich_query when no abbreviation or full form matches."""
        abbr_dict = {"ESL": "Enterprise Systems Library"}
        reverse_map = {"enterprise systems library": "ESL"}
        query = "What is the system"
        result = ai_search_client._AISearchClient__enrich_query(query, abbr_dict, reverse_map)
        assert result == "What is the system"


    # Abbreviation Loading Tests
    @pytest.mark.asyncio
    async def test_load_abbreviations_from_sharepoint_index(self, ai_search_client):
        """Test loading abbreviations from sharepoint index."""
        mock_search_results = [
            {"chunk_content": "ESL\tEnterprise Systems Library"},
            {"chunk_content": "API\tApplication Programming Interface"},
        ]
        
        mock_index = AsyncMock()
        mock_index._index_name = "sharepoint"
        mock_index.search = AsyncMock()
        
        async def async_generator():
            for result in mock_search_results:
                yield result
        
        mock_index.search.return_value = async_generator()
        
        ai_search_client._AISearchClient__get_ai_indexes = MagicMock(return_value=[mock_index])
        
        abbr_map = await ai_search_client._AISearchClient__load_abbreviations_from_sharepoint_index()
        
        assert "ESL" in abbr_map
        assert abbr_map["ESL"] == "Enterprise Systems Library"
        assert "API" in abbr_map
        assert abbr_map["API"] == "Application Programming Interface"

    @pytest.mark.asyncio
    async def test_load_abbreviations_caching(self, ai_search_client):
        """Test that abbreviations are cached after first load."""
        ai_search_client.abbreviation_map = {"ESL": "Enterprise Systems Library"}
        
        abbr_map = await ai_search_client._AISearchClient__load_abbreviations_from_sharepoint_index()
        
        assert abbr_map == {"ESL": "Enterprise Systems Library"}

    @pytest.mark.asyncio
    async def test_load_abbreviations_empty_results(self, ai_search_client):
        """Test loading abbreviations when no results found."""
        async def async_generator():
            if False:
                yield
        
        mock_index = AsyncMock()
        mock_index._index_name = "sharepoint"
        mock_index.search = AsyncMock(return_value=async_generator())
        
        ai_search_client._AISearchClient__get_ai_indexes = MagicMock(return_value=[mock_index])
        ai_search_client.abbreviation_map = None
        
        abbr_map = await ai_search_client._AISearchClient__load_abbreviations_from_sharepoint_index()
        
        assert abbr_map == {}

    @pytest.mark.asyncio
    async def test_load_abbreviations_malformed_data(self, ai_search_client):
        """Test loading abbreviations with malformed data."""
        mock_search_results = [
            {"chunk_content": "INVALID_LINE_NO_SEPARATOR"},
            {"chunk_content": "ESL\tEnterprise Systems Library"},
        ]
        
        async def async_generator():
            for result in mock_search_results:
                yield result
        
        mock_index = AsyncMock()
        mock_index._index_name = "sharepoint"
        mock_index.search = AsyncMock(return_value=async_generator())
        
        ai_search_client._AISearchClient__get_ai_indexes = MagicMock(return_value=[mock_index])
        ai_search_client.abbreviation_map = None
        
        abbr_map = await ai_search_client._AISearchClient__load_abbreviations_from_sharepoint_index()
        
        assert "ESL" in abbr_map
        assert len(abbr_map) == 1


    # Search Tests

    @pytest.mark.asyncio
    async def test_search_enriches_query(self, ai_search_client, mock_embedding_client):
        """Test that search uses only the enriched query."""
        async def async_generator():
            if False:
                yield

        mock_index = AsyncMock()
        mock_index._index_name = "sharepoint"
        mock_index.search = AsyncMock(return_value=async_generator())

        ai_search_client._AISearchClient__get_ai_indexes = MagicMock(return_value=[mock_index])
        ai_search_client.abbreviation_map = {"ESL": "Enterprise Systems Library"}
        ai_search_client.embedding_client = mock_embedding_client

        with patch.object(ai_search_client, '_AISearchClient__generate_question_embedding', new_callable=AsyncMock) as mock_embed:
            mock_embed.return_value = [0.1, 0.2, 0.3]
            await ai_search_client.search("What is ESL", "test")
            mock_embed.assert_called_once()
            called_query = mock_embed.call_args[0][0]
            assert called_query == "What is Enterprise Systems Library (ESL)"


    @pytest.mark.asyncio
    async def test_search_returns_formatted_results(self, ai_search_client, mock_embedding_client):
        """Test that search returns properly formatted results."""
        mock_search_results = [
            {
                "weburl": "http://test.com",
                "tags": ["__artefact_title:Test Document"],
                "chunk_content": "This is test content",
                "source": "wiki",
                "artefact_id": "123",
                "@search.score": 0.95
            }
        ]
        
        async def async_generator():
            for result in mock_search_results:
                yield result
        
        mock_index = AsyncMock()
        mock_index._index_name = "sharepoint"
        mock_index.search = AsyncMock(return_value=async_generator())
        
        ai_search_client._AISearchClient__get_ai_indexes = MagicMock(return_value=[mock_index])
        ai_search_client.abbreviation_map = {}
        ai_search_client.embedding_client = mock_embedding_client
        
        with patch.object(ai_search_client, '_AISearchClient__generate_question_embedding', new_callable=AsyncMock) as mock_embed:
            mock_embed.return_value = [0.1, 0.2, 0.3]
            
            results = await ai_search_client.search("test query", "test")
            
            assert len(results) > 0
            assert any("This is test content" in result for result in results)

    # Helper Method Tests
    def test_get_artefact_title(self, ai_search_client):
        """Test extracting artefact title from tags."""
        tags = ["tag1", "__artefact_title:Test Document", "tag2"]
        
        result = ai_search_client._AISearchClient__get_artefact_title(tags)
        
        assert result == "Test Document"

    def test_get_artefact_title_no_title(self, ai_search_client):
        """Test when no title tag is present."""
        tags = ["tag1", "tag2"]
        
        result = ai_search_client._AISearchClient__get_artefact_title(tags)
        
        assert result == ""

    def test_get_ai_indexes_single_source(self, ai_search_client):
        """Test __get_ai_indexes with single source."""
        ai_search_client.search_clients = {
            "test": MagicMock(),
            "wiki": MagicMock()
        }
        
        result = ai_search_client._AISearchClient__get_ai_indexes("test")
        
        assert len(result) == 1

    def test_get_ai_indexes_no_source(self, ai_search_client):
        """Test __get_ai_indexes with no source specified."""
        ai_search_client.search_clients = {
            "test": MagicMock(),
            "wiki": MagicMock()
        }
        
        result = ai_search_client._AISearchClient__get_ai_indexes(None)
        
        assert len(result) == 2

    def test_format_results(self, ai_search_client):
        """Test __format_results method."""
        search_results = [
            ArtefactSearchResult(
                weburl="http://test.com",
                tags=["__artefact_title:Test Doc"],
                chunk_content="Test content",
                source="wiki",
                artefact_id="123",
                score=0.95
            )
        ]
        
        result = ai_search_client._AISearchClient__format_results(search_results)
        
        assert len(result) == 1
        assert "Test content" in result[0]
        assert "wiki" in result[0]
        assert "123" in result[0]
        assert "http://test.com" in result[0]

    def test_format_results_empty_list(self, ai_search_client):
        """Test __format_results with empty results list."""
        result = ai_search_client._AISearchClient__format_results([])
        assert result == []

    def test_build_reverse_abbreviation_map(self, ai_search_client):
        """Test __build_reverse_abbreviation_map resolves duplicates and prefers shorter abbreviations."""
        abbr_dict = {
            "ESL": "Enterprise Systems Library",
            "ES": "Enterprise Systems Library",
            "API": "Application Programming Interface",
            "AP": "Application Programming Interface",
            "LONGAPI": "Application Programming Interface"
        }
        reverse_map = ai_search_client._AISearchClient__build_reverse_abbreviation_map(abbr_dict)
        # Should prefer ES over ESL for 'Enterprise Systems Library'
        assert reverse_map["enterprise systems library"] == "ES"
        # Should prefer AP over API and LONGAPI for 'Application Programming Interface'
        assert reverse_map["application programming interface"] == "AP"

