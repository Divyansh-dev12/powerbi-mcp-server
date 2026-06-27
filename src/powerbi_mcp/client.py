"""Power BI REST API client using Service Principal authentication."""

import os
import requests
from functools import cached_property


AUTHORITY = "https://login.microsoftonline.com"
SCOPE = "https://analysis.windows.net/powerbi/api/.default"
BASE_URL = "https://api.powerbi.com/v1.0/myorg"
XMLA_BASE = "https://api.powerbi.com/v1.0/myorg"


class PowerBIClient:
    def __init__(self):
        self.tenant_id = os.environ["POWERBI_TENANT_ID"]
        self.client_id = os.environ["POWERBI_CLIENT_ID"]
        self.client_secret = os.environ["POWERBI_CLIENT_SECRET"]

    @cached_property
    def access_token(self) -> str:
        url = f"{AUTHORITY}/{self.tenant_id}/oauth2/v2.0/token"
        resp = requests.post(url, data={
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "scope": SCOPE,
        })
        resp.raise_for_status()
        return resp.json()["access_token"]

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.access_token}"}

    def _get(self, path: str) -> dict:
        resp = requests.get(f"{BASE_URL}{path}", headers=self._headers())
        resp.raise_for_status()
        return resp.json()

    def _post(self, path: str, json: dict | None = None) -> dict:
        resp = requests.post(f"{BASE_URL}{path}", headers=self._headers(), json=json)
        resp.raise_for_status()
        try:
            return resp.json()
        except Exception:
            return {"status": resp.status_code}

    # ── Workspaces ──────────────────────────────────────────────────────────

    def list_workspaces(self) -> list[dict]:
        return self._get("/groups")["value"]

    # ── Datasets ─────────────────────────────────────────────────────────────

    def list_datasets(self, workspace_id: str | None = None) -> list[dict]:
        path = f"/groups/{workspace_id}/datasets" if workspace_id else "/datasets"
        return self._get(path)["value"]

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
        return self._post(path, json={"queries": [{"query": dax_query}], "serializerSettings": {"includeNulls": True}})

    # ── Reports ──────────────────────────────────────────────────────────────

    def list_reports(self, workspace_id: str | None = None) -> list[dict]:
        path = f"/groups/{workspace_id}/reports" if workspace_id else "/reports"
        return self._get(path)["value"]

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
