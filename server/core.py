"""AlbertaLidar service core — the engine behind both the REST API and the MCP server.

Every capability of the repository's pipeline is exposed here as a plain
Python function with JSON-serializable inputs/outputs, so the FastAPI app
(`server/app.py`) and the MCP server (`server/mcp_server.py`) are thin
transport shells over one implementation.

Capabilities
------------
find_coverage(lat, lon, radius_deg)   CanElevation COPC tiles + projects (local index)
search_ab_lidar(lat, lon, ...)        all-provider Alberta coverage + GeoDiscover catalog (20)
hrdem_lookup(lat, lon)                NRCan HRDEM raster products (live ESRI REST)
borden_code(lat, lon)                 Borden minor-block encoder (07)
list_sites() / get_site(slug)         ranked-site DB + per-site silo artifacts
start_analysis(...) / job_status(id)  full silo build (09) as a background job
detect(slug, ...)                     re-run the disturbance detector on a slice

Design notes
------------
* Heavy pipeline modules (geopandas, laspy) are imported lazily inside the
  functions that need them, so `--help`, health checks, and metadata routes
  stay fast even on cold start.
* Analysis jobs shell out to `pipeline/09_build_silo.py` one stage at a time
  (the stages are independently restartable by design) and stream progress
  into an on-disk job ledger at `sites/_jobs.json`, so job state survives a
  server restart.
* All UTM handling is delegated to the pipeline modules; the API surface
  speaks WGS84 lat/lon only.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import threading
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PIPELINE = os.path.join(ROOT, "pipeline")
SITES_DIR = os.path.join(ROOT, "sites")
DATA_DIR = os.path.join(ROOT, "data")
JOBS_PATH = os.path.join(SITES_DIR, "_jobs.json")
TILES_DIR = os.path.join(SITES_DIR, "_tiles")

HRDEM_LAYERS = (  # Layer 2 = even UTM zones, layer 3 = odd (see services/lidarService.ts)
    "https://maps-cartes.services.geo.ca/server_serveur/rest/services/NRCan/coverage_HRDEM_en/MapServer/2/query",
    "https://maps-cartes.services.geo.ca/server_serveur/rest/services/NRCan/coverage_HRDEM_en/MapServer/3/query",
)
HRDEM_FIELDS = ("tile_name,project_name,provider,coord_sys,year_min,year_max,"
                "ftp_dtm,ftp_dsm,ftp_dtmHS,ftp_dtmSlo,ftp_dtmAsp,SHAPE_Area")

_lock = threading.Lock()


def _load_pipeline(name: str, fname: str):
    spec = importlib.util.spec_from_file_location(name, os.path.join(PIPELINE, fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


# --------------------------------------------------------------------------- coverage
def find_coverage(lat: float, lon: float, radius_deg: float = 0.02) -> dict:
    """CanElevation LiDAR point-cloud coverage for a WGS84 point.

    Reads NRCan's official tile/project shapefile indexes (downloaded and
    cached by pipeline/01_find_coverage.py on first use) and returns every
    COPC LAZ tile whose footprint intersects the +/- radius_deg box.
    """
    finder = _load_pipeline("find_coverage", "01_find_coverage.py")
    projects, tiles = finder.query(lat, lon, radius_deg)
    return {
        "query": {"lat": lat, "lon": lon, "radius_deg": radius_deg},
        "n_projects": int(len(projects)),
        "n_tiles": int(len(tiles)),
        "projects": sorted(projects["Project"].unique().tolist()) if len(projects) else [],
        "tiles": [
            {"project": r["Project"], "url": r["URL"]}
            for _, r in tiles.iterrows()
        ],
    }


def search_ab_lidar(lat: float, lon: float, radius_deg: float = 0.05, provider: str | None = None) -> dict:
    """Global Alberta LiDAR search: CanElevation coverage + GeoDiscover Alberta catalog.

    Unlike find_coverage, this checks true polygon containment (not bbox
    overlap — a project's bounding box can span a real gap in its own tile
    mosaic) and searches every provider touching Alberta by default, since
    the index's Provider tag records who *submitted* a flight, not who
    commissioned it — Calgary's own 2020 city-wide survey is tagged NRCAN.
    Pass provider="AB" to restrict to Alberta-government-submitted flights
    only. Also queries GeoDiscover Alberta's live catalog for the same area.
    """
    mod = _load_pipeline("ab_gov_lidar_index", "20_ab_gov_lidar_index.py")
    return mod.query_point(lat, lon, radius_deg, provider=provider)


def hrdem_lookup(lat: float, lon: float) -> dict:
    """HRDEM raster products (DTM/DSM/hillshade/slope/aspect) at a point.

    Live port of the finder app's services/lidarService.ts: queries NRCan's
    ESRI REST coverage layers for even and odd UTM zones and dedupes on the
    DTM download URL.
    """
    import httpx

    params = {
        "geometry": f"{lon},{lat}",
        "geometryType": "esriGeometryPoint",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": HRDEM_FIELDS,
        "returnGeometry": "false",
        "f": "json",
    }
    feats = []
    with httpx.Client(timeout=20) as client:
        for url in HRDEM_LAYERS:
            feats += client.get(url, params=params).json().get("features", [])
    tiles, seen = [], set()
    for f in feats:
        a = f["attributes"]
        if a.get("ftp_dtm") in seen:
            continue
        seen.add(a.get("ftp_dtm"))
        m = re.match(r"^(\d+m)", a.get("tile_name") or "")
        tiles.append({
            "tile_name": a.get("tile_name"),
            "project": a.get("project_name"),
            "provider": a.get("provider", "NRCan"),
            "coord_sys": a.get("coord_sys"),
            "years": [a.get("year_min"), a.get("year_max")],
            "resolution": m.group(1) if m else "unknown",
            "dtm": a.get("ftp_dtm"),
            "dsm": a.get("ftp_dsm"),
            "hillshade": a.get("ftp_dtmHS"),
            "slope": a.get("ftp_dtmSlo"),
            "aspect": a.get("ftp_dtmAsp"),
            "area_km2": round((a.get("SHAPE_Area") or 0) / 1e6, 2),
        })
    return {"query": {"lat": lat, "lon": lon}, "found": bool(tiles), "tiles": tiles}


def borden_code(lat: float, lon: float) -> dict:
    """Borden minor-block code + block bounds for a point (pipeline 07)."""
    b = _load_pipeline("borden_sites", "07_borden_sites.py")
    code = b.borden(lat, lon)
    w, s, e, n = b.borden_bounds(code)
    return {"lat": lat, "lon": lon, "borden_block": code,
            "block_bounds": {"west": w, "south": s, "east": e, "north": n}}


# --------------------------------------------------------------------------- sites
def list_sites() -> list[dict]:
    """The ranked documented-site database (data/sites_ranked.json)."""
    with open(os.path.join(DATA_DIR, "sites_ranked.json")) as f:
        sites = json.load(f)
    for s in sites:
        s["slug"] = slugify(s["site"])
        s["has_silo"] = os.path.isdir(os.path.join(SITES_DIR, s["slug"]))
    return sites


def resolve_slug(site: str) -> str:
    """Fuzzy-match a site name against built silos and the site DB.
    'cluny' -> 'cluny_fortified_village'."""
    s = slugify(site)
    if os.path.isdir(os.path.join(SITES_DIR, s)):
        return s
    dirs = [d for d in os.listdir(SITES_DIR)
            if os.path.isdir(os.path.join(SITES_DIR, d)) and not d.startswith("_")]
    for d in dirs:
        if s in d or d in s:
            return d
    for rec in list_sites():
        if s in rec["slug"] or rec["slug"] in s:
            return rec["slug"]
    return s


def get_site(slug: str) -> dict:
    """Silo metadata + artifact inventory for one analyzed site."""
    slug = resolve_slug(slug)
    d = os.path.join(SITES_DIR, slug)
    if not os.path.isdir(d):
        raise KeyError(f"no silo for '{slug}' — run an analysis first")
    meta_path = os.path.join(d, "silo.json")
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
    arts = [f for f in sorted(os.listdir(d))
            if f.endswith((".png", ".json", ".ply", ".npz")) and f != "silo.json"]
    dets = os.path.join(d, "detections.json")
    return {
        "slug": slug,
        "silo": meta,
        "artifacts": arts,
        "detections": json.load(open(dets)) if os.path.exists(dets) else [],
    }


# --------------------------------------------------------------------------- jobs
def _jobs() -> dict:
    if os.path.exists(JOBS_PATH):
        with open(JOBS_PATH) as f:
            return json.load(f)
    return {}


def _save_jobs(jobs: dict) -> None:
    os.makedirs(SITES_DIR, exist_ok=True)
    with _lock, open(JOBS_PATH, "w") as f:
        json.dump(jobs, f, indent=1)


def _update(job_id: str, **kv) -> None:
    jobs = _jobs()
    jobs.setdefault(job_id, {}).update(kv)
    _save_jobs(jobs)


STAGES = ["slice", "ply", "splat", "dtm", "oblique", "detect"]


def _run_job(job_id: str, slug: str, tile_path: str, half: float) -> None:
    for stage in STAGES:
        _update(job_id, stage=stage, updated=time.time())
        r = subprocess.run(
            [sys.executable, os.path.join(PIPELINE, "09_build_silo.py"),
             slug, tile_path, str(half), stage],
            capture_output=True, text=True, cwd=PIPELINE)
        if r.returncode != 0:
            _update(job_id, status="failed", stage=stage,
                    error=(r.stderr or r.stdout)[-2000:], updated=time.time())
            return
    _update(job_id, status="done", stage=None, updated=time.time(),
            result=get_site(slug))


def start_analysis(site: str, tile_url: str | None = None,
                   half_size_m: float = 250.0) -> dict:
    """Kick off a full silo build (slice -> visuals -> detector) for a site.

    `site` must match an entry in data/sites_ranked.json (fuzzy slug match).
    The COPC tile is taken from `tile_url` or the site record, downloaded
    into sites/_tiles/ if missing, and the six pipeline stages run in a
    background thread. Poll `job_status(job_id)` for progress.
    """
    sites = {slugify(s["site"]): s for s in list_sites()}
    slug = next((k for k in sites if slugify(site) in k or k in slugify(site)), None)
    if slug is None:
        raise KeyError(f"no site matching '{site}' in sites_ranked.json")
    url = tile_url or sites[slug].get("tile_url")
    if not url:
        raise ValueError(f"site '{slug}' has no tile_url; pass one explicitly")
    os.makedirs(TILES_DIR, exist_ok=True)
    tile_path = os.path.join(TILES_DIR, os.path.basename(url))
    if not os.path.exists(tile_path):
        import urllib.request
        urllib.request.urlretrieve(url, tile_path)

    job_id = uuid.uuid4().hex[:12]
    _update(job_id, status="running", site=slug, tile=os.path.basename(url),
            half_size_m=half_size_m, stage="queued", started=time.time())
    threading.Thread(target=_run_job, args=(job_id, slug, tile_path, half_size_m),
                     daemon=True).start()
    return {"job_id": job_id, "site": slug, "status": "running",
            "stages": STAGES, "poll": f"/v1/jobs/{job_id}"}


def job_status(job_id: str) -> dict:
    jobs = _jobs()
    if job_id not in jobs:
        raise KeyError(f"unknown job '{job_id}'")
    return {"job_id": job_id, **jobs[job_id]}


# --------------------------------------------------------------------------- detector
def detect(site: str, pit_depth_m: float = 0.12,
           min_area_m2: float = 0.8, max_area_m2: float = 40.0) -> dict:
    """Re-run the field-validated disturbance detector (06) on a built slice.

    Parameters map directly onto the detector's physical thresholds, so a
    caller can retune from cellar-pit scale (defaults, Buckingham House run)
    to ring scale without touching code.
    """
    slug = resolve_slug(site)
    d = os.path.join(SITES_DIR, slug)
    npz = os.path.join(d, "slice.npz")
    if not os.path.exists(npz):
        raise KeyError(f"no slice.npz for '{slug}' — run an analysis first")
    det = _load_pipeline("disturbance", "06_disturbance_detector.py")
    det.PIT_DEPTH = pit_depth_m
    det.AREA = (min_area_m2, max_area_m2)
    hits = det.detect(npz)
    return {"site": slug, "params": {
        "pit_depth_m": pit_depth_m, "area_m2": [min_area_m2, max_area_m2]},
        "n_detections": len(hits), "detections": hits[:100]}
