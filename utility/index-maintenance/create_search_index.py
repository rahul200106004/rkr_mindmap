from azure.search.documents.indexes._generated.models import (
    SearchField,
    SearchIndex,
    PermissionFilter,
    SearchIndexPermissionFilterOption,
    VectorSearch,
    VectorSearchProfile,
    HnswAlgorithmConfiguration,
    HnswParameters,
    VectorSearchAlgorithmMetric,
    SemanticSearch,
    SemanticPrioritizedFields,
    SemanticField,
    SemanticConfiguration,
)
import types, os
from azure.search.documents.indexes import SearchIndexClient
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv

load_dotenv()

service_endpoint = f"https://{os.environ["AZURE_SEARCH_NAME"]}.search.windows.net"
index_name = os.environ["AZURE_SEARCH_INDEX_NAME"]
key = os.environ["AZURE_SEARCH_API_KEY"]

index_client = SearchIndexClient(
    endpoint=service_endpoint, credential=AzureKeyCredential(key)
)

existing_indexs = index_client.list_index_names()

if not index_name in existing_indexs:
    semantic_field = SemanticField(field_name="chunk_content")

    semantic_config = SemanticConfiguration(
        name="svcagent-sevicenow-idx-semantic-config",
        prioritized_fields=SemanticPrioritizedFields(content_fields=[semantic_field]),
    )
    semantic_search = SemanticSearch(configurations=[semantic_config])

    vector_search = VectorSearch(
        profiles=[
            VectorSearchProfile(
                name="VectorDefaultProfile",
                algorithm_configuration_name="hsnw-vector-config",
            )
        ],
        algorithms=[
            HnswAlgorithmConfiguration(
                name="hsnw-vector-config",
                parameters=HnswParameters(
                    m=4,
                    ef_construction=400,
                    ef_search=500,
                    metric=VectorSearchAlgorithmMetric.Cosine,
                ),
            )
        ],
    )

    index = SearchIndex(
        name=index_name,
        vector_search=vector_search,
        semantic_search=semantic_search,
        fields=[
            SearchField(
                name="id",
                type="Edm.String",
                key=True,
                searchable=True,
                filterable=True,
                retrievable=True,
                sortable=False,
                facetable=False,
            ),
            SearchField(
                name="source",
                type="Edm.String",
                key=False,
                searchable=True,
                filterable=True,
                retrievable=True,
                sortable=False,
                facetable=False,
            ),
            SearchField(
                name="artefact_id",
                type="Edm.String",
                key=False,
                searchable=True,
                filterable=True,
                retrievable=True,
                sortable=False,
                facetable=False,
            ),
            SearchField(
                name="tags",
                type="Collection(Edm.String)",
                key=False,
                searchable=True,
                filterable=True,
                retrievable=True,
                sortable=False,
                facetable=False,
            ),
            SearchField(
                name="chunk_content",
                type="Edm.String",
                key=False,
                searchable=True,
                filterable=True,
                retrievable=True,
                sortable=False,
                facetable=False,
            ),
            SearchField(
                name="weburl",
                type="Edm.String",
                key=False,
                searchable=True,
                filterable=True,
                retrievable=True,
                sortable=False,
                facetable=False,
            ),
            SearchField(
                name="related_artefacts",
                type="Collection(Edm.String)",
                key=False,
                searchable=True,
                filterable=True,
                retrievable=True,
                sortable=False,
                facetable=False,
            ),
            SearchField(
                name="embedding",
                type="Collection(Edm.Single)",
                searchable=True,
                filterable=False,
                retrievable=True,
                sortable=False,
                facetable=False,
                key=False,
                vector_search_dimensions=3072,
                vector_search_profile_name="VectorDefaultProfile",
            ),
            SearchField(
                name="users",
                type="Collection(Edm.String)",
                key=False,
                searchable=True,
                filterable=True,
                retrievable=True,
                sortable=False,
                facetable=True,
                permission_filter=PermissionFilter.USER_IDS,
            ),
            SearchField(
                name="groups",
                type="Collection(Edm.String)",
                key=False,
                searchable=True,
                filterable=True,
                retrievable=True,
                sortable=False,
                facetable=True,
                permission_filter=PermissionFilter.GROUP_IDS,
            ),
            SearchField(
                name="roles",
                type="Edm.String",
                key=False,
                searchable=True,
                filterable=True,
                retrievable=True,
                sortable=False,
                facetable=True,
                permission_filter=PermissionFilter.RBAC_SCOPE,
            ),
            SearchField(
                name="last_modified_date",
                type="Edm.DateTimeOffset",
                key=False,
                searchable=False,
                filterable=True,
                retrievable=True,
                sortable=True,
                facetable=False,
            ),
        ],
        permission_filter_option=SearchIndexPermissionFilterOption.ENABLED,
    )

    def _to_generated(self, *args, **kwargs):
        return self

    index._to_generated = types.MethodType(_to_generated, index)

    print("Creating or updating index:", index_name)
    index_client.create_or_update_index(index)
    print("Index created or updated successfully.")

else:
    print(f"Index '{index_name}' already exists. No changes made.")
