"""AlbertaLidar REST API — FastAPI shell over server/core.py.

Run:
    uvicorn server.app:app --host 0.0.0.0 --port 8080
    # interactive docs at http://localhost:8080/docs (OpenAPI 3.1)

The same capabilities are exposed to AI agents over MCP:
  * stdio:            python server/mcp_server.py
  * streamable HTTP:  mounted here at /mcp when the `mcp` package is installed

Routes
------
GET  /health                      liveness + repo inventory counts
GET  /v1/coverage                 CanElevation COPC tiles at lat/lon
GET  /v1/hrdem                    HRDEM raster products at lat/lon (live NRCan)
GET  /v1/borden                   Borden minor-block encoder
GET  /v1/sites                    ranked documented-site database
GET  /v1/sites/{slug}             one site's silo metadata + detections
GET  /v1/sites/{slug}/artifacts/{name}   serve a silo artifact (PNG/JSON/PLY/NPZ)
POST /v1/analyze                  start a full silo build (background job)
GET  /v1/jobs/{job_id}            poll an analysis job
POST /v1/detect                   re-run the disturbance detector, custom params
"""
from __future__ import annotations

import os

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import core

app = FastAPI(
    title="AlbertaLidar API",
    version="1.0.0",
    description=(
        "Coverage discovery, density-ranked site records, and archaeological "
        "point-cloud analysis over Natural Resources Canada's open CanElevation "
        "and HRDEM datasets. Every route wraps the same pipeline that located "
        "the Buckingham House compound from soil disturbance alone."),
)


class AnalyzeRequest(BaseModel):
    site: str = Field(..., description="Site name or slug from /v1/sites")
    tile_url: str | None = Field(None, description="Override COPC tile URL")
    half_size_m: float = Field(250.0, gt=24, le=1000,
                               description="Half-width of the analysis window (m)")


class DetectRequest(BaseModel):
    site: str
    pit_depth_m: float = Field(0.12, gt=0.01, le=2.0)
    min_area_m2: float = Field(0.8, gt=0.05)
    max_area_m2: float = Field(40.0, gt=1.0)


@app.get("/health")
def health():
    sites = core.list_sites()
    return {"ok": True, "sites": len(sites),
            "silos": sum(s["has_silo"] for s in sites)}


@app.get("/v1/coverage")
def coverage(lat: float, lon: float, radius_deg: float = 0.02):
    return core.find_coverage(lat, lon, radius_deg)


@app.get("/v1/ab-lidar-search")
def ab_lidar_search(lat: float, lon: float, radius_deg: float = 0.05, provider: str | None = None):
    return core.search_ab_lidar(lat, lon, radius_deg, provider)


@app.get("/v1/hrdem")
def hrdem(lat: float, lon: float):
    return core.hrdem_lookup(lat, lon)


@app.get("/v1/borden")
def borden(lat: float, lon: float):
    return core.borden_code(lat, lon)


@app.get("/v1/sites")
def sites():
    return core.list_sites()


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
    return FileResponse(path)


@app.post("/v1/analyze", status_code=202)
def analyze(req: AnalyzeRequest):
    try:
        return core.start_analysis(req.site, req.tile_url, req.half_size_m)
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
# Agents (Claude, etc.) can connect to http://<host>:8080/mcp with no extra
# process. The FastMCP session manager must run inside the app lifespan, and
# the sub-app is rooted at "/" so the mounted prefix is exactly /mcp.
# Falls back silently if the `mcp` package is not installed.
try:
    import contextlib

    from .mcp_server import mcp as _mcp

    _mcp.settings.streamable_http_path = "/"
    _mcp_app = _mcp.streamable_http_app()

    @contextlib.asynccontextmanager
    async def _lifespan(_app):
        async with _mcp.session_manager.run():
            yield

    app.router.lifespan_context = _lifespan
    app.mount("/mcp", _mcp_app)
except Exception:  # pragma: no cover - optional dependency
    pass
