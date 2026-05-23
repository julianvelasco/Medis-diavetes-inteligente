import httpx

from app.core.config import settings
from app.core.logging import get_logger


logger = get_logger(__name__)


class FHIRClient:
    def __init__(self, base_url: str | None = None, auth_token: str | None = None):
        self.base_url = base_url or settings.fhir_server_url
        self.auth_token = auth_token
        self.client = httpx.AsyncClient(timeout=30.0)

    def _headers(self) -> dict:
        headers = {"Accept": "application/fhir+json", "Content-Type": "application/fhir+json"}
        if self.auth_token:
            headers["Authorization"] = f"Bearer {self.auth_token}"
        return headers

    async def read(self, resource_type: str, resource_id: str) -> dict | None:
        try:
            response = await self.client.get(
                f"{self.base_url}/{resource_type}/{resource_id}",
                headers=self._headers(),
            )
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.warning("fhir_read_error", error=str(e), resource_type=resource_type, resource_id=resource_id)
            return None

    async def search(
        self,
        resource_type: str,
        params: dict | None = None,
    ) -> dict | None:
        try:
            response = await self.client.get(
                f"{self.base_url}/{resource_type}",
                params=params,
                headers=self._headers(),
            )
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.warning("fhir_search_error", error=str(e), resource_type=resource_type)
            return None

    async def create(self, resource_type: str, resource: dict) -> dict | None:
        try:
            response = await self.client.post(
                f"{self.base_url}/{resource_type}",
                json=resource,
                headers=self._headers(),
            )
            if response.status_code in (200, 201):
                return response.json()
            logger.warning("fhir_create_failed", status=response.status_code, body=response.text)
            return None
        except Exception as e:
            logger.warning("fhir_create_error", error=str(e), resource_type=resource_type)
            return None

    async def update(self, resource_type: str, resource_id: str, resource: dict) -> dict | None:
        try:
            response = await self.client.put(
                f"{self.base_url}/{resource_type}/{resource_id}",
                json=resource,
                headers=self._headers(),
            )
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.warning("fhir_update_error", error=str(e), resource_type=resource_type, resource_id=resource_id)
            return None

    async def delete(self, resource_type: str, resource_id: str) -> bool:
        try:
            response = await self.client.delete(
                f"{self.base_url}/{resource_type}/{resource_id}",
                headers=self._headers(),
            )
            if response.status_code in (200, 204):
                return True
            logger.warning(
                "fhir_delete_failed",
                resource_type=resource_type,
                resource_id=resource_id,
                status=response.status_code,
                body=response.text[:200],
            )
            return False
        except Exception as e:
            logger.warning("fhir_delete_error", error=str(e), resource_type=resource_type, resource_id=resource_id)
            return False

    async def execute_operation(
        self,
        resource_type: str,
        resource_id: str | None,
        operation: str,
        params: dict | None = None,
    ) -> dict | None:
        if resource_id:
            url = f"{self.base_url}/{resource_type}/{resource_id}/${operation}"
        else:
            url = f"{self.base_url}/{resource_type}/${operation}"

        response = await self.client.post(
            url,
            json=params or {},
            headers=self._headers(),
        )
        if response.status_code == 200:
            return response.json()
        return None

    async def close(self):
        await self.client.aclose()