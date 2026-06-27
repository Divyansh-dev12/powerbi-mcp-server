"""Unit tests for PowerBIClient — all HTTP calls are mocked."""

import time
import pytest
from unittest.mock import patch, MagicMock
from powerbi_mcp.client import PowerBIClient, _PAGE_SIZE


@pytest.fixture(autouse=True)
def env_vars(monkeypatch):
    monkeypatch.setenv("POWERBI_TENANT_ID", "test-tenant")
    monkeypatch.setenv("POWERBI_CLIENT_ID", "test-client")
    monkeypatch.setenv("POWERBI_CLIENT_SECRET", "test-secret")


def _token_response(expires_in=3600):
    m = MagicMock()
    m.json.return_value = {"access_token": "test-token", "expires_in": expires_in}
    m.raise_for_status.return_value = None
    return m


def _api_response(data):
    m = MagicMock()
    m.json.return_value = data
    m.raise_for_status.return_value = None
    return m


@patch("powerbi_mcp.client.requests.post")
@patch("powerbi_mcp.client.requests.get")
class TestTokenCaching:
    def test_token_fetched_once_when_valid(self, mock_get, mock_post):
        mock_post.return_value = _token_response(expires_in=3600)
        mock_get.return_value = _api_response({"value": []})

        client = PowerBIClient()
        client.list_workspaces()
        client.list_datasets()

        assert mock_post.call_count == 1, "Token should be fetched only once while valid"

    def test_token_refreshed_when_expired(self, mock_get, mock_post):
        mock_post.return_value = _token_response(expires_in=3600)
        mock_get.return_value = _api_response({"value": []})

        client = PowerBIClient()
        _ = client.access_token
        client._token_expiry = time.time() - 1  # force expiry

        _ = client.access_token
        assert mock_post.call_count == 2, "Token should be refreshed after expiry"


@patch("powerbi_mcp.client.requests.post")
@patch("powerbi_mcp.client.requests.get")
class TestPagination:
    def test_single_page(self, mock_get, mock_post):
        mock_post.return_value = _token_response()
        page = [{"id": str(i)} for i in range(10)]
        mock_get.return_value = _api_response({"value": page})

        client = PowerBIClient()
        result = client.list_workspaces()

        assert len(result) == 10
        assert mock_get.call_count == 1

    def test_multiple_pages(self, mock_get, mock_post):
        mock_post.return_value = _token_response()
        full_page = [{"id": str(i)} for i in range(_PAGE_SIZE)]
        partial_page = [{"id": str(i)} for i in range(5)]
        mock_get.side_effect = [
            _api_response({"value": full_page}),
            _api_response({"value": partial_page}),
        ]

        client = PowerBIClient()
        result = client.list_workspaces()

        assert len(result) == _PAGE_SIZE + 5
        assert mock_get.call_count == 2


@patch("powerbi_mcp.client.requests.post")
@patch("powerbi_mcp.client.requests.get")
class TestWorkspaceRouting:
    def test_list_workspaces(self, mock_get, mock_post):
        mock_post.return_value = _token_response()
        mock_get.return_value = _api_response({"value": [{"id": "ws1", "name": "Finance"}]})

        client = PowerBIClient()
        result = client.list_workspaces()

        assert result[0]["name"] == "Finance"
        assert "/groups" in mock_get.call_args[0][0]

    def test_list_datasets_with_workspace(self, mock_get, mock_post):
        mock_post.return_value = _token_response()
        mock_get.return_value = _api_response({"value": []})

        client = PowerBIClient()
        client.list_datasets(workspace_id="ws-123")

        assert "/groups/ws-123/datasets" in mock_get.call_args[0][0]

    def test_list_datasets_without_workspace(self, mock_get, mock_post):
        mock_post.return_value = _token_response()
        mock_get.return_value = _api_response({"value": []})

        client = PowerBIClient()
        client.list_datasets()

        assert "/groups/" not in mock_get.call_args[0][0]
        assert "/datasets" in mock_get.call_args[0][0]


@patch("powerbi_mcp.client.requests.post")
class TestDaxAndRefresh:
    def test_execute_dax(self, mock_post):
        token_resp = _token_response()
        dax_resp = MagicMock()
        dax_resp.json.return_value = {"results": [{"tables": []}]}
        dax_resp.raise_for_status.return_value = None
        mock_post.side_effect = [token_resp, dax_resp]

        client = PowerBIClient()
        result = client.execute_dax("ds-1", "EVALUATE Sales", workspace_id="ws-1")

        assert "results" in result
        call_url = mock_post.call_args_list[1][0][0]
        assert "/groups/ws-1/datasets/ds-1/executeQueries" in call_url

    def test_refresh_dataset(self, mock_post):
        token_resp = _token_response()
        refresh_resp = MagicMock()
        refresh_resp.json.side_effect = ValueError("no body")
        refresh_resp.status_code = 202
        refresh_resp.raise_for_status.return_value = None
        mock_post.side_effect = [token_resp, refresh_resp]

        client = PowerBIClient()
        result = client.refresh_dataset("ds-1", workspace_id="ws-1")

        assert result == {"status": 202}


@patch("powerbi_mcp.client.requests.post")
@patch("powerbi_mcp.client.requests.get")
class TestReports:
    def test_get_report_pages(self, mock_get, mock_post):
        mock_post.return_value = _token_response()
        mock_get.return_value = _api_response({"value": [{"name": "ReportSection1", "displayName": "Overview"}]})

        client = PowerBIClient()
        pages = client.get_report_pages("rpt-1", workspace_id="ws-1")

        assert pages[0]["displayName"] == "Overview"
        assert "/groups/ws-1/reports/rpt-1/pages" in mock_get.call_args[0][0]

    def test_get_report_visuals(self, mock_get, mock_post):
        mock_post.return_value = _token_response()
        mock_get.return_value = _api_response({"value": [{"name": "v1", "type": "barChart"}]})

        client = PowerBIClient()
        visuals = client.get_report_visuals("rpt-1", "ReportSection1", workspace_id="ws-1")

        assert visuals[0]["type"] == "barChart"
