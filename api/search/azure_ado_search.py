import requests
import base64
import re
from configuration import ADO_AZURE_TOKEN, ADO_AZURE_ORGS
import logging
from search.schemas import SearchResult, SearchResults

class AzureADOSearch:
    def __init__(self):
        self.azure_ado_token = ADO_AZURE_TOKEN
        self.azure_orgs = ADO_AZURE_ORGS
        self.source = "azure_ado"
        self.repo_url = "https://dev.azure.com/{org}/{project}/_git/{repo}?path={path}"

    def _map_to_ado_response(self, web_url, content):
        return SearchResult(
            source=self.source,
            web_url=web_url,
            content=content,
        )

    def fetch_wiki_file_content(
        self, org=None, file_path=None, project=None, wiki_id=None
    ):

        file_path = re.sub(r"-", "%20", file_path)
        file_path = re.sub(r"%2D", "-", file_path)
        file_path = re.sub(r"\.md$", "", file_path)

        api_url = (
            f"https://dev.azure.com/{org}/{project}/"
            f"_apis/wiki/wikis/{wiki_id}/pages?path={file_path}&includeContent=True&api-version=7.1"
        )

        logging.info(f"API URL: {api_url}")
        result = self.call_api(url=api_url, request_type="get")        
        content = result.json().get("content", "")
        if not content:
            logging.error(f"No content found for {file_path}")
            return None
        # Remove markdown image attachments like ![...](/.attachments/...) from content
        content = re.sub(r"!\[.*?\]\(/\.attachments/.*?\)", "", content)
        # Check if encoding is specified in the response
        encoding = result.json().get("encoding", "")
        web_url = result.json().get("remoteUrl", "")
        if encoding and encoding.lower() == "base64":
            try:
                content_decoded = base64.b64decode(content).decode("utf-8")
            except Exception as e:
                logging.error(f"Failed to decode file content: {e}")
                return None
            return content_decoded, web_url
        else:
            return content, web_url

    def fetch_repo_file_content(
        self, org=None, file_path=None, project=None, repository=None
    ):
        api_url = (
            f"https://dev.azure.com/{org}/{project}/_apis/git/repositories/"
            f"{repository}/items?path={file_path}&includeContent=true&api-version=7.1"
        )
        logging.info(f"API URL: {api_url}")
        result = self.call_api(url=api_url, request_type="get")
        content = result.json().get("content", "")
        if not content:
            logging.error(f"No content found for {file_path}")
            return None
        # Check if encoding is specified in the response
        encoding = result.json().get("encoding", "")
        if encoding and encoding.lower() == "base64":
            try:
                content_decoded = base64.b64decode(content).decode("utf-8")
            except Exception as e:
                logging.error(f"Failed to decode file content: {e}")
                return None
            return content_decoded
        else:
            return content

    def call_api(self, url=None, request_type=None, payload=None):
        token = self.azure_ado_token
        basic_auth = base64.b64encode(f":{token}".encode("utf-8")).decode("utf-8")
        headers = {
            "Authorization": f"Basic {basic_auth}",
            "Accept": "application/json",
            "User-Agent": "Python-Script",
        }
        if request_type == "get":
            response = requests.get(url, headers=headers)
        elif request_type == "post":
            response = requests.post(url, headers=headers, json=payload)
        else:
            logging.error("Inavlid request type. Use get or post")
            raise Exception("Invalid request type")
        if response.status_code == 200:            
            return response
        else:
            logging.error(f"Failed to call api: {response.status_code} {response.text}")
            raise Exception("Failed to call api")

    def search_query(self, query, mode):
        try:
            organizations = self.azure_orgs.split(";")
            payload = {"searchText": query, "$top": 3}
            results = []
            for org in organizations:
                logging.info(f"organization: {org}")
                if mode == "wiki":
                    api_url = f"https://almsearch.dev.azure.com/{org}/_apis/search/wikisearchresults?api-version=7.1"
                elif mode == "repo":
                    api_url = f"https://almsearch.dev.azure.com/{org}/_apis/search/codesearchresults?api-version=7.1"
                else:
                    logging.info("Invalid Mode")
                    raise Exception("Invalid Mode")
                logging.info(api_url)
                response = self.call_api(
                    url=api_url, payload=payload, request_type="post"
                )
                result = response.json()
                result = result.get("results", [])
                result = [
                    data.update({"Organization": f"{org}"}) or data for data in result
                ]
                logging.info(f"Search Results : {result}")
                results.extend(result)
            return results
        except Exception as e:
            logging.info(f"Error Searching {mode} Files: {e}")
            return None

    async def search_ado_wiki(self, query) -> SearchResults:
        final_results = []
        results = self.search_query(query=query, mode="wiki")
        if len(results) > 0:
            for item in results:
                wiki_id = item.get("wiki", {}).get("name")
                file_path = item.get("path")

                content, web_url = self.fetch_wiki_file_content(
                    org=item.get("Organization", {}),
                    project=item.get("project", {}).get("name"),
                    wiki_id=wiki_id,
                    file_path=file_path,
                )
                content = re.sub(r"!\[.*?\]\(/\.attachments/.*?\)", "", content)
                final_results.append(
                    self._map_to_ado_response(web_url=web_url, content=content)
                )
        else:            
            logging.info(f"No results found for {query} in Azure DevOps Repo")
        return SearchResults(results=final_results)

    async def search_ado_repo(self, query) -> SearchResults:
        final_results = []
        results = self.search_query(query=query, mode="repo")
        if len(results) > 0:
            for item in results:
                repo_name = item.get("repository", {}).get("name")
                file_path = item.get("path")
                content = self.fetch_repo_file_content(
                    org=item.get("Organization", {}),
                    project=item.get("project", {}).get("name"),
                    repository=repo_name,
                    file_path=file_path,
                )
                final_results.append(
                    self._map_to_ado_response(
                        web_url=self.repo_url.format(
                            org=item.get("Organization", {}),
                            project=item.get("project", {}).get("name"),
                            repo=repo_name,
                            path=file_path,
                        ),
                        content=content,
                    )
                )

        else:            
            logging.info(f"No results found for {query} in Azure DevOps Repo")
        return SearchResults(results=final_results)


# ado_obj = AzureADOSearch()
# # results = ado_obj.search_ado_wiki("flow of the states of a Feature")
# results = ado_obj.search_ado_repo("MarkItDown")
# print(results)
