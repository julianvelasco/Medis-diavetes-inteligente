import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.services.fhir.client import FHIRClient


class TestFHIRClient:
    @pytest.fixture
    def client(self):
        return FHIRClient(base_url="http://localhost:8080/fhir", auth_token="test-token")

    @pytest.mark.asyncio
    async def test_read_success(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"resourceType": "Patient", "id": "p-123"}

        with patch.object(client.client, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_response
            result = await client.read("Patient", "p-123")

        assert result is not None
        assert result["id"] == "p-123"
        mock_get.assert_called_once()

    @pytest.mark.asyncio
    async def test_read_not_found(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 404

        with patch.object(client.client, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_response
            result = await client.read("Patient", "nonexistent")

        assert result is None

    @pytest.mark.asyncio
    async def test_search_success(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"resourceType": "Bundle", "total": 2}

        with patch.object(client.client, "get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_response
            result = await client.search("Observation", {"patient": "p-123"})

        assert result is not None
        assert result["total"] == 2

    @pytest.mark.asyncio
    async def test_create_success(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 201
        mock_response.json.return_value = {"resourceType": "Patient", "id": "new-123"}

        with patch.object(client.client, "post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await client.create("Patient", {"resourceType": "Patient"})

        assert result is not None
        assert result["id"] == "new-123"

    @pytest.mark.asyncio
    async def test_create_failure(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.text = "Validation error"

        with patch.object(client.client, "post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await client.create("Patient", {})

        assert result is None

    @pytest.mark.asyncio
    async def test_update_success(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"resourceType": "Patient", "id": "p-123", "name": [{"family": "Updated"}]}

        with patch.object(client.client, "put", new_callable=AsyncMock) as mock_put:
            mock_put.return_value = mock_response
            result = await client.update("Patient", "p-123", {"resourceType": "Patient"})

        assert result is not None
        assert result["name"][0]["family"] == "Updated"

    @pytest.mark.asyncio
    async def test_update_not_found(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 404

        with patch.object(client.client, "put", new_callable=AsyncMock) as mock_put:
            mock_put.return_value = mock_response
            result = await client.update("Patient", "nonexistent", {})

        assert result is None

    @pytest.mark.asyncio
    async def test_delete_success_200(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = ""

        with patch.object(client.client, "delete", new_callable=AsyncMock) as mock_delete:
            mock_delete.return_value = mock_response
            result = await client.delete("Patient", "p-123")

        assert result is True
        mock_delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_success_204(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 204
        mock_response.text = ""

        with patch.object(client.client, "delete", new_callable=AsyncMock) as mock_delete:
            mock_delete.return_value = mock_response
            result = await client.delete("Observation", "obs-456")

        assert result is True

    @pytest.mark.asyncio
    async def test_delete_not_found(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.text = "Resource not found"

        with patch.object(client.client, "delete", new_callable=AsyncMock) as mock_delete:
            mock_delete.return_value = mock_response
            result = await client.delete("Patient", "nonexistent")

        assert result is False

    @pytest.mark.asyncio
    async def test_delete_forbidden(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 403
        mock_response.text = "Forbidden"

        with patch.object(client.client, "delete", new_callable=AsyncMock) as mock_delete:
            mock_delete.return_value = mock_response
            result = await client.delete("Patient", "p-123")

        assert result is False

    @pytest.mark.asyncio
    async def test_execute_operation_instance(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"resourceType": "Parameters", "status": "complete"}

        with patch.object(client.client, "post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await client.execute_operation("Patient", "p-123", "everything")

        assert result is not None
        mock_post.assert_called_once()
        call_args = mock_post.call_args
        assert "$everything" in call_args[0][0]

    @pytest.mark.asyncio
    async def test_execute_operation_system(self, client):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"resourceType": "Parameters"}

        with patch.object(client.client, "post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            result = await client.execute_operation("Patient", None, "meta")

        assert result is not None

    @pytest.mark.asyncio
    async def test_headers_include_auth(self, client):
        headers = client._headers()
        assert "Authorization" in headers
        assert headers["Authorization"] == "Bearer test-token"
        assert headers["Accept"] == "application/fhir+json"
        assert headers["Content-Type"] == "application/fhir+json"

    @pytest.mark.asyncio
    async def test_headers_without_auth(self):
        client = FHIRClient(base_url="http://localhost:8080/fhir")
        headers = client._headers()
        assert "Authorization" not in headers

    @pytest.mark.asyncio
    async def test_close(self, client):
        with patch.object(client.client, "aclose", new_callable=AsyncMock) as mock_close:
            await client.close()
            mock_close.assert_called_once()