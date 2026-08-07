"""AlbertaLidar MCP server — the pipeline as first-class agent tools.

Transports
----------
stdio (Claude Desktop / Claude Code / Cowork local config):
    python server/mcp_server.py

streamable HTTP (remote agents; mounted by server/app.py at /mcp):
    uvicorn server.app:app --port 8080   ->   http://localhost:8080/mcp

Claude Desktop config snippet:
    {
      "mcpServers": {
        "alberta-lidar": {
          "command": "python",
          "args": ["C:/Users/chris/AlbertaLidar/server/mcp_server.py"]
        }
      }
    }

Each tool returns compact JSON; heavy artifacts (PNG renders, PLY point
clouds) stay on disk and are referenced by name so an agent can fetch them
via the REST route /v1/sites/{slug}/artifacts/{name} when it needs pixels.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server.fastmcp import FastMCP

from server import core

mcp = FastMCP(
    "alberta-lidar",
    instructions=(
        "Tools for finding and analyzing free Canadian LiDAR (NRCan "
        "CanElevation point clouds + HRDEM rasters), tuned for reading "
        "archaeological earthworks. Typical flow: search_ab_lidar or "
        "find_coverage -> run_analysis -> poll_job -> get_site / "
        "detect_disturbances."),
)


@mcp.tool()
def find_coverage(lat: float, lon: float, radius_deg: float = 0.02) -> dict:
    """List CanElevation COPC LiDAR tiles (project + download URL) covering a
    WGS84 point. radius_deg widens the search box (0.02 ~ 2 km)."""
    return core.find_coverage(lat, lon, radius_deg)


@mcp.tool()
def search_ab_lidar(lat: float, lon: float, radius_deg: float = 0.05, provider: str = "") -> dict:
    """Global Alberta LiDAR search: true polygon-containment coverage check
    (not bbox overlap, which can claim coverage across a real gap in a
    project's own tile mosaic) across every provider touching Alberta, plus
    a live cross-check against GeoDiscover Alberta's own catalog. Pass
    provider="AB" to restrict to Alberta-government-submitted flights only
    — leave blank to search all providers, since the best coverage (e.g.
    Calgary's 2020 city-wide survey) is often submitted under NRCAN."""
    return core.search_ab_lidar(lat, lon, radius_deg, provider or None)


@mcp.tool()
def hrdem_lookup(lat: float, lon: float) -> dict:
    """List HRDEM raster products (1 m DTM/DSM, hillshade, slope, aspect, with
    direct download URLs) at a point, from NRCan's live coverage service."""
    return core.hrdem_lookup(lat, lon)


@mcp.tool()
def borden_encode(lat: float, lon: float) -> dict:
    """Encode a point into its Borden archaeological grid block (e.g. EePf)
    and return the 10'x10' block bounds."""
    return core.borden_code(lat, lon)


@mcp.tool()
def list_sites() -> list[dict]:
    """The density-ranked database of documented Alberta archaeological sites,
    with per-site COPC tile URLs and whether a built silo already exists."""
    return core.list_sites()


@mcp.tool()
def get_site(slug: str) -> dict:
    """Silo metadata, artifact inventory, and pit detections for an analyzed
    site (slug from list_sites, e.g. 'cluny_fortified_village')."""
    return core.get_site(slug)


@mcp.tool()
def run_analysis(site: str, tile_url: str | None = None,
                 half_size_m: float = 250.0) -> dict:
    """Start the full six-stage silo build (COPC slice -> stage visuals ->
    disturbance detector) for a site as a background job. Returns a job_id;
    poll with poll_job. Downloads the tile on first use (can take minutes)."""
    return core.start_analysis(site, tile_url, half_size_m)


@mcp.tool()
def poll_job(job_id: str) -> dict:
    """Progress of an analysis job: current stage, status, and the final
    silo summary when done."""
    return core.job_status(job_id)


@mcp.tool()
def detect_disturbances(site: str, pit_depth_m: float = 0.12,
                        min_area_m2: float = 0.8,
                        max_area_m2: float = 40.0) -> dict:
    """Re-run the soil-disturbance detector on a built slice with custom
    physical thresholds (defaults = the parameters that located Buckingham
    House). Raise pit_depth/min_area toward ring scale for stone features."""
    return core.detect(site, pit_depth_m, min_area_m2, max_area_m2)


if __name__ == "__main__":
    mcp.run()  # stdio transport
