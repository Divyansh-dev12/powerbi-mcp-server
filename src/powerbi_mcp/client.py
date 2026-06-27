"""Power BI REST API client using Service Principal authentication."""

import os
import time
import requests

AUTHORITY = "https://login.microsoftonline.com"
SCOPE = "https://analysis.windows.net/powerbi/api/.default"
BASE_URL = "https://api.powerbi.com/v1.0/myorg"
_PAGE_SIZE = 1000  # max Power BI allows per page


class PowerBIClient:
    def __init__(self):
        self.tenant_id = os.environ["POWERBI_TENANT_ID"]
        self.client_id = os.environ["POWERBI_CLIENT_ID"]
        self.client_secret = os.environ["POWERBI_CLIENT_SECRET"]
        self._token: str | None = None
        self._token_expiry: float = 0.0

    # ── Auth ─────────────────────────────────────────────────────────────────

    @property
    def access_token(self) -> str:
        if self._token and time.time() < self._token_expiry - 60:
            return self._token
        url = f"{AUTHORITY}/{self.tenant_id}/oauth2/v2.0/token"
        resp = requests.post(url, data={
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "scope": SCOPE,
        }, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        self._token = data["access_token"]
        self._token_expiry = time.time() + data.get("expires_in", 3600)
        return self._token

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.access_token}"}

    # ── HTTP helpers ──────────────────────────────────────────────────────────

    def _get(self, path: str) -> dict:
        resp = requests.get(f"{BASE_URL}{path}", headers=self._headers(), timeout=30)
        resp.raise_for_status()
        return resp.json()

    def _get_paged(self, path: str) -> list[dict]:
        """Fetch all pages for endpoints that support OData $top/$skip."""
        results: list[dict] = []
        skip = 0
        while True:
            sep = "&" if "?" in path else "?"
            resp = requests.get(
                f"{BASE_URL}{path}{sep}$top={_PAGE_SIZE}&$skip={skip}",
                headers=self._headers(),
                timeout=30,
            )
            resp.raise_for_status()
            page = resp.json().get("value", [])
            results.extend(page)
            if len(page) < _PAGE_SIZE:
                break
            skip += _PAGE_SIZE
        return results

    def _post(self, path: str, json: dict | None = None) -> dict:
        resp = requests.post(
            f"{BASE_URL}{path}", headers=self._headers(), json=json, timeout=60
        )
        resp.raise_for_status()
        try:
            return resp.json()
        except Exception:
            return {"status": resp.status_code}

    # ── Workspaces ────────────────────────────────────────────────────────────

    def list_workspaces(self) -> list[dict]:
        return self._get_paged("/groups")

    # ── Datasets ──────────────────────────────────────────────────────────────

    def list_datasets(self, workspace_id: str | None = None) -> list[dict]:
        path = f"/groups/{workspace_id}/datasets" if workspace_id else "/datasets"
        return self._get_paged(path)

    def refresh_dataset(self, dataset_id: str, workspace_id: str | None = None) -> dict:
        path = (
            f"/groups/{workspace_id}/datasets/{dataset_id}/refreshes"
            if workspace_id
            else f"/datasets/{dataset_id}/refreshes"
        )
        return self._post(path)

    def execute_dax(self, dataset_id: str, dax_query: str, workspace_id: str | None = None) -> dict:
        path = (
            f"/groups/{workspace_id}/datasets/{dataset_id}/executeQueries"
            if workspace_id
            else f"/datasets/{dataset_id}/executeQueries"
        )
        return self._post(path, json={
            "queries": [{"query": dax_query}],
            "serializerSettings": {"includeNulls": True},
        })

    # ── Reports ───────────────────────────────────────────────────────────────

    def list_reports(self, workspace_id: str | None = None) -> list[dict]:
        path = f"/groups/{workspace_id}/reports" if workspace_id else "/reports"
        return self._get_paged(path)

    def get_report_pages(self, report_id: str, workspace_id: str | None = None) -> list[dict]:
        path = (
            f"/groups/{workspace_id}/reports/{report_id}/pages"
            if workspace_id
            else f"/reports/{report_id}/pages"
        )
        return self._get(path)["value"]

    def get_report_visuals(self, report_id: str, page_name: str, workspace_id: str | None = None) -> list[dict]:
        path = (
            f"/groups/{workspace_id}/reports/{report_id}/pages/{page_name}/visuals"
            if workspace_id
            else f"/reports/{report_id}/pages/{page_name}/visuals"
        )
        return self._get(path)["value"]
