from common.request_context import RequestContext
from configuration import EAM_API_URL, EAM_API_KEY
import httpx
import logging
import urllib.parse
from ai.schemas import ApplicationMetadataList, ApplicationMinimalMetadata

class EAMApiClient:
    def __init__(self, request_context: RequestContext):
        self.http_client = request_context.eam_http_client
        self.logger = logging.getLogger("uvicorn")

    async def get_application_metadata(
        self, app_id: str | None, app_name: str | None
    ) -> str | None:
        if app_name:
            return await self.__get_app_metadata_by_app_name(app_name.strip())
        elif app_id:
            if app_id.upper().startswith("BSN"): # BSNID                
                return await self.__get_app_metadata_by_bsnnumber(app_id.strip())
            else:
                return await self.__get_app_metadata_by_eam_id(app_id.strip())
        else:
            return None

    async def get_responsible_apps_for_user_id(self, user_id: str) -> str | None:
        url = f"BusinessApplications/responsibility/{user_id.strip()}?page=1&pageSize=100"
        return await self.__invoke_eam_api_get_list(url)

    async def get_responsible_apps_for_username(
        self, lastname: str, firstname: str
    ) -> str | None:
        url = f"BusinessApplications/responsibility/{urllib.parse.quote(lastname.strip())}/{urllib.parse.quote(firstname.strip())}?page=1&pageSize=50"
        return await self.__invoke_eam_api_get_list(url)

    async def __get_app_metadata_by_eam_id(self, app_id: str) -> str | None:
        return await self.__invoke_eam_api_get(f"BusinessApplications/{app_id}")
    
    async def __get_app_metadata_by_bsnnumber(self, app_id: str) -> str | None:
        return await self.__invoke_eam_api_get(f"BaseEAMEntities/{app_id}")

    async def __get_app_metadata_by_app_name(self, app_name: str) -> str | None:
        url = f"BusinessApplications/search/name/{urllib.parse.quote(app_name)}?page=1&pageSize=5"
        return await self.__invoke_eam_api_get(url)

    async def get_app_metadata_by_bgw_category(self, bgw_category: str) -> str | None:
        url = f"BusinessApplications/security/BGW/{urllib.parse.quote(bgw_category)}?page=1&pageSize=500"
        return await self.__invoke_eam_api_get_list(url)
    
    async def __invoke_eam_api_get_list(self, url: str) -> str | None:
        response_json = await self.__invoke_eam_api_get(url)
        if response_json:
            try:
                # Only returning a subset of the fields in the response
                app_list = ApplicationMetadataList.model_validate_json(response_json)
                return app_list.model_dump_json()
            except Exception as e:
                self.logger.error(f"Error parsing EAM API response: {e}")
                return None
        return None

    async def __invoke_eam_api_get(self, url: str) -> str | None:
        max_retries = 2
        for attempt in range(1, max_retries + 1):
            try:
                headers = {"Ocp-Apim-Subscription-Key": EAM_API_KEY}
                eam_response = await self.http_client.get(
                    url=f"{EAM_API_URL}/{url}", headers=headers
                )
                if eam_response.status_code != httpx.codes.OK:
                    self.logger.warning(
                        f"EAM API {url}- returned an unsuccessful response. "
                        f"Status code: {eam_response.status_code} (Attempt {attempt}/{max_retries})"
                    )
                    if attempt == max_retries:
                        return None
                    continue
                eam_response_json = eam_response.text
                self.logger.info(f"Received response from api : {eam_response_json}")
                return eam_response_json
            except Exception as e:
                self.logger.error(
                    f"Exception during EAM API call (Attempt {attempt}/{max_retries}): {e}"
                )
                if attempt == max_retries:
                    return None
