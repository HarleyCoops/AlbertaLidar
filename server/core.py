"""AlbertaLidar service core — shared engine behind the REST API, Web Explorer, and MCP server.

Capabilities
------------
find_coverage(lat, lon, radius_deg)     CanElevation COPC tiles + projects (local index)
search_ab_lidar(lat, lon, ...)          all-provider Alberta coverage + GeoDiscover catalog (20)
audit_location(...)                     unified 3-tier coverage + gap distance + STAC COG verification (22)
explore_any_location(...)               universal multi-tier LiDAR/DEM acquisition, rendering & 3D export (22)
hrdem_lookup(lat, lon)                  NRCan HRDEM raster products (live ESRI REST)
borden_code(lat, lon)                   Borden minor-block encoder (07)
geocode_query(q)                        CGNDB place search + coordinate / Borden code parser
projects_geojson()                      114 Alberta LiDAR project footprints joined with density & vintage
presets_catalog()                       curated Alberta & Ghost River AOI / site presets
list_sites() / list_silos() / get_site  ranked-site DB + built silo inventory & 3D web payloads
start_analysis(...) / job_status(id)    async background silo builds (named site OR arbitrary lat/lon/AOI)
detect(slug, ...)                       re-run the multi-shape disturbance detector on a slice/DEM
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
import urllib.parse
import urllib.request
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PIPELINE = os.path.join(ROOT, "pipeline")
SITES_DIR = os.path.join(ROOT, "sites")
DATA_DIR = os.path.join(ROOT, "data")
JOBS_PATH = os.path.join(SITES_DIR, "_jobs.json")
TILES_DIR = os.path.join(SITES_DIR, "_tiles")
GHOST_AOI_DEFAULT = os.environ.get(
    "GHOST_AOI_GEOJSON",
    os.path.join(DATA_DIR, "ghost_application", "ghost_envelope.geojson"),
)

HRDEM_LAYERS = (
    "https://maps-cartes.services.geo.ca/server_serveur/rest/services/NRCan/coverage_HRDEM_en/MapServer/2/query",
    "https://maps-cartes.services.geo.ca/server_serveur/rest/services/NRCan/coverage_HRDEM_en/MapServer/3/query",
)
HRDEM_FIELDS = (
    "tile_name,project_name,provider,coord_sys,year_min,year_max,"
    "ftp_dtm,ftp_dsm,ftp_dtmHS,ftp_dtmSlo,ftp_dtmAsp,SHAPE_Area"
)

_lock = threading.Lock()
_mod_cache: dict[str, object] = {}
_projects_geojson_cache: dict | None = None


def _load_pipeline(name: str, fname: str, cached: bool = False):
    if cached and name in _mod_cache:
        return _mod_cache[name]
    spec = importlib.util.spec_from_file_location(name, os.path.join(PIPELINE, fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if cached:
        _mod_cache[name] = mod
    return mod


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


# --------------------------------------------------------------------------- coverage & audit
def find_coverage(lat: float, lon: float, radius_deg: float = 0.02) -> dict:
    finder = _load_pipeline("find_coverage", "01_find_coverage.py", cached=True)
    projects, tiles = finder.query(lat, lon, radius_deg)
    return {
        "query": {"lat": lat, "lon": lon, "radius_deg": radius_deg},
        "n_projects": int(len(projects)),
        "n_tiles": int(len(tiles)),
        "projects": sorted(projects["Project"].unique().tolist()) if len(projects) else [],
        "tiles": [{"project": r["Project"], "url": r["URL"]} for _, r in tiles.iterrows()],
    }


def search_ab_lidar(lat: float, lon: float, radius_deg: float = 0.05, provider: str | None = None) -> dict:
    mod = _load_pipeline("ab_gov_lidar_index", "20_ab_gov_lidar_index.py", cached=True)
    return mod.query_point(lat, lon, radius_deg, provider=provider)


def audit_location(
    lat: float | None = None,
    lon: float | None = None,
    half_size_m: float = 500.0,
    geojson_aoi: dict | str | None = None,
    include_geodiscover: bool = True,
) -> dict:
    uni = _load_pipeline("universal_explorer", "22_universal_explorer.py", cached=True)
    return uni.audit_coverage(
        lat=lat, lon=lon, half_size_m=half_size_m,
        geojson_aoi=geojson_aoi, include_geodiscover=include_geodiscover,
    )


def hrdem_lookup(lat: float, lon: float) -> dict:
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
            resp = client.get(url, params=params).json()
            feats += resp.get("features", [])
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
    b = _load_pipeline("borden_sites", "07_borden_sites.py", cached=True)
    code = b.borden(lat, lon)
    w, s, e, n = b.borden_bounds(code)
    return {
        "lat": lat, "lon": lon, "borden_block": code,
        "block_bounds": {"west": w, "south": s, "east": e, "north": n},
    }


def geocode_query(q: str) -> dict:
    """Resolve coordinates, Borden codes (e.g. EgPr, EePf-1), or Canadian place names."""
    q_clean = (q or "").strip()
    if not q_clean:
        return {"query": q, "results": []}

    # 1. Direct coordinate pair e.g. "51.28042, -115.14481" or "51.28042 N 115.14481 W"
    m_coord = re.match(
        r"^\s*([+-]?\d+(?:\.\d+)?)\s*°?\s*([NSns])?\s*[,\s]+\s*([+-]?\d+(?:\.\d+)?)\s*°?\s*([EWew])?\s*$",
        q_clean,
    )
    if m_coord:
        lat = float(m_coord.group(1)) * (-1 if (m_coord.group(2) or "").upper() == "S" else 1)
        lon = float(m_coord.group(3))
        if (m_coord.group(4) or "").upper() == "W" and lon > 0:
            lon = -lon
        elif lon > 40 and abs(lat) >= 40 and not m_coord.group(4):
            # Users in Alberta often type "51.2832, 115.0724" omitting the minus sign
            lon = -lon
        return {
            "query": q_clean,
            "results": [{"name": f"{lat:.5f}°, {lon:.5f}°", "kind": "coordinate", "lat": lat, "lon": lon}],
        }

    # 2. Borden code e.g. "EePf" or "DkPj-1"
    m_borden = re.match(r"^([A-Za-z][a-lA-L][A-Za-z][a-xA-X])(?:-\d+|\-\?)?$", q_clean)
    if m_borden:
        b = _load_pipeline("borden_sites", "07_borden_sites.py", cached=True)
        raw = m_borden.group(1)
        code = raw[0].upper() + raw[1].lower() + raw[2].upper() + raw[3].lower()
        try:
            w, s, e, n = b.borden_bounds(code)
            return {
                "query": q_clean,
                "results": [{
                    "name": f"Borden Block {code}",
                    "kind": "borden_block",
                    "lat": round((s + n) / 2, 5),
                    "lon": round((w + e) / 2, 5),
                    "bbox": [w, s, e, n],
                }],
            }
        except Exception:
            pass

    results = []
    # 3. Match documented sites first
    ql = q_clean.lower()
    for s in list_sites():
        if ql in s["site"].lower() or ql in (s.get("borden") or "").lower():
            results.append({
                "name": s["site"],
                "kind": f"documented site ({s.get('borden')})",
                "lat": s["lat"],
                "lon": s["lon"],
                "slug": s["slug"],
            })

    # 4. NRCan Canadian Geographical Names Data Base (CGNDB) — prioritize Alberta (province=48) then Canada
    for prov_param in ("&province=48", ""):
        try:
            url = f"https://geogratis.gc.ca/services/geoname/en/geonames.json?q={urllib.parse.quote(q_clean)}{prov_param}&num=8"
            with urllib.request.urlopen(url, timeout=10) as r:
                items = json.loads(r.read()).get("items", [])
            for it in items:
                lat_v, lon_v = it.get("latitude"), it.get("longitude")
                if lat_v is None or lon_v is None:
                    continue
                prov = (it.get("province") or {}).get("code", "")
                cat = (it.get("concise") or {}).get("code", "place")
                results.append({
                    "name": f"{it.get('name')} ({prov})" if prov else it.get("name"),
                    "kind": cat.lower(),
                    "lat": float(lat_v),
                    "lon": float(lon_v),
                })
            if len(results) >= 6:
                break
        except Exception:
            pass

    # Deduplicate close hits
    deduped = []
    for item in results:
        if any(abs(item["lat"] - d["lat"]) < 1e-4 and abs(item["lon"] - d["lon"]) < 1e-4 and item["name"] == d["name"] for d in deduped):
            continue
        deduped.append(item)
    return {"query": q_clean, "results": deduped[:10]}


def projects_geojson() -> dict:
    """Return Alberta LiDAR project footprints enriched with point density & vintage."""
    global _projects_geojson_cache
    if _projects_geojson_cache is not None:
        return _projects_geojson_cache
    import geopandas as gpd

    full_path = os.path.join(PIPELINE, "ab_all_projects_full.geojson")
    fallback_path = os.path.join(PIPELINE, "ab_projects.geojson")
    src = full_path if os.path.exists(full_path) else fallback_path
    if not os.path.exists(src):
        return {"type": "FeatureCollection", "features": []}

    dens_path = os.path.join(PIPELINE, "ab_density.json")
    dens_list = json.load(open(dens_path, encoding="utf-8")) if os.path.exists(dens_path) else []
    dens_map = {r["project"]: r for r in dens_list}

    gdf = gpd.read_file(src).to_crs("EPSG:4326")
    # Simplify geometry slightly (~120 m tolerance) so 114 polygons load instantaneously in Cesium
    gdf["geometry"] = gdf["geometry"].simplify(0.0012, preserve_topology=True)
    features = []
    for _, row in gdf.iterrows():
        if row.geometry is None or row.geometry.is_empty:
            continue
        proj_name = row.get("Project", "Unknown")
        drec = dens_map.get(proj_name, {})
        features.append({
            "type": "Feature",
            "properties": {
                "project": proj_name,
                "provider": row.get("Provider", drec.get("provider", "NRCan")),
                "density": drec.get("density"),
                "year": drec.get("year"),
                "tiles": drec.get("tiles_in_bbox"),
            },
            "geometry": row.geometry.__geo_interface__,
        })
    _projects_geojson_cache = {"type": "FeatureCollection", "features": features}
    return _projects_geojson_cache


def presets_catalog() -> list[dict]:
    """Curated quick-jump locations & AOIs (including GhostApplication if present on disk)."""
    presets = []
    ghost_geojson = None
    if os.path.exists(GHOST_AOI_DEFAULT):
        try:
            with open(GHOST_AOI_DEFAULT, encoding="utf-8") as f:
                ghost_geojson = json.load(f)
        except Exception:
            pass
    ghost_silo_geojson = os.path.join(DATA_DIR, "ghost_application", "ghost_envelope.geojson")
    if ghost_geojson is None and os.path.exists(ghost_silo_geojson):
        try:
            with open(ghost_silo_geojson, encoding="utf-8") as f:
                ghost_geojson = json.load(f)
        except Exception:
            pass

    presets.extend([
        {
            "id": "ghost_envelope",
            "name": "Ghost River PLUZ Study Envelope (148.45 km²)",
            "subtitle": "Eastern Slopes Foothills study area — Twps 26–27 Rges 7–9 W5M",
            "lat": 51.28322,
            "lon": -115.07237,
            "half_size_m": 6000,
            "slug": "ghost_envelope_overview",
            "geojson": ghost_geojson,
        },
        {
            "id": "ghost_crossing",
            "name": "Ghost River Crossing",
            "subtitle": "Ghost PLUZ crossing & valley benches (western GhostApplication)",
            "lat": 51.28042,
            "lon": -115.14481,
            "half_size_m": 1500,
            "slug": "ghost_river_crossing",
        },
        {
            "id": "devils_gap",
            "name": "Devils Gap — Ghost Escarpment",
            "subtitle": "Mountain-front gateway at western edge of Ghost envelope",
            "lat": 51.27036,
            "lon": -115.17874,
            "half_size_m": 1800,
            "slug": "ghost_devils_gap",
        },
        {
            "id": "ghost_lidar_edge",
            "name": "Ghost East — Nearest COPC LiDAR (3.94 km E)",
            "subtitle": "Upper Bow River 2015 COPC (7.3 pts/m², pc_082O07SW13NW) just east of Ghost AOI",
            "lat": 51.28646,
            "lon": -114.86721,
            "half_size_m": 400,
            "slug": "ghost_nearest_lidar_edge",
        },
        {
            "id": "ghost_dam_cpr_lidar",
            "name": "Ghost Dam (1929) & 1883 CPR Grade (COPC)",
            "subtitle": "Monumental human earthworks & drowned Ghost confluence in sub-metre LiDAR",
            "lat": 51.2195,
            "lon": -114.7075,
            "half_size_m": 650,
            "slug": "ghost_dam_cpr_lidar",
        },
        {
            "id": "ghost_bridge_canyon_lidar",
            "name": "Lower Ghost Gorge & Flighted Terraces (COPC)",
            "subtitle": "Incised bedrock canyon, post-glacial terraces & historic ford switchbacks",
            "lat": 51.2165,
            "lon": -114.7485,
            "half_size_m": 600,
            "slug": "ghost_bridge_canyon_lidar",
        },
        {
            "id": "old_bow_fort_f1",
            "name": "Old Bow Fort (F1 Candidate)",
            "subtitle": "Upper Bow River 2015 COPC (16 pts/m²) — 12.7 m from Nesbitt pin",
            "lat": 51.143114,
            "lon": -114.994567,
            "half_size_m": 300,
            "slug": "old_bow_fort",
        },
        {
            "id": "fort_george",
            "name": "Fort George & Buckingham House (1792)",
            "subtitle": "Frog Lake 2024 COPC (21.2 pts/m²) — confirmed cellar rows",
            "lat": 53.8667,
            "lon": -110.7667,
            "half_size_m": 300,
            "slug": "fort_george_nwc_1792",
        },
        {
            "id": "paskapoo_slopes",
            "name": "Paskapoo Slopes (Calgary West 2020)",
            "subtitle": "106.6 pts/m² — highest-density public LiDAR in Alberta",
            "lat": 51.0700,
            "lon": -114.2000,
            "half_size_m": 300,
            "slug": "paskapoo_slopes_calgary",
        },
        {
            "id": "cluny_village",
            "name": "Cluny Fortified Village (EePf-1)",
            "subtitle": "Siksika 2017 multi-tile Bow flat & historic crossing trail fan",
            "lat": 50.77425,
            "lon": -112.83845,
            "half_size_m": 350,
            "slug": "cluny_fortified_village",
        },
    ])
    return presets


# --------------------------------------------------------------------------- sites & silos
def list_sites() -> list[dict]:
    with open(os.path.join(DATA_DIR, "sites_ranked.json"), encoding="utf-8") as f:
        sites = json.load(f)
    for s in sites:
        s["slug"] = slugify(s["site"])
        s["has_silo"] = os.path.isdir(os.path.join(SITES_DIR, s["slug"]))
    return sites


def list_silos() -> list[dict]:
    """List every built silo in sites/ (both ranked archaeological sites and custom explored locations)."""
    if not os.path.isdir(SITES_DIR):
        return []
    out = []
    for name in sorted(os.listdir(SITES_DIR)):
        if name.startswith("_"):
            continue
        d = os.path.join(SITES_DIR, name)
        meta_path = os.path.join(d, "silo.json")
        if not os.path.isdir(d) or not os.path.exists(meta_path):
            continue
        try:
            with open(meta_path, encoding="utf-8") as f:
                meta = json.load(f)
            arts = [
                fn for fn in sorted(os.listdir(d))
                if fn.endswith((".png", ".json", ".ply", ".npz", ".tif")) and fn != "silo.json"
            ]
            out.append({"slug": name, "silo": meta, "artifacts": arts})
        except Exception:
            continue
    return out


def resolve_slug(site: str) -> str:
    s = slugify(site)
    if os.path.isdir(os.path.join(SITES_DIR, s)):
        return s
    if os.path.isdir(SITES_DIR):
        dirs = [
            d for d in os.listdir(SITES_DIR)
            if os.path.isdir(os.path.join(SITES_DIR, d)) and not d.startswith("_")
        ]
        for d in dirs:
            if s in d or d in s:
                return d
    for rec in list_sites():
        if s in rec["slug"] or rec["slug"] in s:
            return rec["slug"]
    return s


def get_site(slug: str) -> dict:
    slug = resolve_slug(slug)
    d = os.path.join(SITES_DIR, slug)
    if not os.path.isdir(d):
        raise KeyError(f"no silo for '{slug}' — run an analysis first")
    meta_path = os.path.join(d, "silo.json")
    meta = json.load(open(meta_path, encoding="utf-8")) if os.path.exists(meta_path) else {}
    arts = [
        f for f in sorted(os.listdir(d))
        if f.endswith((".png", ".json", ".ply", ".npz", ".tif")) and f != "silo.json"
    ]
    dets_path = os.path.join(d, "detections.json")
    dets = json.load(open(dets_path, encoding="utf-8")) if os.path.exists(dets_path) else []
    return {
        "slug": slug,
        "silo": meta,
        "artifacts": arts,
        "detections": dets,
    }


# --------------------------------------------------------------------------- jobs & universal explore
def _jobs() -> dict:
    if os.path.exists(JOBS_PATH):
        with open(JOBS_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {}


def _save_jobs(jobs: dict) -> None:
    os.makedirs(SITES_DIR, exist_ok=True)
    with _lock, open(JOBS_PATH, "w", encoding="utf-8") as f:
        json.dump(jobs, f, indent=1)


def _update(job_id: str, **kv) -> None:
    jobs = _jobs()
    jobs.setdefault(job_id, {}).update(kv)
    _save_jobs(jobs)


STAGES = ["slice", "ply", "splat", "dtm", "oblique", "detect"]
EXPLORE_STAGES = ["audit", "acquire", "render", "3d_and_ply", "detect"]


def _run_legacy_job(job_id: str, slug: str, tile_path: str, half: float) -> None:
    for stage in STAGES:
        _update(job_id, stage=stage, updated=time.time())
        r = subprocess.run(
            [sys.executable, os.path.join(PIPELINE, "09_build_silo.py"), slug, tile_path, str(half), stage],
            capture_output=True, text=True, cwd=PIPELINE,
        )
        if r.returncode != 0:
            _update(job_id, status="failed", stage=stage, error=(r.stderr or r.stdout)[-2000:], updated=time.time())
            return
    _update(job_id, status="done", stage=None, updated=time.time(), result=get_site(slug))


def _run_universal_job(
    job_id: str,
    lat: float,
    lon: float,
    half_size_m: float,
    name: str | None,
    slug: str,
    prefer_tier: str,
    geojson_aoi: dict | str | None,
) -> None:
    try:
        uni = _load_pipeline("universal_explorer", "22_universal_explorer.py", cached=True)
        uni.explore_location(
            lat=lat,
            lon=lon,
            half_size_m=half_size_m,
            name=name,
            slug=slug,
            prefer_tier=prefer_tier,
            geojson_aoi=geojson_aoi,
            progress_cb=lambda st: _update(job_id, stage=st, updated=time.time()),
        )
        _update(job_id, status="done", stage=None, updated=time.time(), result=get_site(slug))
    except Exception as exc:
        _update(job_id, status="failed", error=str(exc)[-2000:], updated=time.time())


def explore_any_location(
    lat: float,
    lon: float,
    half_size_m: float = 500.0,
    name: str | None = None,
    slug: str | None = None,
    prefer_tier: str = "auto",
    geojson_aoi: dict | str | None = None,
    async_job: bool = True,
) -> dict:
    """Explore and render ANY coordinate or GeoJSON AOI in Alberta/Canada."""
    resolved_slug = slugify(slug or (name if name else f"loc_{lat:.4f}_{lon:.4f}"))
    if not async_job:
        uni = _load_pipeline("universal_explorer", "22_universal_explorer.py", cached=True)
        uni.explore_location(
            lat=lat, lon=lon, half_size_m=half_size_m,
            name=name, slug=resolved_slug, prefer_tier=prefer_tier, geojson_aoi=geojson_aoi,
        )
        return {"status": "done", "site": resolved_slug, "result": get_site(resolved_slug)}

    job_id = uuid.uuid4().hex[:12]
    _update(
        job_id,
        status="running",
        site=resolved_slug,
        lat=lat,
        lon=lon,
        half_size_m=half_size_m,
        prefer_tier=prefer_tier,
        stage="queued",
        started=time.time(),
    )
    threading.Thread(
        target=_run_universal_job,
        args=(job_id, lat, lon, half_size_m, name, resolved_slug, prefer_tier, geojson_aoi),
        daemon=True,
    ).start()
    return {
        "job_id": job_id,
        "site": resolved_slug,
        "status": "running",
        "stages": EXPLORE_STAGES,
        "poll": f"/v1/jobs/{job_id}",
    }


def start_analysis(
    site: str | None = None,
    tile_url: str | None = None,
    half_size_m: float = 250.0,
    lat: float | None = None,
    lon: float | None = None,
    prefer_tier: str = "auto",
) -> dict:
    """Start a silo build for either a named site in sites_ranked.json OR arbitrary (lat, lon)."""
    if lat is not None and lon is not None:
        return explore_any_location(
            lat=lat, lon=lon, half_size_m=half_size_m, name=site, prefer_tier=prefer_tier, async_job=True
        )
    if not site:
        raise ValueError("Provide either 'site' or ('lat', 'lon')")
    sites = {slugify(s["site"]): s for s in list_sites()}
    slug = next((k for k in sites if slugify(site) in k or k in slugify(site)), None)
    if slug is None:
        raise KeyError(f"no site matching '{site}' in sites_ranked.json (pass lat/lon for arbitrary locations)")
    rec = sites[slug]
    # Use universal HTTP Range explorer when no local tile override is forced — works even on gap sites!
    if not tile_url:
        return explore_any_location(
            lat=rec["lat"], lon=rec["lon"], half_size_m=half_size_m,
            name=rec["site"], slug=slug, prefer_tier=prefer_tier, async_job=True,
        )
    os.makedirs(TILES_DIR, exist_ok=True)
    tile_path = os.path.join(TILES_DIR, os.path.basename(tile_url))
    if not os.path.exists(tile_path):
        urllib.request.urlretrieve(tile_url, tile_path)
    job_id = uuid.uuid4().hex[:12]
    _update(job_id, status="running", site=slug, tile=os.path.basename(tile_url),
            half_size_m=half_size_m, stage="queued", started=time.time())
    threading.Thread(target=_run_legacy_job, args=(job_id, slug, tile_path, half_size_m), daemon=True).start()
    return {"job_id": job_id, "site": slug, "status": "running", "stages": STAGES, "poll": f"/v1/jobs/{job_id}"}


def job_status(job_id: str) -> dict:
    jobs = _jobs()
    if job_id not in jobs:
        raise KeyError(f"unknown job '{job_id}'")
    return {"job_id": job_id, **jobs[job_id]}


# --------------------------------------------------------------------------- detector
def detect(site: str, pit_depth_m: float = 0.12, min_area_m2: float = 0.8, max_area_m2: float = 40.0) -> dict:
    slug = resolve_slug(site)
    d = os.path.join(SITES_DIR, slug)
    npz = os.path.join(d, "slice.npz")
    tif = os.path.join(d, "dem.tif")
    det = _load_pipeline("disturbance", "06_disturbance_detector.py")
    if os.path.exists(npz):
        det.PIT_DEPTH = pit_depth_m
        det.AREA = (min_area_m2, max_area_m2)
        hits = det.detect(npz)
    elif os.path.exists(tif):
        import rasterio
        with rasterio.open(tif) as src:
            dem = src.read(1)[::-1].astype(float)
            res = abs(float(src.res[0]))
            e0, n0 = float(src.bounds.left), float(src.bounds.bottom)
        hits = det.detect_from_dem(dem, res, origin=(e0, n0), pit_depth=pit_depth_m, area_range=(min_area_m2, max_area_m2))
    else:
        raise KeyError(f"no slice.npz or dem.tif for '{slug}' — run an analysis first")
    return {
        "site": slug,
        "params": {"pit_depth_m": pit_depth_m, "area_m2": [min_area_m2, max_area_m2]},
        "n_detections": len(hits),
        "detections": hits[:100],
    }
