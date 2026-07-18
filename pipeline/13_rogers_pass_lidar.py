# 13 - Rogers Pass corridor LiDAR-derived DEM artifact.
#
# LidarBC has 1 m DEM/DSM coverage near Rogers Pass, but the CGNDB point for
# Rogers Pass National Historic Site is west of the nearest public tile. This
# script renders the nearest covered corridor east of the pass from the 2015
# LidarBC DEM tile so trail/rail-grade visibility can be inspected honestly.
#
# Usage:
#   python pipeline/13_rogers_pass_lidar.py
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import numpy as np
import rasterio
from PIL import Image
from PIL.PngImagePlugin import PngInfo
from pyproj import Transformer
from rasterio.windows import Window
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "images"
SUMMARY = ROOT / "data" / "rogers_pass_lidar.json"

SITE = {
    "name": "Rogers Pass National Historic Site of Canada",
    "lat": 51.294444,
    "lon": -117.516670,
    "source": "CGNDB public place coordinate",
}

DEM_URL = (
    "https://nrs.objectstore.gov.bc.ca/gdwuts/082/082n/2015/dem/"
    "bc_082n024_xli1m_utm11_2015.tif"
)
DSM_URL = (
    "https://nrs.objectstore.gov.bc.ca/gdwuts/082/082n/2015/dsm/"
    "bc_082n024_xli1m_utm11_2015_dsm.tif"
)

# Nearest usable 1 m DEM tile is east of the CGNDB point. The script chooses the
# nearest full-size crop inside the tile's valid-data mask at runtime.
FOCUS_UTM = {
    "epsg": 2955,
    "width_m": 3200,
    "height_m": 2200,
}


def earth_url(lat, lon, eye_m=3500, tilt=35):
    return (f"https://earth.google.com/web/@{lat:.6f},{lon:.6f},"
            f"{eye_m:.0f}a,{eye_m * 1.6:.0f}d,{tilt}y,0h,0t,0r")


def fill_nodata(arr):
    z = arr.filled(np.nan).astype(np.float32) if np.ma.isMaskedArray(arr) else arr.astype(np.float32)
    bad = ~np.isfinite(z)
    if bad.any() and not bad.all():
        idx = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True)
        z = z[tuple(idx)]
    elif bad.all():
        z = np.zeros_like(z, dtype=np.float32)
    return z


def hillshade(z, res, az=315, alt=40, ve=1.8, smooth=1.0):
    az, alt = np.radians(az), np.radians(alt)
    gy, gx = np.gradient(ndimage.gaussian_filter(z, smooth) * ve, res)
    slope = np.pi / 2 - np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    return np.clip(
        np.sin(alt) * np.sin(slope)
        + np.cos(alt) * np.cos(slope) * np.cos((az - np.pi / 2) - aspect),
        0,
        1,
    )


def multishade(z, res):
    return np.mean([hillshade(z, res, az=a) for a in (225, 270, 315, 360)], axis=0)


def pick_nearest_valid_focus(src):
    site_to_utm = Transformer.from_crs("EPSG:4326", src.crs, always_xy=True)
    site_e, site_n = site_to_utm.transform(SITE["lon"], SITE["lat"])
    site_row, site_col = src.index(site_e, site_n)

    over_h = max(1, src.height // 20)
    over_w = max(1, src.width // 20)
    mask = src.read_masks(1, out_shape=(over_h, over_w)) > 0
    rows, cols = np.where(mask)
    if len(rows) == 0:
        cx, cy = src.xy(src.height // 2, src.width // 2)
        return float(cx), float(cy), 0.0, {
            "selection": "tile center; no valid DEM pixels were found in overview mask",
            "site_easting": float(site_e),
            "site_northing": float(site_n),
        }

    scale_r = src.height / mask.shape[0]
    scale_c = src.width / mask.shape[1]
    row_min = float(rows.min() * scale_r)
    row_max = float((rows.max() + 1) * scale_r)
    col_min = float(cols.min() * scale_c)
    col_max = float((cols.max() + 1) * scale_c)

    half_w = FOCUS_UTM["width_m"] / (2 * abs(src.res[0]))
    half_h = FOCUS_UTM["height_m"] / (2 * abs(src.res[1]))
    if col_max - col_min > half_w * 2:
        focus_col = float(np.clip(site_col, col_min + half_w, col_max - half_w))
    else:
        focus_col = (col_min + col_max) / 2
    if row_max - row_min > half_h * 2:
        focus_row = float(np.clip(site_row, row_min + half_h, row_max - half_h))
    else:
        focus_row = (row_min + row_max) / 2

    focus_e, focus_n = src.xy(focus_row, focus_col)
    distance_to_valid_m = math.hypot((focus_col - site_col) * abs(src.res[0]), (focus_row - site_row) * abs(src.res[1]))
    return float(focus_e), float(focus_n), float(distance_to_valid_m), {
        "selection": "nearest full-size crop constrained to DEM valid-data overview mask",
        "site_easting": float(site_e),
        "site_northing": float(site_n),
        "site_row_col": [int(site_row), int(site_col)],
        "overview_shape": [int(mask.shape[0]), int(mask.shape[1])],
        "valid_overview_fraction": round(float(mask.mean()), 4),
        "valid_overview_row_range": [int(rows.min()), int(rows.max())],
        "valid_overview_col_range": [int(cols.min()), int(cols.max())],
        "focus_row_col": [round(focus_row, 1), round(focus_col, 1)],
    }


def read_window():
    with rasterio.Env(
        GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
        GDAL_HTTP_MAX_RETRY="3",
        GDAL_HTTP_RETRY_DELAY="2",
    ):
        with rasterio.open(DEM_URL) as src:
            cx, cy, distance_to_valid_m, focus_selection = pick_nearest_valid_focus(src)
            row, col = src.index(cx, cy)
            half_w = int(FOCUS_UTM["width_m"] / (2 * abs(src.res[0])))
            half_h = int(FOCUS_UTM["height_m"] / (2 * abs(src.res[1])))
            win = Window(col - half_w, row - half_h, half_w * 2, half_h * 2)
            win = win.intersection(Window(0, 0, src.width, src.height)).round_offsets().round_lengths()
            arr = src.read(1, window=win, masked=True)
            valid_fraction = 1.0 - float(np.ma.getmaskarray(arr).mean())
            bounds = rasterio.windows.bounds(win, src.transform)
            return fill_nodata(arr), src.crs, src.res[0], bounds, src.bounds, cx, cy, distance_to_valid_m, valid_fraction, focus_selection


def stamp(path, title, lat, lon):
    with Image.open(path) as opened:
        im = opened.copy()
    meta = PngInfo()
    for k, v in [
        ("SiteName", SITE["name"]),
        ("Lat", f"{lat}"),
        ("Lon", f"{lon}"),
        ("GoogleEarthURL", earth_url(lat, lon)),
        ("Artifact", title),
        ("DataProduct", "LidarBC 1 m DEM derived from LiDAR; not raw point cloud"),
        ("Caveat", "nearest covered Rogers Pass corridor, east of CGNDB point"),
    ]:
        meta.add_text(k, v)
    im.save(path, pnginfo=meta)


def render():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dem, crs, res, bounds, tile_bounds, focus_e, focus_n, distance_to_valid_m, valid_fraction, focus_selection = read_window()
    res = abs(float(res))
    shade = multishade(dem, res)
    lrm = ndimage.gaussian_filter(dem, max(1.0 / res, 1)) - ndimage.gaussian_filter(dem, max(35.0 / res, 1))
    lrm_clip = np.clip(lrm, -3.0, 3.0) / 6.0 + 0.5

    tr_to_ll = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    center_lon, center_lat = tr_to_ll.transform(focus_e, focus_n)
    site_to_utm = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    site_e, site_n = site_to_utm.transform(SITE["lon"], SITE["lat"])
    dx = max(tile_bounds.left - site_e, 0, site_e - tile_bounds.right, 0)
    dy = max(tile_bounds.bottom - site_n, 0, site_n - tile_bounds.top, 0)
    distance_to_tile_m = math.hypot(dx, dy)

    width_m = dem.shape[1] * res
    height_m = dem.shape[0] * res
    extent = [0, width_m, 0, height_m]

    closeup = OUT_DIR / "rogers_pass_lidar_dem_closeup.png"
    fig, ax = plt.subplots(figsize=(14, 14 * height_m / width_m), dpi=180)
    fig.patch.set_facecolor("#0d1117")
    ax.imshow(shade, cmap="gray", origin="upper", extent=extent)
    ax.imshow(lrm_clip, cmap="RdBu_r", origin="upper", alpha=0.38, extent=extent)
    ax.text(
        0.03,
        0.95,
        "ROGERS PASS CORRIDOR - LidarBC 1 m DEM / local relief",
        transform=ax.transAxes,
        va="top",
        ha="left",
        color="#f0f6fc",
        fontsize=12,
        fontweight="bold",
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )
    ax.text(
        0.03,
        0.88,
        "Nearest covered tile is east of the CGNDB Rogers Pass point; inspect linear benches, cuts, and trail/rail-grade traces.",
        transform=ax.transAxes,
        va="top",
        ha="left",
        color="#ffd166",
        fontsize=9.5,
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    plt.tight_layout(pad=0)
    plt.savefig(closeup, facecolor="#0d1117", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    stamp(closeup, "Rogers Pass LidarBC DEM/LRM close-up", center_lat, center_lon)

    lrm_path = OUT_DIR / "rogers_pass_lidar_lrm.png"
    fig, ax = plt.subplots(figsize=(14, 14 * height_m / width_m), dpi=180)
    fig.patch.set_facecolor("#0d1117")
    ax.imshow(lrm, cmap="RdBu_r", origin="upper", vmin=-3, vmax=3, extent=extent)
    ax.text(
        0.03,
        0.95,
        "ROGERS PASS CORRIDOR - LRM only (coarse 35 m)",
        transform=ax.transAxes,
        va="top",
        ha="left",
        color="#f0f6fc",
        fontsize=12,
        fontweight="bold",
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    plt.tight_layout(pad=0)
    plt.savefig(lrm_path, facecolor="#0d1117", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    stamp(lrm_path, "Rogers Pass LRM-only artifact", center_lat, center_lon)

    hero = OUT_DIR / "rogers_pass_lidar_hero.png"
    imgs = [Image.open(closeup).convert("RGB"), Image.open(lrm_path).convert("RGB")]
    panels = []
    for im in imgs:
        im.thumbnail((1000, 720), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (1000, 720), "#0d1117")
        canvas.paste(im, ((1000 - im.width) // 2, (720 - im.height) // 2))
        panels.append(canvas)
    combined = Image.new("RGB", (2000, 720), "#0d1117")
    combined.paste(panels[0], (0, 0))
    combined.paste(panels[1], (1000, 0))
    combined.save(hero, quality=94)
    stamp(hero, "Rogers Pass LidarBC hero artifact", center_lat, center_lon)

    payload = {
        "site": SITE,
        "coverage_result": "CGNDB point has no direct LidarBC point-cloud/DEM hit; nearest LidarBC 1 m DEM tile is east of the pass.",
        "dem_url": DEM_URL,
        "dsm_url": DSM_URL,
        "tile": "082n024",
        "year": 2015,
        "projection": str(crs),
        "focus_center": {
            "lat": center_lat,
            "lon": center_lon,
            "easting": focus_e,
            "northing": focus_n,
        },
        "focus_bounds_utm": [float(v) for v in bounds],
        "focus_selection": focus_selection,
        "window_shape": list(dem.shape),
        "valid_fraction_before_fill": round(valid_fraction, 4),
        "resolution_m": res,
        "approx_distance_from_cgndb_point_to_tile_west_edge_m": round(float(distance_to_tile_m), 1),
        "approx_distance_from_cgndb_point_to_selected_valid_crop_m": round(float(distance_to_valid_m), 1),
        "outputs": {
            "hero": str(hero),
            "closeup": str(closeup),
            "lrm": str(lrm_path),
        },
        "caveat": "LiDAR-derived DEM artifact near Rogers Pass corridor; not raw point cloud and not centered on the CGNDB point.",
        "sources": {
            "LidarBC": "https://lidar.gov.bc.ca/",
            "Geo.ca LidarBC metadata": "https://app.geo.ca/en-ca/map-browser/record/d08b2795-d192-4377-8056-eccef50296e6",
            "CGNDB": "https://geogratis.gc.ca/services/geoname/en/geonames.json",
        },
    }
    SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    render()
