# EmeralLake prep — Emerald Lake Lodge terrain + coverage artifacts.
#
# Verified LiDAR situation (2026-07-18):
#   - NRCan CanElevation point clouds: none within +/-0.8 deg of the lodge.
#   - NRCan HRDEM 1 m (LiDAR-derived): project BC_East_Kootenay_UTM11_2015 extent
#     overlaps on paper, but the REAL coverage polygons stop short of the park;
#     the lodge is in a hole (window reads return 100% nodata).
#   - LidarBC 1:20k DEM: nearest tile 082n018 (2015 Kootenay flight), 26.7 km away.
#   - LidarBC point clouds: nearest 62.8 km.
# => No public LiDAR covers Emerald Lake Lodge. Surface uses Copernicus DEM
#    GLO-30 (30 m, radar) honestly labelled, plus the nearest real LiDAR tile
#    (082n018) as a context artifact, Rogers-Pass style.
#
# Usage:  python prepare_emerald_lake.py [coverage|data|renders|all]
import json
import math
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import numpy as np
import pyogrio
import rasterio
import requests
from PIL import Image
from pyproj import Transformer
from rasterio.vrt import WarpedVRT
from rasterio.windows import from_bounds
from rasterio.enums import Resampling
from scipy import ndimage
from shapely.geometry import Point, Polygon, mapping

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
RENDERS = ROOT / "renders"
IMG = ROOT / "imagery"
for d in (DATA, RENDERS, IMG):
    d.mkdir(parents=True, exist_ok=True)

LODGE = {"name": "Emerald Lake Lodge", "lat": 51.439930, "lon": -116.538544}  # Apple Maps
LAKE = {"name": "Emerald Lake", "lat": 51.4440, "lon": -116.5310}
PEAKS = [
    {"name": "Emerald Peak", "lat": 51.4594, "lon": -116.5700},   # BCGNIS official
    {"name": "Mount Burgess", "lat": 51.4597, "lon": -116.5219},  # approx
    {"name": "Wapta Mountain", "lat": 51.4303, "lon": -116.5889}, # approx
    {"name": "Michael Peak", "lat": 51.4667, "lon": -116.5500},   # approx
    {"name": "The President", "lat": 51.4964, "lon": -116.5761},  # approx
]

# AOI box (lat/lon): lake + cirque + President Range backdrop
S, N, W, E = 51.405, 51.500, -116.630, -116.460
EPSG = 2955  # NAD83(CSRS) / UTM zone 11N
COP30_URL = ("https://copernicus-dem-30m.s3.amazonaws.com/"
             "Copernicus_DSM_COG_10_N51_00_W117_00_DEM/"
             "Copernicus_DSM_COG_10_N51_00_W117_00_DEM.tif")
LIDARBC_TILE_URL = ("https://nrs.objectstore.gov.bc.ca/gdwuts/082/082n/2015/dem/"
                    "bc_082n018_xli1m_utm11_2015.tif")
LIDARBC_LAYER6 = ("https://services6.arcgis.com/ubm4tcTYICKBpist/arcgis/rest/"
                  "services/LiDAR_BC_S3_Public/FeatureServer/6/query")
HRDEM_COVERAGE_URL = ("https://canelevation-dem.s3.ca-central-1.amazonaws.com/"
                      "hrdem-lidar/BC-BC_East_Kootenay_UTM11_2015-1m-coverage.gpkg")

DARK, CYAN, AMBER = "#0d1117", "#00e5ff", "#ffd166"
to_utm = Transformer.from_crs(4326, EPSG, always_xy=True)
to_ll = Transformer.from_crs(EPSG, 4326, always_xy=True)

_BOX = None


def box_utm():
    global _BOX
    if _BOX is None:
        pts = [to_utm.transform(lon, lat) for lon, lat in [(W, S), (E, S), (W, N), (E, N)]]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        _BOX = (min(xs), min(ys), max(xs), max(ys))
    return _BOX


def fill_nodata(z):
    z = z.astype(np.float32)
    bad = ~np.isfinite(z)
    if bad.any() and not bad.all():
        idx = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True)
        z = z[tuple(idx)]
    return z


def read_window(url, out_tif, bounds_utm, res_m):
    minx, miny, maxx, maxy = bounds_utm
    env = rasterio.Env(
        GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
        GDAL_HTTP_MAX_RETRY="3",
        GDAL_HTTP_RETRY_DELAY="2",
    )
    with env, rasterio.open(url) as src, WarpedVRT(
            src, crs=f"EPSG:{EPSG}", resampling=Resampling.bilinear) as vrt:
        win = from_bounds(minx, miny, maxx, maxy, vrt.transform)
        win = win.intersection(rasterio.windows.Window(0, 0, vrt.width, vrt.height))
        scale = res_m / abs(vrt.res[0])
        out_h = max(1, int(win.height / scale))
        out_w = max(1, int(win.width / scale))
        arr = vrt.read(1, window=win, out_shape=(out_h, out_w),
                       resampling=Resampling.bilinear, masked=True)
        mask = ~np.ma.getmaskarray(arr)
        valid = float(mask.mean())
        z = fill_nodata(arr.filled(np.nan))
        transform = rasterio.Affine(
            res_m, 0, win.col_off * abs(vrt.res[0]) + vrt.transform.c,
            0, -res_m, vrt.transform.f - win.row_off * abs(vrt.res[0]))
        profile = dict(driver="GTiff", height=out_h, width=out_w, count=1,
                       dtype="float32", crs=vrt.crs, transform=transform, compress="deflate")
        with rasterio.open(out_tif, "w", **profile) as dst:
            dst.write(z, 1)
        return z, valid, transform, mask


def fetch_imagery(size=2048, retries=3):
    minx, miny, maxx, maxy = box_utm()
    w_m, h_m = maxx - minx, maxy - miny
    out_w = size
    out_h = int(out_w * h_m / w_m)
    params = {"bbox": f"{minx},{miny},{maxx},{maxy}", "bboxSR": EPSG,
              "imageSR": EPSG, "size": f"{out_w},{out_h}",
              "format": "png32", "f": "image"}
    for attempt in range(retries):
        r = requests.get(
            "https://services.arcgisonline.com/arcgis/rest/services/World_Imagery/MapServer/export",
            params=params, timeout=90)
        if r.status_code == 200 and r.headers.get("Content-Type", "").startswith("image"):
            out = IMG / "esri_world_utm11.png"
            out.write_bytes(r.content)
            meta = {"bbox_utm": [minx, miny, maxx, maxy], "epsg": EPSG,
                    "size": [out_w, out_h], "source": "ESRI World Imagery MapServer export"}
            (IMG / "esri_world_utm11.json").write_text(json.dumps(meta, indent=2))
            print(f"  imagery ok {out_w}x{out_h} on attempt {attempt + 1}")
            return out
        print(f"  imagery attempt {attempt + 1}: http {r.status_code}, retrying …")
        time.sleep(5)
    raise RuntimeError("ESRI imagery export failed after retries")


def hillshade(z, res, az=315, alt=40, ve=1.8, smooth=1.0):
    az, alt = np.radians(az), np.radians(alt)
    gy, gx = np.gradient(ndimage.gaussian_filter(z, smooth) * ve, res)
    slope = np.pi / 2 - np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    return np.clip(np.sin(alt) * np.sin(slope)
                   + np.cos(alt) * np.cos(slope) * np.cos((az - np.pi / 2) - aspect), 0, 1)


def multishade(z, res):
    return np.mean([hillshade(z, res, az=a) for a in (225, 270, 315, 360)], axis=0)


def utm_of(lat, lon):
    return to_utm.transform(lon, lat)


def style_ax(ax, title, sub=None):
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.text(0.02, 0.97, title, transform=ax.transAxes, va="top", ha="left",
            color="#f0f6fc", fontsize=13, fontweight="bold",
            path_effects=[pe.withStroke(linewidth=3, foreground=DARK)])
    if sub:
        ax.text(0.02, 0.925, sub, transform=ax.transAxes, va="top", ha="left",
                color=AMBER, fontsize=9,
                path_effects=[pe.withStroke(linewidth=3, foreground=DARK)])


def mark_sites(ax, transform, shape, extent):
    for site in [LODGE] + PEAKS:
        x, y = utm_of(site["lat"], site["lon"])
        col = (x - transform.c) / transform.a
        row = (transform.f - y) / abs(transform.e)
        if not (0 <= col < shape[1] and 0 <= row < shape[0]):
            continue
        px_x = extent[0] + col / shape[1] * (extent[1] - extent[0])
        px_y = extent[2] + (shape[0] - row) / shape[0] * (extent[3] - extent[2])
        color = CYAN if site is LODGE else AMBER
        ax.plot(px_x, px_y, marker="o", ms=7, mfc="none", mec=color, mew=1.6)
        if row < 0.09 * shape[0]:  # too close to title: label below the marker
            ax.text(px_x, px_y - extent[3] * 0.025, site["name"], color=color, fontsize=8.5,
                    ha="center", va="top",
                    path_effects=[pe.withStroke(linewidth=2.5, foreground=DARK)])
        else:
            ax.text(px_x + extent[1] * 0.008, px_y, site["name"], color=color, fontsize=8.5,
                    va="center", path_effects=[pe.withStroke(linewidth=2.5, foreground=DARK)])


def save_fig(fig, path):
    fig.savefig(path, facecolor=DARK, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print("  wrote", path.name)


# ---------------------------------------------------------------- coverage
def stage_coverage():
    print("== stage coverage ==")
    lodge = Point(utm_of(LODGE["lat"], LODGE["lon"]))
    report = {"site": LODGE, "checked": "2026-07-18", "sources": {}}

    # LidarBC 1:20k DEM tiles in the greater region
    r = requests.get(LIDARBC_LAYER6, params={
        "geometry": "-117.6,50.8,-116.0,52.1", "geometryType": "esriGeometryEnvelope",
        "inSR": 4326, "spatialRel": "esriSpatialRelIntersects", "outFields": "maptile,year,contract",
        "returnGeometry": "true", "outSR": 4326, "resultRecordCount": 300, "f": "json"}, timeout=60)
    feats = r.json().get("features", [])
    tiles = []
    for f in feats:
        ring = f["geometry"]["rings"][0]
        pts = [utm_of(lat, lon) for lon, lat in ring]
        poly = Polygon(pts)
        tiles.append({"tile": f["attributes"]["maptile"], "year": f["attributes"]["year"],
                      "dist_km": round(lodge.distance(poly) / 1000, 1), "poly": poly})
    tiles.sort(key=lambda t: t["dist_km"])
    report["sources"]["lidarbc_dem_1_20k"] = {
        "status": "GAP at site", "nearest": [
            {k: v for k, v in t.items() if k != "poly"} for t in tiles[:5]]}

    # HRDEM real coverage distance
    try:
        df = pyogrio.read_dataframe("/vsicurl/" + HRDEM_COVERAGE_URL, layer="dtm",
                                    bbox=(-118.0, 50.5, -115.5, 52.0))
        if len(df):
            import geopandas as gpd
            cov = df.to_crs(EPSG)
            dists = cov.geometry.apply(lambda g: lodge.distance(g) / 1000)
            report["sources"]["nrcan_hrdem_1m"] = {
                "status": "GAP at site (project extent overlaps, real coverage does not)",
                "nearest_real_coverage_km": round(float(dists.min()), 1),
                "nearest_coverage_centroid": None}
            nearest_geom = cov.geometry.iloc[int(dists.idxmin()) if dists.idxmin() < len(dists) else 0]
            report["sources"]["nrcan_hrdem_1m"]["nearest_coverage_centroid"] = [
                round(v, 6) for v in to_ll.transform(*nearest_geom.centroid.coords[0])][::-1]
        else:
            report["sources"]["nrcan_hrdem_1m"] = {"status": "no coverage polygons in region"}
    except Exception as e:
        report["sources"]["nrcan_hrdem_1m"] = {"status": "coverage probe failed", "error": str(e)[:200]}

    report["sources"]["canelevation_pointclouds"] = {
        "status": "GAP: 0 tiles within +/-0.8 deg (~55 km) of lodge (pipeline/01)"}
    report["sources"]["lidarbc_pointclouds"] = {"status": "GAP: nearest index tile 62.8 km away"}
    report["conclusion"] = ("No public LiDAR covers Emerald Lake Lodge. Surface built from "
                            "Copernicus DEM GLO-30 (30 m radar), honestly labelled; nearest real "
                            "LiDAR tile LidarBC 082n018 (26.7 km) included as context artifact.")

    (ROOT / "coverage_report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report["sources"], indent=2)[:1200])

    # coverage map
    fig, ax = plt.subplots(figsize=(12, 11), dpi=170)
    fig.patch.set_facecolor(DARK)
    ax.set_facecolor(DARK)
    for t in tiles:
        xs, ys = t["poly"].exterior.xy
        ax.plot(xs, ys, color="#3fb950", lw=1.0, alpha=0.8)
        c = t["poly"].centroid
        ax.text(c.x, c.y, t["tile"].replace("082", ""), color="#3fb950", fontsize=6.5,
                ha="center", va="center", alpha=0.9)
    minx, miny, maxx, maxy = box_utm()
    ax.add_patch(plt.Rectangle((minx, miny), maxx - minx, maxy - miny,
                               fill=False, ec=CYAN, lw=1.8, ls="--"))
    ax.text(minx, maxy + 600, "AOI: Emerald Lake scene box (no LiDAR)", color=CYAN, fontsize=9)
    lx, ly = lodge.x, lodge.y
    ax.plot(lx, ly, marker="*", ms=18, mfc=CYAN, mec="white", mew=0.8)
    ax.text(lx + 900, ly, "Emerald Lake Lodge", color=CYAN, fontsize=10, fontweight="bold")
    near = tiles[0]
    ax.plot([lx, near["poly"].centroid.x], [ly, near["poly"].centroid.y],
            color=AMBER, lw=1.2, ls=":")
    midx, midy = (lx + near["poly"].centroid.x) / 2, (ly + near["poly"].centroid.y) / 2
    ax.text(midx, midy, f'nearest LiDAR tile\n{near["tile"]} - {near["dist_km"]} km',
            color=AMBER, fontsize=8.5, ha="center",
            path_effects=[pe.withStroke(linewidth=3, foreground=DARK)])
    ax.set_xlim(lx - 62000, lx + 38000)
    ax.set_ylim(ly - 42000, ly + 42000)
    style_ax(ax, "LIDAR COVERAGE AUDIT - EMERALD LAKE LODGE",
             "green = LidarBC 1:20k DEM tiles (2015/2018) - dashed cyan = scene AOI - "
             "CanElevation point clouds: 0 within 55 km - HRDEM real coverage: gap at site")
    ax.set_xticks([]); ax.set_yticks([])
    save_fig(fig, RENDERS / "00_coverage_audit.png")


# ---------------------------------------------------------------- data
def stage_data():
    print("== stage data ==")
    cop_tif = DATA / "emerald_cop30_utm11.tif"
    if not cop_tif.exists():
        print("reading COP30 window …")
        z, valid, tr, _mask = read_window(COP30_URL, cop_tif, box_utm(), 30.0)
        print(f"  COP30 {z.shape}, valid {valid:.3f}, z {z.min():.0f}-{z.max():.0f} m")
    else:
        print("  COP30 exists, skipping")

    ctx_tif = DATA / "lidarbc_082n018_context_2m.tif"
    redo_ctx = ctx_tif.exists()
    if redo_ctx:
        with rasterio.open(ctx_tif) as src:
            if np.isfinite(src.read(1)).any():
                redo_ctx = False
            else:
                ctx_tif.unlink()
    if not ctx_tif.exists():
        # valid-data-aware crop: nearest 4 km window to the lodge inside the tile
        lx, ly = utm_of(LODGE["lat"], LODGE["lon"])
        env = rasterio.Env(
            GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
            CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
            GDAL_HTTP_MAX_RETRY="3",
            GDAL_HTTP_RETRY_DELAY="2",
        )
        with env, rasterio.open(LIDARBC_TILE_URL) as src:
            oh, ow = src.height // 25, src.width // 25
            ov = src.read(1, out_shape=(oh, ow), resampling=Resampling.bilinear, masked=True)
            valid = ~np.ma.getmaskarray(ov)
            rows, cols = np.where(valid)
            if len(rows) == 0:
                raise RuntimeError("082n018 tile appears empty at overview level")
            sr, sc = src.height / oh, src.width / ow
            # valid pixel closest to lodge
            pts_x = src.transform.c + (cols + 0.5) * sc * abs(src.res[0])
            pts_y = src.transform.f - (rows + 0.5) * sr * abs(src.res[0])
            d2 = (pts_x - lx) ** 2 + (pts_y - ly) ** 2
            i = int(np.argmin(d2))
            cx, cy = float(pts_x[i]), float(pts_y[i])
            half = 2100.0
            ctx_box = (cx - half, cy - half, cx + half, cy + half)
            print(f"  nearest valid data {math.hypot(cx - lx, cy - ly) / 1000:.1f} km from lodge")
        print("reading LidarBC 082n018 context window …")
        z, valid_f, tr, mask = read_window(LIDARBC_TILE_URL, ctx_tif, ctx_box, 2.0)
        np.savez_compressed(DATA / "lidarbc_082n018_context_mask.npz", mask=mask)
        print(f"  context {z.shape}, valid {valid_f:.3f}, z {z.min():.0f}-{z.max():.0f} m")
    else:
        print("  context exists, skipping")

    if not (IMG / "esri_world_utm11.png").exists():
        print("fetching ESRI World Imagery …")
        fetch_imagery()
    else:
        print("  imagery exists, skipping")
    print("data stage done")


# ---------------------------------------------------------------- renders
def stage_renders():
    print("== stage renders ==")
    with rasterio.open(DATA / "emerald_cop30_utm11.tif") as src:
        dem = src.read(1).astype(np.float32)
        transform = src.transform
    res = float(transform.a)
    shape = dem.shape
    h_m, w_m = shape[0] * res, shape[1] * res
    extent = [0, w_m, 0, h_m]
    print(f"  grid {shape}, scene {w_m:.0f} x {h_m:.0f} m")

    shade = multishade(dem, res)
    lrm = ndimage.gaussian_filter(dem, 1.0) - ndimage.gaussian_filter(dem, 300.0 / res)
    src_note = "Copernicus DEM GLO-30 (30 m radar) - NO public LiDAR at this site"

    fig, ax = plt.subplots(figsize=(14, 14 * h_m / w_m), dpi=170)
    fig.patch.set_facecolor(DARK)
    ax.imshow(shade, cmap="gray", origin="upper", extent=extent)
    style_ax(ax, "EMERALD LAKE - multidirectional hillshade", src_note)
    mark_sites(ax, transform, shape, extent)
    save_fig(fig, RENDERS / "01_hillshade_multidir.png")

    fig, ax = plt.subplots(figsize=(14, 14 * h_m / w_m), dpi=170)
    fig.patch.set_facecolor(DARK)
    ax.imshow(shade, cmap="gray", origin="upper", extent=extent)
    ax.imshow(np.clip(lrm, -12, 12) / 24 + 0.5, cmap="RdBu_r", alpha=0.45,
              origin="upper", extent=extent)
    style_ax(ax, "EMERALD LAKE - local relief model (coarse 300 m)",
             "band-pass gauss(1 px) - gauss(300 m), clip +/-12 m - " + src_note)
    mark_sites(ax, transform, shape, extent)
    save_fig(fig, RENDERS / "02_lrm_coarse.png")

    zmin, zmax = np.percentile(dem, [1, 99.3])
    fig, ax = plt.subplots(figsize=(14, 14 * h_m / w_m), dpi=170)
    fig.patch.set_facecolor(DARK)
    hypso = plt.get_cmap("gist_earth")((dem - zmin) / (zmax - zmin))[..., :3]
    ax.imshow(np.clip(hypso * (0.35 + 0.85 * shade[..., None]), 0, 1), origin="upper", extent=extent)
    style_ax(ax, "EMERALD LAKE - hypsometric tint x hillshade",
             f"elevation {zmin:.0f}-{zmax:.0f} m - " + src_note)
    mark_sites(ax, transform, shape, extent)
    save_fig(fig, RENDERS / "04_hypso_hillshade.png")

    # nearest-LiDAR context panel (082n018, nearest valid data ~35.6 km S)
    with rasterio.open(DATA / "lidarbc_082n018_context_2m.tif") as src:
        ctx = src.read(1).astype(np.float32)
    mask = np.load(DATA / "lidarbc_082n018_context_mask.npz")["mask"]
    cres = 2.0
    cshape = ctx.shape
    ch_m, cw_m = cshape[0] * cres, cshape[1] * cres
    cextent = [0, cw_m, 0, ch_m]
    cshade = multishade(ctx, cres) * (0.12 + 0.88 * ndimage.gaussian_filter(mask.astype(float), 2))
    clrm = ndimage.gaussian_filter(ctx, 1.0) - ndimage.gaussian_filter(ctx, 150.0 / cres)
    fig, ax = plt.subplots(figsize=(12, 12 * ch_m / cw_m), dpi=170)
    fig.patch.set_facecolor(DARK)
    ax.imshow(cshade, cmap="gray", origin="upper", extent=cextent)
    lrm_rgba = plt.get_cmap("RdBu_r")(np.clip(clrm, -8, 8) / 16 + 0.5)
    lrm_rgba[..., 3] = 0.4 * mask
    ax.imshow(lrm_rgba, origin="upper", extent=cextent, interpolation="none")
    style_ax(ax, "NEAREST REAL LiDAR - LidarBC 082n018",
             "1 m LiDAR DEM (2015 Kootenay flight) - nearest valid data 35.6 km S of lodge - "
             "dimmed zone = beyond flight edge - what the basin WOULD look like if flown")
    save_fig(fig, RENDERS / "03_nearest_lidar_context.png")

    summary = {
        "site": LODGE, "peaks": PEAKS,
        "box_latlon": {"S": S, "N": N, "W": W, "E": E}, "box_utm": box_utm(),
        "epsg": EPSG, "grid_shape": list(shape), "res_m": res,
        "scene_size_m": [w_m, h_m],
        "elevation_range_m": [float(dem.min()), float(dem.max())],
        "surface_source": "Copernicus DEM GLO-30 (30 m) - no public LiDAR at site",
        "lidar_context": "LidarBC 082n018 1 m DEM; tile edge 26.7 km S, nearest valid data 35.6 km S (context artifact)",
        "coverage": "see coverage_report.json",
    }
    (ROOT / "emerald_summary.json").write_text(json.dumps(summary, indent=2))
    print("renders stage done")


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    if stage in ("coverage", "all"):
        stage_coverage()
    if stage in ("data", "all"):
        stage_data()
    if stage in ("renders", "all"):
        stage_renders()
