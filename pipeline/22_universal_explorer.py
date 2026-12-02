"""22 — Universal Alberta & Canadian LiDAR / Terrain Explorer.

Explores, audits, extracts, detects, and renders elevation & point-cloud data
for ANY coordinate or GeoJSON AOI in Alberta (and across Canada) using a
seamless three-tier open-data hierarchy:

  Tier 1 (copc_pointcloud): NRCan CanElevation COPC LAZ point clouds
      Streamed directly over HTTP Range requests via COPC octrees (multi-tile
      auto-stitching, cross-CRS safe), producing 0.15-0.5 m bare-earth DTMs,
      multi-scale Local Relief Models (LRM), multidirectional hillshades,
      oblique point splats, colored 3D PLY, and multi-shape cultural feature
      candidates (cellar pits with circularity/rectangularity, compounds, rings).

  Tier 2 (hrdem_1m): NRCan HRDEM / HRDEM-Mosaic 1m-2m Cloud-Optimized GeoTIFFs
      Window-streamed via rasterio /vsicurl/ (verified for valid non-nodata
      pixels so mosaic gaps never masquerade as coverage).

  Tier 3 (mrdem_30m): NRCan CanElevation MRDEM-30 Bare-Earth DTM + DSM COGs
      Guaranteed seamless coverage everywhere in Alberta/Canada (including
      Rockies/Foothills LiDAR gaps like western Ghost River or Emerald Lake),
      with canopy height (DSM - DTM), Esri World Imagery fusion, and derived
      creek/ridge landform analysis, clearly badged as 30 m regional terrain.

Every run emits a complete silo under sites/<slug>/:
  silo.json, dem.tif, <slug>_slice.ply, terrain_web3d.json,
  drape_lrm_hillshade.png, drape_landforms.png (margin-free EPSG:4326 globe drapes),
  dtm_annotated.png, lrm_fine.png, landform_fusion.png, oblique.png,
  detections_overlay.png, detections.json.

Usage:
  python pipeline/22_universal_explorer.py --audit 51.28042 -115.14481 1000
  python pipeline/22_universal_explorer.py --audit-aoi path/to/envelope.geojson
  python pipeline/22_universal_explorer.py 51.28042 -115.14481 800 --name "Ghost Crossing"
  python pipeline/22_universal_explorer.py 53.8667 -110.7667 300 --name "Fort George"
"""
from __future__ import annotations

import argparse
import importlib.util
import io
import json
import math
import os
import re
import struct
import sys
import time
import urllib.parse
import urllib.request
from collections import OrderedDict
from pathlib import Path

import geopandas as gpd
import laspy
import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from PIL import Image
from PIL.PngImagePlugin import PngInfo
from pyproj import CRS, Transformer
from rasterio.enums import Resampling
from rasterio.transform import from_bounds as transform_from_bounds
from rasterio.vrt import WarpedVRT
from rasterio.warp import reproject, transform_bounds
from scipy import ndimage
from shapely.geometry import Point, box as shapely_box, shape as shapely_shape
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SITES_DIR = ROOT / "sites"
TILES_CACHE_DIR = SITES_DIR / "_tiles"

NOISE_CLASSES = (7, 18)
WORK_CRS_AB = "EPSG:3400"     # NAD83 / Alberta 10-TM (Forest)
INDEX_CRS = "EPSG:4617"       # NAD83(CSRS) geographic
ZONE_EPSG = {
    7: 3154, 8: 3155, 9: 3156, 10: 3157, 11: 2955, 12: 2956,
    13: 2957, 14: 3158, 15: 3159, 16: 3160,
}

STAC_SEARCH_URL = "https://datacube.services.geo.ca/stac/api/search"
MRDEM_DTM_URL = "https://canelevation-dem.s3.ca-central-1.amazonaws.com/mrdem-30/mrdem-30-dtm.tif"
MRDEM_DSM_URL = "https://canelevation-dem.s3.ca-central-1.amazonaws.com/mrdem-30/mrdem-30-dsm.tif"
ESRI_IMAGERY_EXPORT = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export"


def _load_mod(name: str, fname: str):
    spec = importlib.util.spec_from_file_location(name, str(HERE / fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cov_mod = _load_mod("cov01", "01_find_coverage.py")
viz_mod = _load_mod("viz04", "04_stage_visuals.py")
det_mod = _load_mod("det06", "06_disturbance_detector.py")
borden_mod = _load_mod("bor07", "07_borden_sites.py")
earth_mod = _load_mod("ear08", "08_earth_links.py")
ab_mod = _load_mod("ab20", "20_ab_gov_lidar_index.py")


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def utm_epsg_for_lonlat(lon: float, lat: float) -> tuple[int, int]:
    zone = int((float(lon) + 180.0) // 6) + 1
    epsg = ZONE_EPSG.get(zone)
    if epsg is None:
        # Fallback to standard WGS84 UTM northern hemisphere
        epsg = 32600 + max(1, min(60, zone))
    return epsg, zone


def compass_cardinal(bearing_deg: float) -> str:
    dirs = ("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
            "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW")
    idx = int(round((bearing_deg % 360.0) / 22.5)) % 16
    return dirs[idx]


def bearing_between(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    x = math.sin(dl) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(x, y)) + 360.0) % 360.0


def las_header_probe(url: str, timeout: float = 12.0) -> dict:
    """Read 375-byte LAS 1.4 header via HTTP Range without downloading the tile."""
    req = urllib.request.Request(url, headers={"Range": "bytes=0-374"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        b = r.read()
    legacy = struct.unpack_from("<I", b, 107)[0]
    mx, mnx, my, mny, mz, mnz = struct.unpack_from("<6d", b, 179)
    n = struct.unpack_from("<Q", b, 247)[0] or legacy
    area_m2 = max((mx - mnx) * (my - mny), 1.0)
    m_yr = re.search(r"(20[0-2]\d|199\d)", os.path.basename(url))
    return {
        "points": int(n),
        "area_km2": round(area_m2 / 1e6, 3),
        "density_pts_m2": round(float(n / area_m2), 1),
        "z_range_m": [round(float(mnz), 2), round(float(mx), 2)],
        "year": int(m_yr.group(1)) if m_yr else None,
    }


# ---------------------------------------------------------------------------
# Block-cached HTTP Range reader for COPC LAZ streaming
# ---------------------------------------------------------------------------
class BlockCachedHttpRangeFile(io.RawIOBase):
    """Seekable HTTP Range stream with 512 KB LRU block cache for laspy CopcReader."""

    BLOCK_SIZE = 512 * 1024
    MAX_BLOCKS = 64

    def __init__(self, url: str, timeout: float = 30.0):
        self.url = url
        self.timeout = timeout
        self.pos = 0
        self._blocks: OrderedDict[int, bytes] = OrderedDict()
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=15) as r:
            self.size = int(r.headers["Content-Length"])

    def seekable(self) -> bool:
        return True

    def readable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.pos

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        if whence == io.SEEK_SET:
            self.pos = offset
        elif whence == io.SEEK_CUR:
            self.pos += offset
        elif whence == io.SEEK_END:
            self.pos = self.size + offset
        self.pos = max(0, min(self.pos, self.size))
        return self.pos

    def _fetch_span(self, start: int, end_inclusive: int) -> bytes:
        last_err = None
        for attempt in range(3):
            try:
                req = urllib.request.Request(
                    self.url, headers={"Range": f"bytes={start}-{end_inclusive}"}
                )
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return r.read()
            except Exception as exc:
                last_err = exc
                time.sleep(0.4 * (attempt + 1))
        raise last_err  # type: ignore[misc]

    def _get_block(self, block_idx: int) -> bytes:
        if block_idx in self._blocks:
            self._blocks.move_to_end(block_idx)
            return self._blocks[block_idx]
        start = block_idx * self.BLOCK_SIZE
        end = min(start + self.BLOCK_SIZE - 1, self.size - 1)
        data = self._fetch_span(start, end)
        self._blocks[block_idx] = data
        if len(self._blocks) > self.MAX_BLOCKS:
            self._blocks.popitem(last=False)
        return data

    def readinto(self, b) -> int:
        if self.pos >= self.size:
            return 0
        want = min(len(b), self.size - self.pos)
        if want <= 0:
            return 0
        # Large contiguous reads (>1 MB) bypass block fragmentation in one Range call
        if want > 2 * self.BLOCK_SIZE:
            data = self._fetch_span(self.pos, self.pos + want - 1)
            n = len(data)
            b[:n] = data
            self.pos += n
            return n
        written = 0
        while written < want and self.pos < self.size:
            bidx = self.pos // self.BLOCK_SIZE
            boff = self.pos % self.BLOCK_SIZE
            blk = self._get_block(bidx)
            avail = len(blk) - boff
            if avail <= 0:
                break
            take = min(want - written, avail)
            b[written:written + take] = blk[boff:boff + take]
            written += take
            self.pos += take
        return written


def stream_copc_tile_window(
    url: str,
    target_bounds_utm: tuple[float, float, float, float],
    target_epsg: int,
    cache_dir: Path | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Stream points inside (e0, e1, n0, n1) in EPSG:target_epsg from a COPC tile."""
    from laspy import copc

    e0, e1, n0, n1 = target_bounds_utm
    local_candidate = (cache_dir or TILES_CACHE_DIR) / os.path.basename(url)

    def _query_reader(rdr):
        tile_crs = None
        try:
            tile_crs = rdr.header.parse_crs()
        except Exception:
            tile_crs = None
        if tile_crs is None:
            m = re.search(r"UTMZ?[^0-9]?(\d{1,2})", os.path.basename(url), re.I)
            if m and int(m.group(1)) in ZONE_EPSG:
                tile_crs = CRS.from_epsg(ZONE_EPSG[int(m.group(1))])
            else:
                tile_crs = CRS.from_epsg(target_epsg)

        tgt_crs = CRS.from_epsg(target_epsg)
        same_crs = tile_crs.equals(tgt_crs)
        if same_crs:
            qe0, qn0, qe1, qn1 = e0, n0, e1, n1
        else:
            qe0, qn0, qe1, qn1 = transform_bounds(tgt_crs, tile_crs, e0, n0, e1, n1, densify_pts=9)

        # Intersect with header bounds first to skip non-overlapping tiles instantly
        h = rdr.header
        if qe1 < h.mins[0] or qe0 > h.maxs[0] or qn1 < h.mins[1] or qn0 > h.maxs[1]:
            return (
                np.empty((0, 3), dtype=np.float64),
                np.empty(0, dtype=np.uint8),
                np.empty(0, dtype=np.float32),
            )

        pts = rdr.query(copc.Bounds(mins=np.array([qe0, qn0]), maxs=np.array([qe1, qn1])))
        x = np.asarray(pts.x, dtype=np.float64)
        y = np.asarray(pts.y, dtype=np.float64)
        z = np.asarray(pts.z, dtype=np.float64)
        cls = np.asarray(pts.classification, dtype=np.uint8)
        inten = np.asarray(pts.intensity, dtype=np.float32)

        if not same_crs and len(x):
            tr = Transformer.from_crs(tile_crs, tgt_crs, always_xy=True)
            x, y = tr.transform(x, y)

        m = (x >= e0) & (x < e1) & (y >= n0) & (y < n1)
        for nc in NOISE_CLASSES:
            m &= cls != nc
        if not m.any():
            return (
                np.empty((0, 3), dtype=np.float64),
                np.empty(0, dtype=np.uint8),
                np.empty(0, dtype=np.float32),
            )
        return np.column_stack([x[m], y[m], z[m]]), cls[m], inten[m]

    if os.path.isfile(url):
        with copc.CopcReader.open(url) as rdr:
            return _query_reader(rdr)
    if local_candidate.is_file():
        with copc.CopcReader.open(str(local_candidate)) as rdr:
            return _query_reader(rdr)

    raw_stream = BlockCachedHttpRangeFile(url)
    buf = io.BufferedReader(raw_stream, buffer_size=131072)
    rdr = copc.CopcReader(buf)
    try:
        return _query_reader(rdr)
    finally:
        buf.close()


# ---------------------------------------------------------------------------
# Multi-source Coverage Audit (Point + Window OR GeoJSON Polygon AOI)
# ---------------------------------------------------------------------------
def _parse_aoi_geometry(geojson_aoi):
    """Accept GeoJSON dict (FeatureCollection, Feature, Geometry) or file path."""
    if isinstance(geojson_aoi, (str, Path)):
        p = Path(geojson_aoi)
        if p.exists():
            geojson_aoi = json.loads(p.read_text(encoding="utf-8"))
        else:
            geojson_aoi = json.loads(str(geojson_aoi))
    if not isinstance(geojson_aoi, dict):
        raise ValueError("Invalid GeoJSON AOI")
    gtype = geojson_aoi.get("type")
    if gtype == "FeatureCollection":
        geoms = [shapely_shape(f["geometry"]) for f in geojson_aoi.get("features", []) if f.get("geometry")]
        return unary_union(geoms)
    if gtype == "Feature":
        return shapely_shape(geojson_aoi["geometry"])
    return shapely_shape(geojson_aoi)


def _stac_search(collection: str, bbox_wgs84: tuple[float, float, float, float], limit: int = 12) -> list[dict]:
    params = urllib.parse.urlencode({
        "collections": collection,
        "bbox": f"{bbox_wgs84[0]:.6f},{bbox_wgs84[1]:.6f},{bbox_wgs84[2]:.6f},{bbox_wgs84[3]:.6f}",
        "limit": str(limit),
    })
    url = f"{STAC_SEARCH_URL}?{params}"
    with urllib.request.urlopen(url, timeout=18) as r:
        data = json.loads(r.read())
    return data.get("features", [])


def _probe_cog_valid_fraction(cog_url: str, bbox_wgs84: tuple[float, float, float, float]) -> dict:
    """Verify whether a COG actually contains non-nodata pixels inside bbox_wgs84."""
    with rasterio.Env(
        GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff",
        GDAL_HTTP_TIMEOUT="20",
    ):
        with rasterio.open(cog_url) as src:
            b = transform_bounds("EPSG:4326", src.crs, *bbox_wgs84, densify_pts=11)
            win = rasterio.windows.from_bounds(*b, transform=src.transform)
            win = win.intersection(rasterio.windows.Window(0, 0, src.width, src.height))
            if win.width <= 0 or win.height <= 0:
                return {"valid": False, "valid_fraction": 0.0, "resolution_m": abs(float(src.res[0]))}
            # Read a lightweight decimated overview (max 128x128) so probing takes <0.5 s
            out_h = max(1, min(128, int(round(win.height))))
            out_w = max(1, min(128, int(round(win.width))))
            arr = src.read(1, window=win, out_shape=(out_h, out_w), masked=True)
            frac = float(arr.count()) / max(int(arr.size), 1)
            res_m = abs(float(src.res[0]))
            elev_range = [round(float(arr.min()), 2), round(float(arr.max()), 2)] if arr.count() else None
            return {
                "valid": frac > 0.05,
                "valid_fraction": round(frac, 4),
                "resolution_m": round(res_m, 2),
                "crs": str(src.crs),
                "elevation_range_m": elev_range,
            }


def audit_coverage(
    lat: float | None = None,
    lon: float | None = None,
    half_size_m: float = 500.0,
    geojson_aoi: dict | str | Path | None = None,
    include_geodiscover: bool = True,
) -> dict:
    """Polygon-accurate multi-source LiDAR & terrain coverage audit for any point or AOI."""
    cov_mod.ensure_indexes()
    tiles_shp = os.path.join(cov_mod.CACHE, cov_mod.INDEXES[1], f"{cov_mod.INDEXES[1]}.shp")
    index_meta = cov_mod.local_index_info()

    aoi_geom_wgs = None
    if geojson_aoi is not None:
        aoi_geom_wgs = _parse_aoi_geometry(geojson_aoi)
        rep = aoi_geom_wgs.representative_point()
        lon = float(rep.x) if lon is None else float(lon)
        lat = float(rep.y) if lat is None else float(lat)
        wgs_bounds = tuple(float(v) for v in aoi_geom_wgs.bounds)
        epsg, zone = utm_epsg_for_lonlat(lon, lat)
        aoi_3400 = gpd.GeoSeries([aoi_geom_wgs], crs="EPSG:4326").to_crs(WORK_CRS_AB).iloc[0]
        aoi_area_km2 = round(float(aoi_3400.area) / 1e6, 3)
        target_geom_3400 = aoi_3400
    else:
        if lat is None or lon is None:
            raise ValueError("Provide (lat, lon) or geojson_aoi")
        lat, lon = float(lat), float(lon)
        epsg, zone = utm_epsg_for_lonlat(lon, lat)
        tr_to_utm = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
        ce, cn = tr_to_utm.transform(lon, lat)
        utm_box = shapely_box(ce - half_size_m, cn - half_size_m, ce + half_size_m, cn + half_size_m)
        wgs_bounds = tuple(
            float(v) for v in transform_bounds(
                f"EPSG:{epsg}", "EPSG:4326",
                ce - half_size_m, cn - half_size_m, ce + half_size_m, cn + half_size_m,
                densify_pts=11,
            )
        )
        target_geom_3400 = gpd.GeoSeries([utm_box], crs=f"EPSG:{epsg}").to_crs(WORK_CRS_AB).iloc[0]
        aoi_area_km2 = round(float((2 * half_size_m) ** 2) / 1e6, 3)

    pt_3400 = gpd.GeoSeries([Point(lon, lat)], crs="EPSG:4326").to_crs(WORK_CRS_AB).iloc[0]
    borden_code = borden_mod.borden(lat, lon)
    bw, bs, be, bn = borden_mod.borden_bounds(borden_code)

    # 1. CanElevation COPC point clouds (exact window/AOI intersection + 35 km halo for nearest tile)
    halo_deg = max(0.32, (wgs_bounds[3] - wgs_bounds[1]) * 0.5 + 0.25)
    lon_halo = halo_deg / max(0.2, math.cos(math.radians(lat)))
    search_bbox = (
        wgs_bounds[0] - lon_halo,
        wgs_bounds[1] - halo_deg,
        wgs_bounds[2] + lon_halo,
        wgs_bounds[3] + halo_deg,
    )
    nearby_tiles = gpd.read_file(tiles_shp, bbox=search_bbox)

    copc_tiles_intersecting = []
    copc_coverage_fraction = 0.0
    exact_point_hit = False
    nearest_tile_info = None

    if len(nearby_tiles):
        tiles_3400 = nearby_tiles.set_crs(INDEX_CRS, allow_override=True).to_crs(WORK_CRS_AB)
        exact_mask = tiles_3400.geometry.contains(pt_3400)
        exact_point_hit = bool(exact_mask.any())

        hit_mask = tiles_3400.geometry.intersects(target_geom_3400)
        hits_df = nearby_tiles.loc[hit_mask].copy()
        hits_3400 = tiles_3400.loc[hit_mask]

        if len(hits_df):
            inter_union = unary_union(hits_3400.geometry.tolist()).intersection(target_geom_3400)
            copc_coverage_fraction = round(
                min(1.0, float(inter_union.area) / max(float(target_geom_3400.area), 1.0)), 4
            )
            # Probe LAS header on up to 4 representative tiles so audit stays <1.5 s
            probed_by_proj: dict[str, dict] = {}
            for _, row in hits_df.iterrows():
                proj = row["Project"]
                if proj not in probed_by_proj and len(probed_by_proj) < 6:
                    try:
                        probed_by_proj[proj] = las_header_probe(row["URL"])
                    except Exception:
                        probed_by_proj[proj] = {}
                pinfo = probed_by_proj.get(proj, {})
                copc_tiles_intersecting.append({
                    "tile": row.get("Tile_name", os.path.basename(row["URL"])),
                    "project": proj,
                    "provider": row.get("Provider", "NRCan"),
                    "url": row["URL"],
                    "density_pts_m2": pinfo.get("density_pts_m2"),
                    "year": pinfo.get("year"),
                })

        if copc_coverage_fraction < 0.999:
            dists = tiles_3400.geometry.distance(target_geom_3400 if copc_coverage_fraction == 0 else pt_3400)
            n_idx = dists.idxmin()
            nrow = nearby_tiles.loc[n_idx]
            ngeom_wgs = gpd.GeoSeries([tiles_3400.loc[n_idx].geometry.centroid], crs=WORK_CRS_AB).to_crs("EPSG:4326").iloc[0]
            brg = bearing_between(lat, lon, float(ngeom_wgs.y), float(ngeom_wgs.x))
            pinfo = {}
            try:
                pinfo = las_header_probe(nrow["URL"])
            except Exception:
                pass
            nearest_tile_info = {
                "tile": nrow.get("Tile_name", os.path.basename(nrow["URL"])),
                "project": nrow["Project"],
                "provider": nrow.get("Provider", "NRCan"),
                "url": nrow["URL"],
                "distance_m": round(float(dists.loc[n_idx]), 1),
                "distance_km": round(float(dists.loc[n_idx]) / 1000.0, 2),
                "bearing_deg": round(brg, 1),
                "direction": compass_cardinal(brg),
                "centroid_lat": round(float(ngeom_wgs.y), 5),
                "centroid_lon": round(float(ngeom_wgs.x), 5),
                "density_pts_m2": pinfo.get("density_pts_m2"),
                "year": pinfo.get("year"),
            }

    # 2. NRCan HRDEM 1m-2m STAC COG check (verified pixel validity!)
    hrdem_assets = []
    for col in ("hrdem-lidar", "hrdem-mosaic-1m"):
        try:
            feats = _stac_search(col, wgs_bounds, limit=6)
            for feat in feats[:3]:
                dtm_asset = (feat.get("assets") or {}).get("dtm") or {}
                dsm_asset = (feat.get("assets") or {}).get("dsm") or {}
                href = dtm_asset.get("href")
                if not href:
                    continue
                probe = _probe_cog_valid_fraction(href, wgs_bounds)
                if probe["valid"]:
                    hrdem_assets.append({
                        "collection": col,
                        "id": feat.get("id"),
                        "dtm_url": href,
                        "dsm_url": dsm_asset.get("href"),
                        **probe,
                    })
            if hrdem_assets:
                break
        except Exception:
            pass

    # 3. GeoDiscover Alberta OpenSearch (optional live catalog metadata)
    geodiscover_hits, geodiscover_total = [], 0
    if include_geodiscover:
        try:
            geodiscover_hits, geodiscover_total = ab_mod.geodiscover_search(bbox=wgs_bounds, max_results=10)
        except Exception:
            pass

    # Determine recommended data tier
    if copc_tiles_intersecting:
        recommended_tier = "copc_pointcloud"
        verdict = "COVERED_POINTCLOUD" if copc_coverage_fraction >= 0.85 else "PARTIAL_POINTCLOUD"
    elif hrdem_assets:
        recommended_tier = "hrdem_1m"
        verdict = "COVERED_HRDEM_RASTER"
    else:
        recommended_tier = "mrdem_30m"
        verdict = "LIDAR_GAP_REGIONAL_DEM"

    return {
        "center": {"lat": round(lat, 6), "lon": round(lon, 6)},
        "utm": {"epsg": epsg, "zone": zone},
        "wgs84_bounds": [round(v, 6) for v in wgs_bounds],
        "area_km2": aoi_area_km2,
        "borden": {
            "code": borden_code,
            "bounds": {"west": round(bw, 5), "south": round(bs, 5), "east": round(be, 5), "north": round(bn, 5)},
        },
        "verdict": verdict,
        "recommended_tier": recommended_tier,
        "canelevation_copc": {
            "exact_point_covered": exact_point_hit,
            "window_coverage_fraction": copc_coverage_fraction,
            "tile_count": len(copc_tiles_intersecting),
            "projects": sorted({t["project"] for t in copc_tiles_intersecting}),
            "max_density_pts_m2": max(
                (t["density_pts_m2"] for t in copc_tiles_intersecting if t.get("density_pts_m2") is not None),
                default=None,
            ),
            "tiles": copc_tiles_intersecting[:24],
            "nearest_tile": nearest_tile_info,
            "index_last_modified": (index_meta.get("Index_LiDARtiles_tuileslidar") or {}).get("last_modified"),
        },
        "hrdem_cog": {
            "available": bool(hrdem_assets),
            "assets": hrdem_assets,
        },
        "mrdem_30m_fallback": {
            "available": True,
            "dtm_url": MRDEM_DTM_URL,
            "dsm_url": MRDEM_DSM_URL,
            "resolution_m": 30.0,
        },
        "geodiscover_alberta": {
            "total": geodiscover_total,
            "records": geodiscover_hits[:8],
        },
        "google_earth_url": earth_mod.earth_url(lat, lon, eye_m=max(800.0, half_size_m * 2.4)),
    }


# ---------------------------------------------------------------------------
# Raster & Point-Cloud Acquisition + Rendering
# ---------------------------------------------------------------------------
def _warp_cog_to_utm_grid(
    cog_url: str,
    bounds_utm: tuple[float, float, float, float],
    epsg: int,
    res_m: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Stream a COG window and warp cleanly onto a regular UTM grid."""
    e0, e1, n0, n1 = bounds_utm
    width = max(16, int(round((e1 - e0) / res_m)))
    height = max(16, int(round((n1 - n0) / res_m)))
    dst_transform = transform_from_bounds(e0, n0, e1, n1, width, height)
    dst_crs = CRS.from_epsg(epsg)

    with rasterio.Env(
        GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif,.tiff",
        GDAL_HTTP_TIMEOUT="45",
    ):
        with rasterio.open(cog_url) as src:
            with WarpedVRT(
                src,
                crs=dst_crs,
                transform=dst_transform,
                width=width,
                height=height,
                resampling=Resampling.bilinear,
            ) as vrt:
                arr = vrt.read(1, masked=True)
                valid = ~np.ma.getmaskarray(arr)
                data = arr.filled(np.nan).astype(np.float32)

    bad = ~np.isfinite(data)
    if bad.any() and not bad.all():
        ind = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True)
        data = data[tuple(ind)]
    elif bad.all():
        raise RuntimeError(f"COG {cog_url} returned 100% nodata for window")
    # Flip vertically so row 0 = south (origin='lower', matching 04/09 convention)
    return data[::-1].copy(), valid[::-1].copy()


def _fetch_esri_imagery(bounds_utm: tuple[float, float, float, float], epsg: int, max_px: int = 1200) -> np.ndarray | None:
    """Fetch Esri World Imagery ortho-photo aligned to bounds_utm (row 0 = south)."""
    e0, e1, n0, n1 = bounds_utm
    w_m, h_m = e1 - e0, n1 - n0
    if w_m >= h_m:
        px_w = max_px
        px_h = max(64, int(round(max_px * h_m / max(w_m, 1.0))))
    else:
        px_h = max_px
        px_w = max(64, int(round(max_px * w_m / max(h_m, 1.0))))
    params = urllib.parse.urlencode({
        "bbox": f"{e0},{n0},{e1},{n1}",
        "bboxSR": str(epsg),
        "imageSR": str(epsg),
        "size": f"{px_w},{px_h}",
        "format": "jpg",
        "f": "image",
    })
    try:
        req = urllib.request.Request(f"{ESRI_IMAGERY_EXPORT}?{params}")
        with urllib.request.urlopen(req, timeout=18) as r:
            im = Image.open(io.BytesIO(r.read())).convert("RGB")
            return np.asarray(im, dtype=np.float32)[::-1] / 255.0
    except Exception:
        return None


def _write_ply(path: Path, pts: np.ndarray, rgb: np.ndarray) -> None:
    n = len(pts)
    hdr = (
        b"ply\nformat binary_little_endian 1.0\n"
        + f"element vertex {n}\n".encode()
        + b"property float x\nproperty float y\nproperty float z\n"
        + b"property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n"
    )
    rec = np.zeros(
        n,
        dtype=[("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("r", "u1"), ("g", "u1"), ("b", "u1")],
    )
    rec["x"], rec["y"], rec["z"] = pts[:, 0], pts[:, 1], pts[:, 2]
    rec["r"], rec["g"], rec["b"] = rgb[:, 0], rgb[:, 1], rgb[:, 2]
    with open(path, "wb") as f:
        f.write(hdr)
        rec.tofile(f)


def _write_geotiff(path: Path, dem_south_up: np.ndarray, bounds_utm: tuple[float, float, float, float], epsg: int) -> None:
    e0, e1, n0, n1 = bounds_utm
    north_up = dem_south_up[::-1]
    h, w = north_up.shape
    transform = transform_from_bounds(e0, n0, e1, n1, w, h)
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        height=h,
        width=w,
        count=1,
        dtype="float32",
        crs=CRS.from_epsg(epsg),
        transform=transform,
        compress="deflate",
    ) as dst:
        dst.write(north_up.astype(np.float32), 1)


def _save_wgs84_drape_png(
    rgb_south_up: np.ndarray,
    valid_south_up: np.ndarray,
    bounds_utm: tuple[float, float, float, float],
    epsg: int,
    out_path: Path,
) -> list[float]:
    """Reproject an RGB float[0..1] raster from EPSG:epsg to margin-free EPSG:4326 RGBA PNG."""
    e0, e1, n0, n1 = bounds_utm
    north_rgb = np.clip(rgb_south_up[::-1], 0.0, 1.0)
    north_valid = valid_south_up[::-1].astype(np.uint8)
    h, w, _ = north_rgb.shape
    src_transform = transform_from_bounds(e0, n0, e1, n1, w, h)
    src_crs = CRS.from_epsg(epsg)
    dst_crs = CRS.from_epsg(4326)
    west, south, east, north = transform_bounds(src_crs, dst_crs, e0, n0, e1, n1, densify_pts=21)

    dst_w = min(1400, max(256, w))
    dst_h = min(1400, max(256, h))
    dst_transform = transform_from_bounds(west, south, east, north, dst_w, dst_h)

    rgba = np.zeros((4, dst_h, dst_w), dtype=np.uint8)
    for ch in range(3):
        src_band = (north_rgb[:, :, ch] * 255.0).astype(np.uint8)
        reproject(
            source=src_band,
            destination=rgba[ch],
            src_transform=src_transform,
            src_crs=src_crs,
            dst_transform=dst_transform,
            dst_crs=dst_crs,
            resampling=Resampling.bilinear,
        )
    reproject(
        source=north_valid * 245,
        destination=rgba[3],
        src_transform=src_transform,
        src_crs=src_crs,
        dst_transform=dst_transform,
        dst_crs=dst_crs,
        resampling=Resampling.nearest,
    )
    Image.fromarray(np.transpose(rgba, (1, 2, 0)), mode="RGBA").save(out_path, optimize=True)
    return [round(float(west), 6), round(float(south), 6), round(float(east), 6), round(float(north), 6)]


def _stamp_png(path: Path, title: str, lat: float, lon: float, eye_m: float, data_product: str, caveat: str) -> str:
    url = earth_mod.earth_url(lat, lon, eye_m=eye_m)
    with Image.open(path) as opened:
        im = opened.copy()
    meta = PngInfo()
    for k, v in (
        ("SiteName", title),
        ("Lat", f"{lat:.6f}"),
        ("Lon", f"{lon:.6f}"),
        ("GoogleEarthURL", url),
        ("DataProduct", data_product),
        ("Caveat", caveat),
    ):
        meta.add_text(k, str(v))
    im.save(path, pnginfo=meta)
    return url


def _draw_scalebar(ax, width_m: float, height_m: float) -> None:
    raw = width_m * 0.22
    nice = [10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 5000]
    bar_m = min(nice, key=lambda v: abs(v - raw))
    x0 = width_m * 0.04
    y0 = height_m * 0.045
    ax.plot([x0, x0 + bar_m], [y0, y0], color="#f0f6fc", lw=3.2, solid_capstyle="butt",
            path_effects=[pe.withStroke(linewidth=6, foreground="#0d1117")])
    lbl = f"{bar_m // 1000} km" if bar_m >= 1000 and bar_m % 1000 == 0 else f"{bar_m} m"
    ax.text(x0 + bar_m / 2, y0 + height_m * 0.018, lbl, color="#f0f6fc", fontsize=9.5,
            ha="center", va="bottom", fontweight="bold",
            path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")])


def _derive_creek_ridge(dem: np.ndarray, res_m: float, valid: np.ndarray) -> dict[str, np.ndarray]:
    fine_s = max(1.2 / res_m, 1.0)
    coarse_s = max(max(28.0 / res_m, 8.0), fine_s * 4.0)
    smooth = ndimage.gaussian_filter(dem, fine_s)
    broad = ndimage.gaussian_filter(dem, coarse_s)
    tpi = smooth - broad
    lap = ndimage.gaussian_laplace(dem, sigma=max(2.0 / res_m, 1.0))

    def _norm(v):
        out = np.zeros_like(v, dtype=np.float32)
        m = valid & np.isfinite(v)
        if not m.any():
            return out
        lo, hi = np.nanpercentile(v[m], [2, 98])
        if hi > lo:
            out[m] = np.clip((v[m] - lo) / (hi - lo), 0.0, 1.0)
        return out

    std_tpi = float(np.nanstd(tpi[valid])) if valid.any() else 1.0
    creek = _norm((-tpi) + _norm(lap) * std_tpi)
    ridge = _norm(tpi + _norm(-lap) * std_tpi)
    return {"creek": creek, "ridge": ridge, "tpi": tpi.astype(np.float32)}


def explore_location(
    lat: float,
    lon: float,
    half_size_m: float = 500.0,
    name: str | None = None,
    slug: str | None = None,
    prefer_tier: str = "auto",
    geojson_aoi: dict | str | Path | None = None,
    out_root: Path | str | None = None,
    progress_cb=None,
) -> dict:
    """Acquire best-available LiDAR/DEM for ANY location, run analysis, and render full silo."""
    t0 = time.time()
    lat, lon = float(lat), float(lon)
    half_size_m = float(np.clip(half_size_m, 60.0, 12000.0))
    display_name = name or f"Alberta Location ({lat:.4f}N, {abs(lon):.4f}W)"
    slug = slugify(slug or (name if name else f"loc_{lat:.4f}_{lon:.4f}"))
    out_dir = Path(out_root or SITES_DIR) / slug
    out_dir.mkdir(parents=True, exist_ok=True)

    def _step(stage_name: str):
        if progress_cb:
            progress_cb(stage_name)

    _step("audit")
    audit = audit_coverage(lat, lon, half_size_m=half_size_m, geojson_aoi=geojson_aoi, include_geodiscover=False)
    epsg, zone = audit["utm"]["epsg"], audit["utm"]["zone"]
    tr_to_utm = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    ce, cn = tr_to_utm.transform(lon, lat)

    aoi_poly_utm = None
    if geojson_aoi is not None:
        aoi_wgs = _parse_aoi_geometry(geojson_aoi)
        aoi_poly_utm = gpd.GeoSeries([aoi_wgs], crs="EPSG:4326").to_crs(f"EPSG:{epsg}").iloc[0]

    e0, e1 = ce - half_size_m, ce + half_size_m
    n0, n1 = cn - half_size_m, cn + half_size_m
    bounds_utm = (e0, e1, n0, n1)
    width_m, height_m = e1 - e0, n1 - n0

    chosen_tier = audit["recommended_tier"] if prefer_tier == "auto" else prefer_tier

    # ------------------------------------------------------------------
    # Stage 1: Acquire elevation / point cloud across Tier 1 -> 2 -> 3
    # ------------------------------------------------------------------
    _step("acquire")
    xyz_local = None
    cls_arr = None
    inten_arr = None
    canopy_height = None
    used_tiles = []
    native_res_m = 30.0
    res_m = 1.0
    ground_fraction = 1.0
    n_points = 0
    density_pts_m2 = 0.0
    data_product = ""

    if chosen_tier == "copc_pointcloud" and audit["canelevation_copc"]["tiles"]:
        pts_list, cls_list, int_list = [], [], []
        for tinfo in audit["canelevation_copc"]["tiles"]:
            try:
                p, c, it = stream_copc_tile_window(tinfo["url"], bounds_utm, epsg)
                if len(p):
                    pts_list.append(p)
                    cls_list.append(c)
                    int_list.append(it)
                    used_tiles.append(tinfo)
            except Exception as ex:
                print(f"COPC tile stream warning ({tinfo['tile']}): {ex}", flush=True)
        if pts_list:
            pts_all = np.vstack(pts_list)
            cls_arr = np.concatenate(cls_list)
            inten_arr = np.concatenate(int_list)
            xyz_local = (pts_all - np.array([e0, n0, 0.0])).astype(np.float32)
            del pts_all
            n_points = int(len(xyz_local))
            density_pts_m2 = round(n_points / max(width_m * height_m, 1.0), 1)
            g_mask = cls_arr == 2
            ground_fraction = round(float(g_mask.mean()), 3) if n_points else 0.0

            # Grid resolution scales smoothly with window size and point density
            if max(width_m, height_m) <= 750 and density_pts_m2 >= 14:
                res_m = 0.20
            elif max(width_m, height_m) <= 1600 and density_pts_m2 >= 6:
                res_m = 0.50
            else:
                res_m = max(0.50, round(max(width_m, height_m) / 1400.0, 2))
            native_res_m = round(1.0 / math.sqrt(max(density_pts_m2 * max(ground_fraction, 0.25), 0.25)), 2)

            g_pts = xyz_local[g_mask] if g_mask.sum() >= 50 else xyz_local
            gw = max(16, int(round(width_m / res_m)))
            gh = max(16, int(round(height_m / res_m)))
            ix = np.clip((g_pts[:, 0] / res_m).astype(int), 0, gw - 1)
            iy = np.clip((g_pts[:, 1] / res_m).astype(int), 0, gh - 1)
            dem = np.full((gh, gw), -1e9, dtype=np.float32)
            np.maximum.at(dem, (iy, ix), g_pts[:, 2])
            valid = dem > -1e8
            dem[~valid] = np.nan
            if (~valid).any() and valid.any():
                ind = ndimage.distance_transform_edt(~valid, return_distances=False, return_indices=True)
                dem = dem[tuple(ind)]
            # Dilate valid mask slightly to represent true tile footprint (not inter-pulse micro-gaps)
            valid_footprint = ndimage.binary_closing(valid, structure=np.ones((7, 7)))
            # Canopy DSM for vegetation visualization
            dsm = np.full((gh, gw), -1e9, dtype=np.float32)
            ix_a = np.clip((xyz_local[:, 0] / res_m).astype(int), 0, gw - 1)
            iy_a = np.clip((xyz_local[:, 1] / res_m).astype(int), 0, gh - 1)
            np.maximum.at(dsm, (iy_a, ix_a), xyz_local[:, 2])
            dsm[dsm < -1e8] = dem[dsm < -1e8]
            canopy_height = np.clip(dsm - dem, 0.0, 60.0)

            np.savez_compressed(
                out_dir / "slice.npz",
                xyz=xyz_local,
                cls=cls_arr,
                inten=inten_arr,
                origin=np.array([e0, n0], dtype=np.float64),
                epsg=np.int32(epsg),
                zone=np.int32(zone),
                center=np.array([ce, cn], dtype=np.float64),
            )
            projs = ", ".join(sorted({t["project"] for t in used_tiles}))
            data_product = f"NRCan CanElevation COPC LiDAR ({projs}, {density_pts_m2} pts/m²)"
        else:
            chosen_tier = "hrdem_1m" if audit["hrdem_cog"]["available"] else "mrdem_30m"

    if chosen_tier == "hrdem_1m" and xyz_local is None:
        assets = audit["hrdem_cog"]["assets"]
        if assets:
            asset = assets[0]
            native_res_m = float(asset.get("resolution_m") or 1.0)
            res_m = max(native_res_m, round(max(width_m, height_m) / 1400.0, 2))
            dem, valid_footprint = _warp_cog_to_utm_grid(asset["dtm_url"], bounds_utm, epsg, res_m)
            if asset.get("dsm_url"):
                try:
                    dsm, _ = _warp_cog_to_utm_grid(asset["dsm_url"], bounds_utm, epsg, res_m)
                    canopy_height = np.clip(dsm - dem, 0.0, 60.0)
                except Exception:
                    pass
            data_product = f"NRCan HRDEM {native_res_m:g}m Bare-Earth COG ({asset['id']})"
        else:
            chosen_tier = "mrdem_30m"

    if chosen_tier == "mrdem_30m" and xyz_local is None:
        native_res_m = 30.0
        # Sample on a crisp grid (10-25 m depending on AOI width) while explicitly recording 30 m native source
        res_m = float(np.clip(round(max(width_m, height_m) / 480.0, 1), 10.0, 30.0))
        dem, valid_footprint = _warp_cog_to_utm_grid(MRDEM_DTM_URL, bounds_utm, epsg, res_m)
        try:
            dsm, _ = _warp_cog_to_utm_grid(MRDEM_DSM_URL, bounds_utm, epsg, res_m)
            canopy_height = np.clip(dsm - dem, 0.0, 60.0)
        except Exception:
            pass
        data_product = "NRCan CanElevation MRDEM-30 Bare-Earth DTM + DSM (30 m regional fallback; LiDAR gap)"

    # Save GIS GeoTIFF for every tier
    _write_geotiff(out_dir / "dem.tif", dem, bounds_utm, epsg)

    # ------------------------------------------------------------------
    # Stage 2: Terrain Derivatives (Multishade, Fine & Macro LRM, Creeks/Ridges)
    # ------------------------------------------------------------------
    _step("render")
    ve = 3.0 if chosen_tier != "mrdem_30m" else 2.2
    shade = viz_mod.multishade(dem, res_m, ve=ve, alt=40)
    fine_m = max(2.0 * res_m, 0.5 if chosen_tier == "copc_pointcloud" else res_m * 1.2)
    coarse_m = 8.0 if chosen_tier == "copc_pointcloud" else (16.0 if chosen_tier == "hrdem_1m" else max(180.0, res_m * 8.0))
    lrm_clip = 0.30 if chosen_tier == "copc_pointcloud" else (0.60 if chosen_tier == "hrdem_1m" else 12.0)

    lrm_arr = viz_mod.lrm(dem, res_m, fine=fine_m, coarse=coarse_m)
    lrm_norm = np.clip(lrm_arr, -lrm_clip, lrm_clip) / (2.0 * lrm_clip) + 0.5
    landforms = _derive_creek_ridge(dem, res_m, valid_footprint)
    imagery_rgb = _fetch_esri_imagery(bounds_utm, epsg, max_px=min(1200, max(dem.shape)))

    # ------------------------------------------------------------------
    # Stage 3: Margin-free EPSG:4326 Globe Drapes (for Cesium 3D terrain)
    # ------------------------------------------------------------------
    lrm_rgb = matplotlib.colormaps["RdBu_r"](lrm_norm)[:, :, :3]
    drape_lrm_rgb = shade[:, :, None] * 0.65 + lrm_rgb * 0.35
    drape_bounds_wgs84 = _save_wgs84_drape_png(
        drape_lrm_rgb, valid_footprint, bounds_utm, epsg, out_dir / "drape_lrm_hillshade.png"
    )

    lf_rgb = np.repeat(shade[:, :, None] * 0.72, 3, axis=2)
    c_mask = np.clip((landforms["creek"] - 0.52) / 0.48, 0.0, 1.0)[:, :, None]
    r_mask = np.clip((landforms["ridge"] - 0.55) / 0.45, 0.0, 1.0)[:, :, None]
    lf_rgb = lf_rgb * (1.0 - 0.70 * c_mask) + np.array([0.0, 0.898, 1.0])[None, None, :] * (0.70 * c_mask)
    lf_rgb = lf_rgb * (1.0 - 0.65 * r_mask) + np.array([1.0, 0.302, 0.553])[None, None, :] * (0.65 * r_mask)
    _save_wgs84_drape_png(
        lf_rgb, valid_footprint, bounds_utm, epsg, out_dir / "drape_landforms.png"
    )

    # ------------------------------------------------------------------
    # Stage 4: Publication Dark-Theme Visuals (dtm_annotated, lrm_fine, landform_fusion, oblique)
    # ------------------------------------------------------------------
    caveat = (
        "LiDAR candidate / terrain context — archaeological origin requires historical plan or field verification."
        if chosen_tier != "mrdem_30m"
        else "30 m regional DEM terrain context (public LiDAR gap) — resolves valleys, terraces, and ridges only, not sub-metre earthworks."
    )
    eye_m = max(700.0, max(width_m, height_m) * 1.35)
    extent = [0.0, width_m, 0.0, height_m]
    fig_h = float(np.clip(12.0 * height_m / max(width_m, 1.0), 6.5, 15.0))

    def _plot_aoi_outline(ax):
        if aoi_poly_utm is None:
            return
        geoms = getattr(aoi_poly_utm, "geoms", [aoi_poly_utm])
        for g in geoms:
            xs, ys = g.exterior.xy
            ax.plot(
                np.asarray(xs) - e0,
                np.asarray(ys) - n0,
                color="#00e5ff",
                lw=1.8,
                ls="--",
                alpha=0.92,
                path_effects=[pe.withStroke(linewidth=3.2, foreground="#0d1117")],
            )

    # 4a. dtm_annotated.png
    fig, ax = plt.subplots(figsize=(12.5, fig_h), dpi=160)
    fig.patch.set_facecolor("#0d1117")
    ax.set_facecolor("#0d1117")
    ax.imshow(shade, cmap="gray", origin="lower", extent=extent)
    ax.imshow(lrm_norm, cmap="RdBu_r", origin="lower", alpha=0.36, extent=extent)
    _plot_aoi_outline(ax)
    sx, sy = width_m / 2.0, height_m / 2.0
    ring_r = min(width_m, height_m) * 0.06
    ax.add_patch(plt.Circle((sx, sy), ring_r, fill=False, color="#00e5ff", lw=2.0, ls="--"))
    tier_badge = {
        "copc_pointcloud": f"TIER 1 COPC POINT CLOUD ({density_pts_m2} pts/m², {res_m:g}m DTM)",
        "hrdem_1m": f"TIER 2 HRDEM BARE-EARTH ({native_res_m:g}m COG)",
        "mrdem_30m": "TIER 3 MRDEM-30 BARE-EARTH (30m REGIONAL FALLBACK — LIDAR GAP)",
    }[chosen_tier]
    ax.text(
        0.02, 0.97, f"{display_name.upper()}\n{tier_badge}",
        transform=ax.transAxes, va="top", ha="left", color="#00e5ff",
        fontsize=11, fontweight="bold",
        path_effects=[pe.withStroke(linewidth=3.2, foreground="#0d1117")],
    )
    _draw_scalebar(ax, width_m, height_m)
    ax.set_xlim(0, width_m); ax.set_ylim(0, height_m)
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    plt.tight_layout(pad=0.05)
    plt.savefig(out_dir / "dtm_annotated.png", facecolor="#0d1117", bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    _stamp_png(out_dir / "dtm_annotated.png", display_name, lat, lon, eye_m, data_product, caveat)

    # 4b. lrm_fine.png
    fine_band_coarse = 6.0 if chosen_tier == "copc_pointcloud" else (12.0 if chosen_tier == "hrdem_1m" else max(120.0, res_m * 6.0))
    lrm_fine_arr = np.clip(viz_mod.lrm(dem, res_m, fine=fine_m, coarse=fine_band_coarse), -lrm_clip * 0.85, lrm_clip * 0.85)
    fig, ax = plt.subplots(figsize=(12.5, fig_h), dpi=160)
    fig.patch.set_facecolor("#0d1117")
    ax.set_facecolor("#0d1117")
    ax.imshow(lrm_fine_arr, cmap="RdBu_r", origin="lower", extent=extent)
    _plot_aoi_outline(ax)
    ax.text(
        0.02, 0.97,
        f"LOCAL RELIEF MODEL (band-pass {fine_m:.1f}m – {fine_band_coarse:.0f}m, clip ±{lrm_clip * 0.85:.2f}m)",
        transform=ax.transAxes, va="top", ha="left", color="#ffd166", fontsize=10.5, fontweight="bold",
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )
    _draw_scalebar(ax, width_m, height_m)
    ax.set_xlim(0, width_m); ax.set_ylim(0, height_m)
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    plt.tight_layout(pad=0.05)
    plt.savefig(out_dir / "lrm_fine.png", facecolor="#0d1117", bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    _stamp_png(out_dir / "lrm_fine.png", f"{display_name} LRM", lat, lon, eye_m, data_product, caveat)

    # 4c. landform_fusion.png (Imagery+Hillshade vs Creek/Ridge likelihood)
    fig, axes = plt.subplots(1, 2, figsize=(16, max(6.2, fig_h * 0.72)), dpi=160)
    fig.patch.set_facecolor("#0d1117")
    for ax in axes:
        ax.set_facecolor("#0d1117")
        ax.set_xlim(0, width_m)
        ax.set_ylim(0, height_m)
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
    if imagery_rgb is not None:
        axes[0].imshow(imagery_rgb, origin="lower", extent=extent)
        axes[0].imshow(shade, cmap="gray", origin="lower", alpha=0.38, extent=extent)
        left_sub = "Esri World Imagery + bare-earth multishade"
    else:
        axes[0].imshow(dem, cmap="terrain", origin="lower", extent=extent)
        axes[0].imshow(shade, cmap="gray", origin="lower", alpha=0.48, extent=extent)
        left_sub = "Hypsometric elevation + bare-earth multishade"
    _plot_aoi_outline(axes[0])
    axes[0].text(0.025, 0.96, f"{display_name} — Surface & Relief", transform=axes[0].transAxes,
                 va="top", ha="left", color="#f0f6fc", fontsize=10.5, fontweight="bold",
                 path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")])
    axes[0].text(0.025, 0.90, left_sub, transform=axes[0].transAxes,
                 va="top", ha="left", color="#ffd166", fontsize=8.8,
                 path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")])
    _draw_scalebar(axes[0], width_m, height_m)

    axes[1].imshow(lf_rgb, origin="lower", extent=extent)
    _plot_aoi_outline(axes[1])
    axes[1].text(0.025, 0.96, "Derived Landform Structure", transform=axes[1].transAxes,
                 va="top", ha="left", color="#f0f6fc", fontsize=10.5, fontweight="bold",
                 path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")])
    axes[1].text(0.025, 0.90, "cyan = drainage/coulee/trough | magenta = ridge/terrace crest",
                 transform=axes[1].transAxes, va="top", ha="left", color="#ffd166", fontsize=8.8,
                 path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")])
    _draw_scalebar(axes[1], width_m, height_m)
    axes[0].set_xlim(0, width_m); axes[0].set_ylim(0, height_m)
    axes[1].set_xlim(0, width_m); axes[1].set_ylim(0, height_m)
    plt.tight_layout(pad=0.06)
    plt.savefig(out_dir / "landform_fusion.png", facecolor="#0d1117", bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    _stamp_png(out_dir / "landform_fusion.png", f"{display_name} Landform Fusion", lat, lon, eye_m, data_product, caveat)

    # 4d. oblique.png + 3D PLY export (works for BOTH point clouds and DEM rasters!)
    _step("3d_and_ply")
    if xyz_local is not None and len(xyz_local) > 0:
        # True point-cloud splat + colored PLY
        xyz64 = xyz_local.astype(np.float64)
        zn = (xyz64[:, 2] - xyz64[:, 2].min()) / max(float(np.ptp(xyz64[:, 2])), 1e-6)
        iw = np.clip(inten_arr / max(float(np.percentile(inten_arr, 98)), 1e-6), 0.25, 1.0)[:, None]
        g = cls_arr == 2
        pres = max(0.20 if density_pts_m2 >= 15 else 0.45, max(width_m, height_m) / 1800.0)

        # Also save ground_splat.png for parity with 09_build_silo.py
        if g.any():
            viz_mod.splat(
                xyz64[g, 0], xyz64[g, 1], -xyz64[g, 2],
                matplotlib.colormaps["cividis"](zn[g])[:, :3] * (0.6 + 0.4 * iw[g]),
                pres,
            ).save(out_dir / "ground_splat.png")

        p = xyz64.copy()
        p[:, 2] = (p[:, 2] - p[:, 2].min()) * 1.65
        tilt = math.radians(58)
        c5 = np.zeros((len(xyz64), 3), dtype=np.float64)
        c5[g] = matplotlib.colormaps["copper"](zn[g])[:, :3]
        c5[~g] = np.array([0.16, 0.62, 0.45]) * (0.3 + 0.7 * zn[~g, None])
        viz_mod.splat(
            p[:, 0],
            p[:, 1] * math.cos(tilt) + p[:, 2] * math.sin(tilt),
            p[:, 1],
            c5 * (0.55 + 0.45 * iw),
            max(pres * 0.85, 0.2),
        ).save(out_dir / "oblique.png")

        rng = np.random.default_rng(42)
        ply_idx = rng.choice(len(xyz_local), min(1_500_000, len(xyz_local)), replace=False)
        c_ply = (c5[ply_idx] * (0.55 + 0.45 * iw[ply_idx]) * 255.0).astype(np.uint8)
        _write_ply(out_dir / f"{slug}_slice.ply", xyz_local[ply_idx], c_ply)
    else:
        #Synthesize dense relief-colored 3D surface points from DEM (+ canopy if available)
        gh, gw = dem.shape
        step_p = max(1, int(math.ceil(math.sqrt((gh * gw) / 450_000))))
        ys_idx, xs_idx = np.mgrid[0:gh:step_p, 0:gw:step_p]
        px = (xs_idx * res_m).ravel().astype(np.float32)
        py = (ys_idx * res_m).ravel().astype(np.float32)
        pz = dem[ys_idx, xs_idx].ravel().astype(np.float32)
        sh_sub = shade[ys_idx, xs_idx].ravel()
        zn = (pz - pz.min()) / max(float(np.ptp(pz)), 1e-6)
        base_col = matplotlib.colormaps["copper"](zn)[:, :3] * (0.42 + 0.58 * sh_sub[:, None])
        if canopy_height is not None:
            ch_sub = canopy_height[ys_idx, xs_idx].ravel()
            veg = ch_sub > 1.8
            base_col[veg] = (
                base_col[veg] * 0.35
                + np.array([0.16, 0.60, 0.42]) * 0.65 * (0.45 + 0.55 * sh_sub[veg, None])
            )
        z_exag = 1.8 if float(np.ptp(pz)) < 250 else 1.25
        tilt = math.radians(56)
        pres = max(res_m * step_p * 0.72, max(width_m, height_m) / 1400.0)
        viz_mod.splat(
            px,
            py * math.cos(tilt) + (pz - pz.min()) * z_exag * math.sin(tilt),
            py,
            np.clip(base_col, 0.0, 1.0),
            pres,
            pad=1,
        ).save(out_dir / "oblique.png")
        _write_ply(
            out_dir / f"{slug}_slice.ply",
            np.column_stack([px, py, pz]),
            (np.clip(base_col, 0.0, 1.0) * 255.0).astype(np.uint8),
        )
    _stamp_png(out_dir / "oblique.png", f"{display_name} 3D Oblique", lat, lon, eye_m, data_product, caveat)

    # ------------------------------------------------------------------
    # Stage 5: Cultural Geometry / Landform Detections (Resolution-Gated!)
    # ------------------------------------------------------------------
    _step("detect")
    pits, rings, compounds = [], [], []
    if chosen_tier in ("copc_pointcloud", "hrdem_1m") and res_m <= 1.2:
        pit_depth = 0.12 if chosen_tier == "copc_pointcloud" else 0.18
        pits = det_mod.detect_from_dem(dem, res_m, origin=(e0, n0), pit_depth=pit_depth, area_range=(0.8, 45.0))
        compounds = det_mod.cluster_rectilinear_compounds(pits)
        if res_m <= 0.6:
            rings = det_mod.detect_rings(dem, res_m, origin=(e0, n0))

    detections_payload = {
        "tier": chosen_tier,
        "resolution_m": res_m,
        "submetre_detection_enabled": chosen_tier in ("copc_pointcloud", "hrdem_1m") and res_m <= 1.2,
        "n_pits": len(pits),
        "n_compounds": len(compounds),
        "n_rings": len(rings),
        "pits": pits[:60],
        "compounds": compounds[:15],
        "rings": rings[:20],
    }
    (out_dir / "detections.json").write_text(json.dumps(detections_payload, indent=2), encoding="utf-8")

    fig, ax = plt.subplots(figsize=(12.5, fig_h), dpi=160)
    fig.patch.set_facecolor("#0d1117")
    ax.set_facecolor("#0d1117")
    ax.imshow(shade, cmap="gray", origin="lower", extent=extent)
    _plot_aoi_outline(ax)
    if detections_payload["submetre_detection_enabled"]:
        for hh in pits[:45]:
            col = "#00e5ff" if hh.get("shape_class") == "rectilinear_cellar" else "#ffd166"
            ax.add_patch(plt.Circle(hh["local"], max(6.0, width_m * 0.008), fill=False, color=col, lw=1.4))
        for rg in rings[:15]:
            ax.add_patch(plt.Circle(rg["local"], rg["radius_m"] * 1.4, fill=False, color="#ff5da2", lw=1.6, ls="--"))
        for cp in compounds[:8]:
            w_c, h_c = max(cp["span_m"][0] + 12, 24), max(cp["span_m"][1] + 12, 24)
            ax.add_patch(plt.Rectangle(
                (cp["local"][0] - w_c / 2, cp["local"][1] - h_c / 2),
                w_c, h_c, fill=False, edgecolor="#00e5ff", lw=2.0,
            ))
        det_title = (
            f"{display_name} — {len(pits)} pit candidates, {len(compounds)} clusters, "
            f"{len(rings)} ring arcs (unverified)"
        )
    else:
        # On 30m DEM, highlight prominent terrace flats (low-slope elevated benches) instead of fake pits
        gy, gx = np.gradient(dem, res_m)
        slope_deg = np.degrees(np.arctan(np.hypot(gx, gy)))
        bench = (slope_deg < 5.5) & (landforms["tpi"] > 1.5) & valid_footprint
        bench_rgba = np.zeros((*dem.shape, 4), dtype=np.float32)
        bench_rgba[..., 0], bench_rgba[..., 1], bench_rgba[..., 2] = 1.0, 0.82, 0.40
        bench_rgba[..., 3] = np.where(bench, 0.36, 0.0)
        ax.imshow(bench_rgba, origin="lower", extent=extent)
        det_title = f"{display_name} — Low-slope terrace benches (<5.5°; sub-metre pit detection requires LiDAR)"
    ax.set_title(det_title, color="#ffd166", fontsize=11.5, pad=10)
    _draw_scalebar(ax, width_m, height_m)
    ax.set_xlim(0, width_m); ax.set_ylim(0, height_m)
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    plt.tight_layout(pad=0.05)
    plt.savefig(out_dir / "detections_overlay.png", facecolor="#0d1117", bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    _stamp_png(out_dir / "detections_overlay.png", f"{display_name} Detections", lat, lon, eye_m, data_product, caveat)

    # ------------------------------------------------------------------
    # Stage 6: Compact Interactive Web 3D Payload (terrain_web3d.json)
    # ------------------------------------------------------------------
    gh, gw = dem.shape
    max_grid = 140
    sy_step = max(1, int(math.ceil(gh / max_grid)))
    sx_step = max(1, int(math.ceil(gw / max_grid)))
    dem_web = dem[::sy_step, ::sx_step]
    rgb_web = (np.clip(drape_lrm_rgb[::sy_step, ::sx_step], 0.0, 1.0) * 255.0).round().astype(np.uint8)

    web_points = []
    if xyz_local is not None and len(xyz_local) > 0:
        rng = np.random.default_rng(7)
        pick = rng.choice(len(xyz_local), min(18_000, len(xyz_local)), replace=False)
        sub_p = xyz_local[pick]
        sub_c = cls_arr[pick]
        zmin_p, zspan_p = float(sub_p[:, 2].min()), max(float(np.ptp(sub_p[:, 2])), 1.0)
        zn_p = (sub_p[:, 2] - zmin_p) / zspan_p
        col_p = np.zeros((len(sub_p), 3), dtype=np.uint8)
        gm = sub_c == 2
        col_p[gm] = (matplotlib.colormaps["copper"](zn_p[gm])[:, :3] * 255).astype(np.uint8)
        col_p[~gm] = (np.array([45, 168, 118])[None, :] * (0.4 + 0.6 * zn_p[~gm, None])).astype(np.uint8)
        web_points = [
            [round(float(sub_p[i, 0]), 2), round(float(sub_p[i, 1]), 2), round(float(sub_p[i, 2]), 2),
             int(col_p[i, 0]), int(col_p[i, 1]), int(col_p[i, 2]), int(sub_c[i])]
            for i in range(len(sub_p))
        ]

    web3d_payload = {
        "slug": slug,
        "name": display_name,
        "tier": chosen_tier,
        "width_m": round(width_m, 1),
        "height_m": round(height_m, 1),
        "grid_cols": int(dem_web.shape[1]),
        "grid_rows": int(dem_web.shape[0]),
        "z_min_m": round(float(np.nanmin(dem)), 2),
        "z_max_m": round(float(np.nanmax(dem)), 2),
        "elevations": np.round(dem_web, 2).tolist(),
        "colors_rgb": rgb_web.tolist(),
        "points": web_points,
        "pits": pits[:30],
        "rings": rings[:15],
    }
    (out_dir / "terrain_web3d.json").write_text(json.dumps(web3d_payload), encoding="utf-8")

    # ------------------------------------------------------------------
    # Stage 7: Write Unified Silo Manifest (silo.json)
    # ------------------------------------------------------------------
    z_min, z_max = round(float(np.nanmin(dem)), 2), round(float(np.nanmax(dem)), 2)
    meta = {
        "site": display_name,
        "slug": slug,
        "borden": audit["borden"]["code"],
        "lat": round(lat, 6),
        "lon": round(lon, 6),
        "tier": chosen_tier,
        "verdict": audit["verdict"],
        "data_product": data_product,
        "project": ", ".join(sorted({t["project"] for t in used_tiles})) if used_tiles else (
            audit["hrdem_cog"]["assets"][0]["id"] if chosen_tier == "hrdem_1m" and audit["hrdem_cog"]["assets"] else "NRCan_MRDEM_30m"
        ),
        "tile": ",".join(t["tile"] for t in used_tiles),
        "tile_urls": [t["url"] for t in used_tiles],
        "epsg": epsg,
        "utm_zone": zone,
        "box": [round(e0, 1), round(e1, 1), round(n0, 1), round(n1, 1)],
        "wgs84_bounds": drape_bounds_wgs84,
        "half_size_m": half_size_m,
        "grid_resolution_m": res_m,
        "native_resolution_m": native_res_m,
        "points": n_points,
        "density_pts_m2": density_pts_m2,
        "ground_fraction": ground_fraction,
        "elevation_range_m": [z_min, z_max],
        "relief_m": round(z_max - z_min, 2),
        "n_detections": len(pits) + len(rings),
        "n_pits": len(pits),
        "n_compounds": len(compounds),
        "n_rings": len(rings),
        "nearest_lidar": audit["canelevation_copc"]["nearest_tile"],
        "drape_overlays": {
            "lrm_hillshade": "drape_lrm_hillshade.png",
            "landforms": "drape_landforms.png",
            "wgs84_bounds": drape_bounds_wgs84,
        },
        "google_earth_url": earth_mod.earth_url(lat, lon, eye_m=eye_m),
        "elapsed_s": round(time.time() - t0, 2),
        "caveat": caveat,
    }
    (out_dir / "silo.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def main():
    p = argparse.ArgumentParser(description="Universal Alberta LiDAR & Terrain Explorer")
    p.add_argument("lat", nargs="?", type=float)
    p.add_argument("lon", nargs="?", type=float)
    p.add_argument("half_size_m", nargs="?", type=float, default=500.0)
    p.add_argument("--name", type=str, default=None)
    p.add_argument("--slug", type=str, default=None)
    p.add_argument("--tier", type=str, default="auto", choices=("auto", "copc_pointcloud", "hrdem_1m", "mrdem_30m"))
    p.add_argument("--aoi", type=str, default=None, help="Optional GeoJSON file path")
    p.add_argument("--audit", action="store_true", help="Run coverage audit only")
    p.add_argument("--audit-aoi", type=str, default=None, help="Audit a GeoJSON polygon AOI")
    args = p.parse_args()

    if args.audit_aoi:
        res = audit_coverage(geojson_aoi=args.audit_aoi)
        print(json.dumps(res, indent=2))
        return
    if args.lat is None or args.lon is None:
        p.error("lat and lon are required unless --audit-aoi is passed")
    if args.audit:
        res = audit_coverage(args.lat, args.lon, half_size_m=args.half_size_m, geojson_aoi=args.aoi)
        print(json.dumps(res, indent=2))
        return
    meta = explore_location(
        args.lat, args.lon, half_size_m=args.half_size_m,
        name=args.name, slug=args.slug, prefer_tier=args.tier, geojson_aoi=args.aoi,
        progress_cb=lambda st: print(f"  -> stage: {st}", flush=True),
    )
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
