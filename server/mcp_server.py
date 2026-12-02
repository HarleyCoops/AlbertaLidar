"""AlbertaLidar MCP server — the pipeline as first-class agent tools (MCP v1 & v2 compatible)."""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from mcp.server.mcpserver import MCPServer as _MCPClass
except ImportError:  # pragma: no cover - fallback for mcp < 2.0
    from mcp.server.fastmcp import FastMCP as _MCPClass

from server import core

mcp = _MCPClass(
    "alberta-lidar",
    instructions=(
        "Tools for finding, auditing, and rendering free Canadian LiDAR and elevation data "
        "(NRCan CanElevation COPC point clouds, HRDEM 1m COGs, and MRDEM-30 bare-earth fallback) "
        "for ANY coordinate or GeoJSON AOI in Alberta/Canada. "
        "Typical flow: geocode_place -> audit_location -> explore_location -> poll_job -> get_site."
    ),
)


@mcp.tool()
def find_coverage(lat: float, lon: float, radius_deg: float = 0.02) -> dict:
    """List CanElevation COPC LiDAR tiles covering a WGS84 point."""
    return core.find_coverage(lat, lon, radius_deg)


@mcp.tool()
def search_ab_lidar(lat: float, lon: float, radius_deg: float = 0.05, provider: str = "") -> dict:
    """Polygon-accurate Alberta LiDAR coverage check + live GeoDiscover Alberta catalog."""
    return core.search_ab_lidar(lat, lon, radius_deg, provider or None)


@mcp.tool()
def audit_location(lat: float, lon: float, half_size_m: float = 500.0) -> dict:
    """Unified 3-tier LiDAR & elevation audit for ANY location: CanElevation COPC point clouds
    (with live 375-byte LAS header density + nearest gap distance/bearing), pixel-verified
    NRCan HRDEM 1m COG rasters, MRDEM-30 fallback, and Borden minor block."""
    return core.audit_location(lat=lat, lon=lon, half_size_m=half_size_m)


@mcp.tool()
def explore_location(
    lat: float,
    lon: float,
    half_size_m: float = 500.0,
    name: str = "",
    prefer_tier: str = "auto",
    wait: bool = False,
) -> dict:
    """Acquire best-available LiDAR/DEM at ANY (lat, lon) in Alberta/Canada, run multi-shape
    feature/landform detection, and render full 2D/3D artifacts (bare-earth DTM+LRM, fine LRM,
    landform fusion, 3D oblique, Cesium globe drapes, colored PLY, GeoTIFF, and web 3D mesh)."""
    return core.explore_any_location(
        lat=lat,
        lon=lon,
        half_size_m=half_size_m,
        name=name or None,
        prefer_tier=prefer_tier,
        async_job=not wait,
    )


@mcp.tool()
def geocode_place(query: str) -> dict:
    """Search Canadian Geographical Names (CGNDB), documented archaeological sites,
    Borden codes (e.g. EePf), or coordinate strings."""
    return core.geocode_query(query)


@mcp.tool()
def hrdem_lookup(lat: float, lon: float) -> dict:
    """List NRCan HRDEM raster products (DTM/DSM/hillshade/slope/aspect) at a point."""
    return core.hrdem_lookup(lat, lon)


@mcp.tool()
def borden_encode(lat: float, lon: float) -> dict:
    """Encode a point into its Borden archaeological grid block and return its 10'x10' bounds."""
    return core.borden_code(lat, lon)


@mcp.tool()
def list_sites() -> list[dict]:
    """Density-ranked database of documented Alberta archaeological sites."""
    return core.list_sites()


@mcp.tool()
def list_silos() -> list[dict]:
    """List all built site and custom-location silos on disk."""
    return core.list_silos()


@mcp.tool()
def get_site(slug: str) -> dict:
    """Silo metadata, artifact inventory, and detections for an analyzed site or custom location."""
    return core.get_site(slug)


@mcp.tool()
def run_analysis(site: str, tile_url: str | None = None, half_size_m: float = 250.0) -> dict:
    """Start a full silo build for a named site as a background job."""
    return core.start_analysis(site, tile_url, half_size_m)


@mcp.tool()
def poll_job(job_id: str) -> dict:
    """Progress and completion result of an analysis or exploration job."""
    return core.job_status(job_id)


@mcp.tool()
def detect_disturbances(
    site: str,
    pit_depth_m: float = 0.12,
    min_area_m2: float = 0.8,
    max_area_m2: float = 40.0,
) -> dict:
    """Re-run the multi-shape soil-disturbance detector with custom physical thresholds."""
    return core.detect(site, pit_depth_m, min_area_m2, max_area_m2)


if __name__ == "__main__":
    mcp.run()
