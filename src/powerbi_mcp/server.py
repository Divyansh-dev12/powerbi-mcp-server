"""Power BI MCP server — exposes Power BI capabilities as MCP tools."""

from mcp.server.fastmcp import FastMCP
from .client import PowerBIClient

mcp = FastMCP("powerbi")
_client: PowerBIClient | None = None


def get_client() -> PowerBIClient:
    global _client
    if _client is None:
        _client = PowerBIClient()
    return _client


# ── Workspaces ───────────────────────────────────────────────────────────────

@mcp.tool()
def list_workspaces() -> list[dict]:
    """List all Power BI workspaces (groups) the service principal has access to."""
    return get_client().list_workspaces()


# ── Datasets ─────────────────────────────────────────────────────────────────

@mcp.tool()
def list_datasets(workspace_id: str | None = None) -> list[dict]:
    """
    List datasets in a workspace or across all workspaces.

    Args:
        workspace_id: Optional workspace (group) ID. Omit for the default workspace.
    """
    return get_client().list_datasets(workspace_id)


@mcp.tool()
def execute_dax_query(dataset_id: str, dax_query: str, workspace_id: str | None = None) -> dict:
    """
    Execute a DAX query against a Power BI dataset and return the results.

    Args:
        dataset_id: The dataset ID to query.
        dax_query: A valid DAX query string, e.g. "EVALUATE SUMMARIZE(Sales, Sales[Region])".
        workspace_id: Optional workspace ID that contains the dataset.
    """
    return get_client().execute_dax(dataset_id, dax_query, workspace_id)


@mcp.tool()
def refresh_dataset(dataset_id: str, workspace_id: str | None = None) -> dict:
    """
    Trigger an on-demand refresh of a Power BI dataset.

    Args:
        dataset_id: The dataset ID to refresh.
        workspace_id: Optional workspace ID that contains the dataset.
    """
    return get_client().refresh_dataset(dataset_id, workspace_id)


# ── Reports ──────────────────────────────────────────────────────────────────

@mcp.tool()
def list_reports(workspace_id: str | None = None) -> list[dict]:
    """
    List reports in a workspace or across all workspaces.

    Args:
        workspace_id: Optional workspace ID. Omit for the default workspace.
    """
    return get_client().list_reports(workspace_id)


@mcp.tool()
def get_report_pages(report_id: str, workspace_id: str | None = None) -> list[dict]:
    """
    Get all pages in a Power BI report.

    Args:
        report_id: The report ID.
        workspace_id: Optional workspace ID that contains the report.
    """
    return get_client().get_report_pages(report_id, workspace_id)


@mcp.tool()
def get_report_visuals(report_id: str, page_name: str, workspace_id: str | None = None) -> list[dict]:
    """
    Get all visuals on a specific page of a Power BI report.

    Args:
        report_id: The report ID.
        page_name: The page name (from get_report_pages).
        workspace_id: Optional workspace ID that contains the report.
    """
    return get_client().get_report_visuals(report_id, page_name, workspace_id)
