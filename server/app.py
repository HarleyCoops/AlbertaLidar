"""AlbertaLidar REST API — FastAPI shell over server/core.py.

Run:
    uvicorn server.app:app --host 127.0.0.1 --port 8080
    # interactive OpenAPI 3.1 docs at http://127.0.0.1:8080/docs
"""
from __future__ import annotations

import os
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import core

app = FastAPI(
    title="AlbertaLidar Universal Explorer API",
    version="2.0.0",
    description=(
        "Universal Alberta & Canadian LiDAR discovery, 3-tier point-cloud/DEM streaming, "
        "cultural earthwork & landform detection, and 2D/3D rendering from any coordinate or AOI."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    site: str | None = Field(None, description="Site name or slug from /v1/sites")
    lat: float | None = Field(None, description="Optional WGS84 latitude for arbitrary location")
    lon: float | None = Field(None, description="Optional WGS84 longitude for arbitrary location")
    tile_url: str | None = Field(None, description="Override COPC tile URL")
    half_size_m: float = Field(400.0, gt=24, le=12000, description="Half-width of analysis window (m)")
    prefer_tier: str = Field("auto", description="auto | copc_pointcloud | hrdem_1m | mrdem_30m")


class ExploreRequest(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    half_size_m: float = Field(500.0, ge=60, le=12000)
    name: str | None = None
    slug: str | None = None
    prefer_tier: str = Field("auto")
    geojson_aoi: dict[str, Any] | None = None
    sync: bool = Field(False, description="Run synchronously instead of background job")


class AuditRequest(BaseModel):
    lat: float | None = None
    lon: float | None = None
    half_size_m: float = Field(500.0, ge=50, le=50000)
    geojson_aoi: dict[str, Any] | None = None
    include_geodiscover: bool = True


class DetectRequest(BaseModel):
    site: str
    pit_depth_m: float = Field(0.12, gt=0.01, le=5.0)
    min_area_m2: float = Field(0.8, gt=0.05)
    max_area_m2: float = Field(40.0, gt=1.0)


@app.get("/health")
def health():
    sites = core.list_sites()
    silos = core.list_silos()
    cov = core._load_pipeline("find_coverage", "01_find_coverage.py", cached=True)
    meta = cov.local_index_info()
    return {
        "ok": True,
        "version": "2.0.0",
        "sites": len(sites),
        "silos": len(silos),
        "index_last_modified": (meta.get("Index_LiDARtiles_tuileslidar") or {}).get("last_modified"),
    }


@app.get("/v1/coverage")
def coverage(lat: float, lon: float, radius_deg: float = 0.02):
    return core.find_coverage(lat, lon, radius_deg)


@app.get("/v1/ab-lidar-search")
def ab_lidar_search(lat: float, lon: float, radius_deg: float = 0.05, provider: str | None = None):
    return core.search_ab_lidar(lat, lon, radius_deg, provider)


@app.get("/v1/audit")
def audit_get(lat: float, lon: float, half_size_m: float = 500.0, include_geodiscover: bool = True):
    return core.audit_location(lat=lat, lon=lon, half_size_m=half_size_m, include_geodiscover=include_geodiscover)


@app.post("/v1/audit")
def audit_post(req: AuditRequest):
    try:
        return core.audit_location(
            lat=req.lat,
            lon=req.lon,
            half_size_m=req.half_size_m,
            geojson_aoi=req.geojson_aoi,
            include_geodiscover=req.include_geodiscover,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/v1/hrdem")
def hrdem(lat: float, lon: float):
    return core.hrdem_lookup(lat, lon)


@app.get("/v1/borden")
def borden(lat: float, lon: float):
    return core.borden_code(lat, lon)


@app.get("/v1/geocode")
def geocode(q: str):
    return core.geocode_query(q)


@app.get("/v1/projects-geojson")
def projects_geojson():
    return core.projects_geojson()


@app.get("/v1/presets")
def presets():
    return core.presets_catalog()


@app.get("/v1/sites")
def sites():
    return core.list_sites()


@app.get("/v1/silos")
def silos():
    return core.list_silos()


@app.get("/v1/sites/{slug}")
def site(slug: str):
    try:
        return core.get_site(slug)
    except KeyError as e:
        raise HTTPException(404, str(e))


@app.get("/v1/sites/{slug}/artifacts/{name}")
def artifact(slug: str, name: str):
    path = os.path.join(core.SITES_DIR, core.resolve_slug(slug), os.path.basename(name))
    if not os.path.exists(path):
        raise HTTPException(404, f"no artifact {name} for {slug}")
    return FileResponse(path, headers={"Cache-Control": "no-cache"})


@app.post("/v1/explore", status_code=202)
def explore(req: ExploreRequest):
    try:
        return core.explore_any_location(
            lat=req.lat,
            lon=req.lon,
            half_size_m=req.half_size_m,
            name=req.name,
            slug=req.slug,
            prefer_tier=req.prefer_tier,
            geojson_aoi=req.geojson_aoi,
            async_job=not req.sync,
        )
    except (KeyError, ValueError) as e:
        raise HTTPException(400, str(e))


@app.post("/v1/analyze", status_code=202)
def analyze(req: AnalyzeRequest):
    try:
        return core.start_analysis(
            site=req.site,
            tile_url=req.tile_url,
            half_size_m=req.half_size_m,
            lat=req.lat,
            lon=req.lon,
            prefer_tier=req.prefer_tier,
        )
    except (KeyError, ValueError) as e:
        raise HTTPException(400, str(e))


@app.get("/v1/jobs/{job_id}")
def job(job_id: str):
    try:
        return core.job_status(job_id)
    except KeyError as e:
        raise HTTPException(404, str(e))


@app.post("/v1/detect")
def detect(req: DetectRequest):
    try:
        return core.detect(req.site, req.pit_depth_m, req.min_area_m2, req.max_area_m2)
    except KeyError as e:
        raise HTTPException(404, str(e))


# ---- MCP over streamable HTTP -------------------------------------------------
try:
    import contextlib
    from .mcp_server import mcp as _mcp

    if hasattr(_mcp, "settings") and hasattr(_mcp.settings, "streamable_http_path"):
        _mcp.settings.streamable_http_path = "/"
    _mcp_app = _mcp.streamable_http_app()

    @contextlib.asynccontextmanager
    async def _lifespan(_app):
        async with _mcp.session_manager.run():
            yield

    app.router.lifespan_context = _lifespan
    app.mount("/mcp", _mcp_app)
except Exception:  # pragma: no cover - optional transport
    pass

# Serve static assets & built production frontend when running standalone (e.g. Docker / single-port)
for _prefix, _dir in (
    ("/docs/images", os.path.join(core.ROOT, "docs", "images")),
    ("/pipeline", core.PIPELINE),
    ("/data", core.DATA_DIR),
):
    if os.path.isdir(_dir):
        app.mount(_prefix, StaticFiles(directory=_dir), name=_prefix.strip("/").replace("/", "_"))

_DIST_DIR = os.path.join(core.ROOT, "dist")
if os.path.isfile(os.path.join(_DIST_DIR, "index.html")):
    app.mount("/", StaticFiles(directory=_DIST_DIR, html=True), name="frontend_dist")

