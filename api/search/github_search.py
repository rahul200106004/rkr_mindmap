import requests
import base64
from configuration import GITHUB_TOKEN, GITHUB_ORGS
import logging
from search.schemas import SearchResult, SearchResults


class GithubSearch:
    def __init__(self):
        self.github_token = GITHUB_TOKEN
        self.github_orgs = GITHUB_ORGS
        self.source = "github"

    def _map_to_git_response(self, web_url, content):
        return SearchResult(
            source=self.source,
            web_url=web_url,
            content=content,
        )

    def call_github_api(self, url):
        token = self.github_token
        headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.text-match+json",
            "User-Agent": "Python-Script",
        }
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            return response
        else:
            logging.error(f"Failed to call api: {response.status_code} {response.text}")
            raise Exception("Failed to call api")

    def fetch_file_content(self, file_path=None, repo=None, org=None):
        api_url = f"https://api.github.com/repos/{org}/{repo}/contents/{file_path}"
        result = self.call_github_api(api_url)
        content_encoded = result.json().get("content", "")
        if not content_encoded:
            logging.error(f"No content found for {file_path}")
            return None
        try:
            content_decoded = base64.b64decode(content_encoded).decode("utf-8")
        except Exception as e:
            logging.error(f"Failed to decode file content: {e}")
            return None
        return content_decoded

    def search_query(self, query, mode):
        try:
            orgs = self.github_orgs.split(";")
            results = []
            for org in orgs:
                if mode == "md":
                    api_url = (
                        f"https://api.github.com/search/code"
                        f"?q={query}+in:file+org:{org}+extension:md&per_page=3"
                    )
                    print(f"api_url: {api_url}")
                elif mode == "repo":
                    api_url = (
                        f"https://api.github.com/search/code"
                        f"?q={query}+in:file+org:{org}&per_page=3"
                    )
                    print(f"api_url: {api_url}")
                else:
                    logging.info("Invalid Mode")
                    raise Exception("Invalid Mode")
                logging.info(api_url)
                response = self.call_github_api(api_url)
                result = response.json()
                results.extend(result.get("items", []))
            logging.info(f"Search Results : {results}")
            return results
        except Exception as e:
            print(f"Error Searching {mode} Files: {e}")
            logging.info(f"Error Searching {mode} Files: {e}")
            return None

    async def search_md_files(self, query) -> SearchResults:
        try:
            final_results = []
            query_results = self.search_query(query=query, mode="md")
            if len(query_results) > 0:
                for result in query_results:
                    file_path = result["path"]
                    repo = result["repository"]["name"]
                    org = result["repository"]["owner"]["login"]
                    content = self.fetch_file_content(
                        repo=repo, file_path=file_path, org=org
                    )
                    final_results.append(
                        self._map_to_git_response(
                            web_url=result["html_url"], content=content
                        )
                    )
                    logging.info(f"Fetched Content : \n {content}")
            else:
                logging.info(f"No results found for {query} in GitHub md files")

            return SearchResults(results=final_results)
        except Exception as e:
            logging.info(f"Error Searching MD Files: {e}")
            return None

    async def search_repo(self, query) -> SearchResults:
        try:
            final_results = []
            query_results = self.search_query(query=query, mode="repo")
            if len(query_results) > 0:
                for result in query_results:
                    file_path = result["path"]
                    repo = result["repository"]["name"]
                    org = result["repository"]["owner"]["login"]
                    content = self.fetch_file_content(
                        repo=repo, file_path=file_path, org=org
                    )
                    final_results.append(
                        self._map_to_git_response(
                            web_url=result["html_url"], content=content
                        )
                    )
                    logging.info(f"Fetched Content : \n {content}")
            else:
                logging.info(f"No results found for {query} in GitHub repo")

            return SearchResults(results=final_results)
        except Exception as e:
            logging.info(f"Error Searching Repo: {e}")
            return None
