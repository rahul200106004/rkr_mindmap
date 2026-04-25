import logging
import re
import httpx
import base64
from typing import List
from bs4 import BeautifulSoup
from sources.servicenow.schemas import (
    KBArticleBaseInfo,
    KBArticleInfo,
    KBArticleBaseInfoResponse,
    KBArticleInfoResponse,
)
from common.configuration import (
    SERVICENOW_BASE_URL,
    SERVICENOW_SUBSCRIPTION_KEY,
    SERVICENOW_ARTICLES_TO_INGEST,
    SERVICENOW_INGEST_ATTACHMENTS,
    SERVICENOW_INGEST_VIDEOS,
    SERVICENOW_CONVERT_IMAGES,
)


class ServiceNowApiClientV1:
    """
    A client to interact with ServiceNow knowledge article and attachment APIs.
    """

    def __init__(self):
        self.snow_client = httpx.AsyncClient()
        self.knowledge_articles_api = (
            f"{SERVICENOW_BASE_URL}/api/servicenow-tableapi/1.0/kb_knowledge"
        )
        self.attachment_download_api = f"{SERVICENOW_BASE_URL}/api/servicenow-attachment/v1.0/attachment/{{sys_id}}/file"

    async def get_kb_article_base_info(self) -> List[KBArticleBaseInfo]:
        """
        Fetches all published and active English knowledge article sys_ids.
        Returns a list of sys_ids.
        """
        # For development purpose, set the environment variable in local.settings to limit the records
        query_criteria = (
            "active=true^workflow_state=published^language=en^latest=true"
            if not SERVICENOW_ARTICLES_TO_INGEST
            else f"active=true^workflow_state=published^language=en^latest=true^sys_idIN{SERVICENOW_ARTICLES_TO_INGEST}"
        )
        fields_to_query = "sys_id,sys_updated_on"
        kb_metadata_request = self.__build_request(
            query_criteria, fields_to_query, self.knowledge_articles_api
        )
        kb_metadata_response = await self.snow_client.send(request=kb_metadata_request)
        kb_articles = KBArticleBaseInfoResponse.model_validate_json(
            kb_metadata_response.text
        )
        kb_articles.parse_dates()
        return kb_articles.result

    async def get_kb_article_content(
        self, article_base_info: KBArticleBaseInfo
    ) -> KBArticleInfo:
        """
        Fetches the html content for the given KB article.
        """
        query_criteria = f"sys_id={article_base_info.sys_id}"
        fields_to_query = "sys_id,text,article_id,number,language,short_description"
        kb_text_request = self.__build_request(
            query_criteria, fields_to_query, self.knowledge_articles_api
        )
        kb_text_response = await self.snow_client.send(request=kb_text_request)
        kb_article_text = KBArticleInfoResponse.model_validate_json(
            kb_text_response.text
        )
        if kb_article_text.result and len(kb_article_text.result) > 0:
            return kb_article_text.result[0]
        return None

    def __build_request(
        self, query_criteria: str, fields_to_query: str, base_api_url: str
    ):
        """
        Forms Http Request
        """
        headers = {"ocp-apim-subscription-key": SERVICENOW_SUBSCRIPTION_KEY}
        return self.snow_client.build_request(
            method="GET",
            url=f"{base_api_url}?sysparm_limit=1000&sysparm_query={query_criteria}&sysparm_fields={fields_to_query}",
            headers=headers,
        )

    async def download_attachment(self, sys_id: str) -> bytes:
        url = self.attachment_download_api.format(sys_id=sys_id)
        res = await self.snow_client.get(
            url, headers={"ocp-apim-subscription-key": SERVICENOW_SUBSCRIPTION_KEY}
        )
        content_type = res.headers.get("Content-Type", "application/octet-stream")
        if res.status_code == 200:
            return res.content, content_type
        logging.warning(f" Attachment download failed for {sys_id}")
        return None

    async def enrich_html_with_attachments(
        self, html: str, article_sys_id: str
    ) -> tuple[str, list[tuple[str, bytes]]]:
        soup = BeautifulSoup(html, "html.parser")
        attachments = []

        # Embed images
        if SERVICENOW_CONVERT_IMAGES == "Y":
            for img in soup.find_all("img"):
                src = img.get("src", "")
                match = re.search(r"sys_id=([a-fA-F0-9]{32})", src)
                if match:
                    sys_id = match.group(1)
                    try:
                        content, mime = await self.download_attachment(sys_id)
                        encoded = base64.b64encode(content).decode("utf-8")
                        img["src"] = f"data:{mime};base64,{encoded}"
                        print(f" Embedded image {sys_id}")
                    except Exception as e:
                        print(f" Failed to embed image {sys_id}: {e}")

                elif src.startswith("http"):
                    try:
                        response = await self.snow_client.get(src)
                        if response.status_code == 200:
                            mime = response.headers.get("Content-Type", "")
                            if mime.startswith("image/"):
                                encoded = base64.b64encode(response.content).decode(
                                    "utf-8"
                                )
                                img["src"] = f"data:{mime};base64,{encoded}"
                                print(f"embedded external image: {src}")
                            else:
                                print(f"skipped:{mime}")
                    except Exception as e:
                        print(f"failed {src}:{e}")

        # Capture videos
        if SERVICENOW_INGEST_VIDEOS == "Y":
            for video in soup.find_all("video"):
                src = video.get("src", "")
                match = re.search(r"sys_id=([a-fA-F0-9]{32})", src)
                if match:
                    sys_id = match.group(1)
                    try:
                        content, mime = await self.download_attachment(sys_id)
                        ext = {"video/mp4": ".mp4", "video/webm": ".webm"}.get(
                            mime, ".mp4"
                        )
                        filename = f"{article_sys_id}_attachment_{sys_id}{ext}"
                        attachments.append((filename, content))
                        video["src"] = filename
                        print(f"Downloaded video {sys_id}")
                    except Exception as e:
                        print(f"Failed to download video {sys_id}: {e}")

        # Capture PDFs
        if SERVICENOW_INGEST_ATTACHMENTS == "Y":
            for a in soup.find_all("a", href=True):
                href = a["href"]
                match = re.search(r"sys_id=([a-fA-F0-9]{32})", href)
                if match:
                    sys_id = match.group(1)
                    try:
                        content, mime = await self.download_attachment(sys_id)
                        ext = {"a/pdf": ".pdf", "application/pdf": ".pdf"}.get(
                            mime, ".pdf"
                        )
                        filename = f"{article_sys_id}_attachment_{sys_id}{ext}"
                        attachments.append((filename, content))
                        a["href"] = filename
                        print(f"Downloaded pdf {sys_id}")
                    except Exception as e:
                        print(f"Failed to download pdf {sys_id}: {e}")

        return str(soup), attachments
