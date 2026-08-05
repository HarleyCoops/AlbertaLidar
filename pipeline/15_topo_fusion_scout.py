# 15 - Topo fusion scout.
#
# Combines existing LidarBC DEM crops with official BC topo vectors and derived
# creek/ridgeline rasters. Outputs are terrain-context artifacts for Hope,
# Castlegar, and Fort Langley; they are not archaeological confirmations.
#
# Usage:
#   python pipeline/15_topo_fusion_scout.py
import json
import math
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import numpy as np
import rasterio
import requests
from PIL import Image, ImageDraw
from PIL.PngImagePlugin import PngInfo
from pyproj import Transformer
from rasterio.windows import from_bounds
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
SCOUT = ROOT / "data" / "landform_scout.json"
SUMMARY = ROOT / "data" / "topo_fusion_scout.json"
OUT_DIR = ROOT / "docs" / "images"

TARGET_NAMES = {
    "Hope",
    "Castlegar",
    "Fort Langley National Historic Site of Canada",
}

BCGW_WFS = "https://openmaps.gov.bc.ca/geo/pub/wfs"
TOPO_LAYERS = {
    "streams": {
        "type_name": "pub:WHSE_BASEMAPPING.FWA_STREAM_NETWORKS_SP",
        "label": "Freshwater Atlas streams",
        "color": "#00e5ff",
        "linewidth": 1.2,
        "count": 700,
    },
    "roads": {
        "type_name": "pub:WHSE_BASEMAPPING.DRA_DGTL_ROAD_ATLAS_MPAR_SP",
        "label": "Digital Road Atlas roads",
        "color": "#ffd166",
        "linewidth": 0.8,
        "count": 900,
    },
    "contours": {
        "type_name": "pub:WHSE_BASEMAPPING.TRIM_CONTOUR_LINES",
        "label": "TRIM contour lines",
        "color": "#d0d7de",
        "linewidth": 0.35,
        "count": 700,
    },
}


def slugify(value):
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def earth_url(lat, lon, eye_m=2600, tilt=35):
    return (f"https://earth.google.com/web/@{lat:.6f},{lon:.6f},"
            f"{eye_m:.0f}a,{eye_m * 1.6:.0f}d,{tilt}y,0h,0t,0r")


def fill_nodata(masked):
    z = masked.filled(np.nan).astype(np.float32) if np.ma.isMaskedArray(masked) else masked.astype(np.float32)
    bad = ~np.isfinite(z)
    if bad.any() and not bad.all():
        idx = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True)
        z = z[tuple(idx)]
    elif bad.all():
        z = np.zeros_like(z, dtype=np.float32)
    return z


def normalize(values, valid=None):
    arr = np.asarray(values, dtype=np.float32)
    mask = np.isfinite(arr) if valid is None else (valid & np.isfinite(arr))
    out = np.zeros(arr.shape, dtype=np.float32)
    if not mask.any():
        return out
    lo, hi = np.nanpercentile(arr[mask], [2, 98])
    if not np.isfinite(lo) or not np.isfinite(hi) or hi <= lo:
        return out
    out[mask] = np.clip((arr[mask] - lo) / (hi - lo), 0, 1)
    return out


def hillshade(z, res, az=315, alt=42, ve=1.5, smooth=1.0):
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


def derive_landform_rasters(dem, res, valid=None):
    """Return normalized creek and ridge likelihood rasters from a DEM."""
    valid = np.ones(dem.shape, dtype=bool) if valid is None else valid.astype(bool)
    sigma_fine = max(1.2 / res, 1)
    sigma_coarse = max(36.0 / res, 1)
    smooth = ndimage.gaussian_filter(dem, sigma_fine)
    broad = ndimage.gaussian_filter(dem, sigma_coarse)
    tpi = smooth - broad
    lap = ndimage.gaussian_laplace(dem, sigma=max(2.2 / res, 1))
    gy, gx = np.gradient(smooth, res)
    slope = np.hypot(gx, gy)

    low_slope = 1 - normalize(slope, valid)
    creek_score = normalize((-tpi) + normalize(lap, valid) * np.nanstd(tpi[valid]), valid)
    ridge_score = normalize(tpi + normalize(-lap, valid) * np.nanstd(tpi[valid]), valid)

    creek_mask = creek_score > np.nanpercentile(creek_score[valid], 92) if valid.any() else np.zeros_like(valid)
    ridge_mask = ridge_score > np.nanpercentile(ridge_score[valid], 92) if valid.any() else np.zeros_like(valid)
    creek_mask &= valid
    ridge_mask &= valid
    return {
        "creek_score": creek_score,
        "ridge_score": ridge_score,
        "creek_mask": ndimage.binary_opening(creek_mask, iterations=1),
        "ridge_mask": ndimage.binary_opening(ridge_mask, iterations=1),
        "low_slope": low_slope,
        "tpi": tpi.astype(np.float32),
    }


def read_dem_crop(item):
    bounds = item["focus_bounds_utm"]
    with rasterio.Env(
        GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
        GDAL_HTTP_CONNECTTIMEOUT="10",
        GDAL_HTTP_TIMEOUT="45",
        GDAL_HTTP_MAX_RETRY="2",
        GDAL_HTTP_RETRY_DELAY="1",
    ):
        with rasterio.open(item["dem_url"]) as src:
            win = from_bounds(*bounds, transform=src.transform).round_offsets().round_lengths()
            arr = src.read(1, window=win, masked=True)
            actual_bounds = rasterio.windows.bounds(win, src.transform)
            valid = ~np.ma.getmaskarray(arr)
            return {
                "dem": fill_nodata(arr),
                "valid": valid,
                "crs": src.crs,
                "res": abs(float(src.res[0])),
                "bounds": tuple(float(v) for v in actual_bounds),
            }


def crop_bbox_lonlat(bounds, crs):
    left, bottom, right, top = bounds
    tr = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    points = [
        tr.transform(left, bottom),
        tr.transform(left, top),
        tr.transform(right, bottom),
        tr.transform(right, top),
    ]
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def query_wfs(layer, bbox_lonlat):
    params = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "GetFeature",
        "typeNames": layer["type_name"],
        "outputFormat": "json",
        "srsName": "EPSG:4326",
        "bbox": f"{bbox_lonlat[0]},{bbox_lonlat[1]},{bbox_lonlat[2]},{bbox_lonlat[3]},EPSG:4326",
        "count": str(layer["count"]),
    }
    last_error = None
    for _ in range(2):
        try:
            r = requests.get(BCGW_WFS, params=params, timeout=18)
            r.raise_for_status()
            data = r.json()
            return data.get("features", []), None
        except (requests.RequestException, ValueError) as exc:
            last_error = str(exc)
    return [], last_error


def iter_feature_lines(feature):
    geom = feature.get("geometry") or {}
    gtype = geom.get("type")
    coords = geom.get("coordinates") or []
    if gtype == "LineString":
        yield coords
    elif gtype == "MultiLineString":
        yield from coords


def line_to_plot_coords(coords, crs, bounds):
    tr = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    left, bottom, _, _ = bounds
    xs = []
    ys = []
    for point in coords:
        lon, lat = point[0], point[1]
        x, y = tr.transform(lon, lat)
        xs.append(x - left)
        ys.append(y - bottom)
    return xs, ys


def fetch_topo_layers(bounds, crs):
    bbox_lonlat = crop_bbox_lonlat(bounds, crs)
    layers = {}
    diagnostics = {}
    for key, layer in TOPO_LAYERS.items():
        features, error = query_wfs(layer, bbox_lonlat)
        layers[key] = features
        diagnostics[key] = {
            "label": layer["label"],
            "feature_count": len(features),
            "error": error,
            "type_name": layer["type_name"],
        }
    return layers, diagnostics, bbox_lonlat


def plot_vector_layer(ax, features, layer, crs, bounds):
    drawn = 0
    for feature in features:
        for coords in iter_feature_lines(feature):
            if len(coords) < 2:
                continue
            xs, ys = line_to_plot_coords(coords, crs, bounds)
            ax.plot(
                xs,
                ys,
                color=layer["color"],
                linewidth=layer["linewidth"],
                alpha=0.9,
                solid_capstyle="round",
                path_effects=[pe.withStroke(linewidth=layer["linewidth"] + 1.6, foreground="#0d1117")],
            )
            drawn += 1
    return drawn


def masked_overlay(score, valid, color):
    rgba = np.zeros((*score.shape, 4), dtype=np.float32)
    rgb = tuple(int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    for idx, val in enumerate(rgb):
        rgba[..., idx] = val
    rgba[..., 3] = np.where(valid, np.clip((score - 0.55) / 0.45, 0, 1) * 0.72, 0)
    return rgba


def render_item(item):
    crop = read_dem_crop(item)
    dem = crop["dem"]
    valid = crop["valid"]
    res = crop["res"]
    bounds = crop["bounds"]
    crs = crop["crs"]
    width_m = dem.shape[1] * res
    height_m = dem.shape[0] * res
    extent = [0, width_m, 0, height_m]

    shade = multishade(dem, res)
    lrm = ndimage.gaussian_filter(dem, max(1.2 / res, 1)) - ndimage.gaussian_filter(dem, max(28.0 / res, 1))
    rasters = derive_landform_rasters(dem, res, valid)
    topo_layers, diagnostics, bbox_lonlat = fetch_topo_layers(bounds, crs)

    name = item["candidate"]["name"]
    slug = slugify(name)
    out = OUT_DIR / f"topo_fusion_{slug}.png"
    fig, axes = plt.subplots(1, 2, figsize=(16, 8), dpi=180)
    fig.patch.set_facecolor("#0d1117")
    for ax in axes:
        ax.set_facecolor("#0d1117")
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)

    alpha = ndimage.binary_erosion(valid, iterations=1).astype(float)
    axes[0].imshow(shade, cmap="gray", origin="upper", extent=extent, alpha=alpha)
    axes[0].imshow(np.clip(lrm, -2.0, 2.0), cmap="RdBu_r", origin="upper", extent=extent, alpha=alpha * 0.26)
    drawn_counts = {}
    for key in ("contours", "streams", "roads"):
        drawn_counts[key] = plot_vector_layer(axes[0], topo_layers[key], TOPO_LAYERS[key], crs, bounds)
    axes[0].set_xlim(0, width_m)
    axes[0].set_ylim(0, height_m)
    axes[0].text(
        0.025,
        0.96,
        f"{name} - official topo overlay",
        transform=axes[0].transAxes,
        va="top",
        ha="left",
        color="#f0f6fc",
        fontsize=10.5,
        fontweight="bold",
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )
    axes[0].text(
        0.025,
        0.90,
        "cyan streams | amber roads | gray contours",
        transform=axes[0].transAxes,
        va="top",
        ha="left",
        color="#ffd166",
        fontsize=8.8,
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )

    axes[1].imshow(shade, cmap="gray", origin="upper", extent=extent, alpha=alpha)
    axes[1].imshow(masked_overlay(rasters["creek_score"], valid, "#00e5ff"), origin="upper", extent=extent)
    axes[1].imshow(masked_overlay(rasters["ridge_score"], valid, "#ff4d8d"), origin="upper", extent=extent)
    axes[1].set_xlim(0, width_m)
    axes[1].set_ylim(0, height_m)
    axes[1].text(
        0.025,
        0.96,
        "derived LiDAR landforms",
        transform=axes[1].transAxes,
        va="top",
        ha="left",
        color="#f0f6fc",
        fontsize=10.5,
        fontweight="bold",
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )
    axes[1].text(
        0.025,
        0.90,
        "cyan creek/trough likelihood | magenta ridge/crest likelihood",
        transform=axes[1].transAxes,
        va="top",
        ha="left",
        color="#ffd166",
        fontsize=8.8,
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )

    plt.tight_layout(pad=0.05)
    plt.savefig(out, facecolor="#0d1117", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    stamp_png(out, item, f"Topo fusion {name}")

    return {
        "candidate": item["candidate"],
        "dem_url": item["dem_url"],
        "output": str(out),
        "focus": item["focus"],
        "crs": str(crs),
        "resolution_m": res,
        "bounds_utm": [float(v) for v in bounds],
        "bbox_lonlat": [float(v) for v in bbox_lonlat],
        "valid_fraction": round(float(valid.mean()), 4),
        "topo_layers": diagnostics,
        "drawn_line_counts": drawn_counts,
        "derived": {
            "creek_pixels": int(rasters["creek_mask"].sum()),
            "ridge_pixels": int(rasters["ridge_mask"].sum()),
        },
    }


def stamp_png(path, item, title):
    with Image.open(path) as opened:
        im = opened.copy()
    meta = PngInfo()
    for key, value in [
        ("Artifact", title),
        ("SiteName", item["candidate"]["name"]),
        ("Lat", f"{item['focus']['lat']}"),
        ("Lon", f"{item['focus']['lon']}"),
        ("GoogleEarthURL", earth_url(item["focus"]["lat"], item["focus"]["lon"])),
        ("DataProduct", "LidarBC DEM + BC Geographic Warehouse WFS vectors"),
        ("Caveat", "terrain context only; not an archaeological confirmation"),
    ]:
        meta.add_text(key, value)
    im.save(path, pnginfo=meta)


def build_contact_sheet(items):
    panels = []
    for item in items:
        im = Image.open(item["output"]).convert("RGB")
        im.thumbnail((760, 380), Image.Resampling.LANCZOS)
        panel = Image.new("RGB", (780, 430), "#0d1117")
        panel.paste(im, ((780 - im.width) // 2, 8))
        draw = ImageDraw.Draw(panel)
        draw.text((14, 392), item["candidate"]["name"][:60], fill="#f0f6fc")
        topo = item["topo_layers"]
        subtitle = f"streams {topo['streams']['feature_count']} | roads {topo['roads']['feature_count']} | contours {topo['contours']['feature_count']}"
        draw.text((14, 410), subtitle, fill="#ffd166")
        panels.append(panel)

    cols = 1 if len(panels) == 1 else 2
    rows = math.ceil(len(panels) / cols)
    sheet = Image.new("RGB", (cols * 780, rows * 430 + 70), "#0d1117")
    draw = ImageDraw.Draw(sheet)
    draw.text((18, 16), "Topo fusion scout - official vectors + derived LiDAR landforms", fill="#f0f6fc")
    draw.text((18, 40), "Context only: cyan streams/creeks, magenta ridges, amber roads, gray contours.", fill="#ffd166")
    for idx, panel in enumerate(panels):
        sheet.paste(panel, ((idx % cols) * 780, 70 + (idx // cols) * 430))
    out = OUT_DIR / "topo_fusion_hero.png"
    sheet.save(out, quality=94)
    return out


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    source = json.loads(SCOUT.read_text(encoding="utf-8"))
    targets = [
        item for item in source["rendered"]
        if item["candidate"]["name"] in TARGET_NAMES
    ]
    rendered = []
    for item in targets:
        print(f"rendering {item['candidate']['name']}", flush=True)
        rendered.append(render_item(item))
    hero = build_contact_sheet(rendered)
    payload = {
        "purpose": "Overlay official BC topo vectors on existing LidarBC DEM crops and derive creek/ridge rasters from LiDAR terrain.",
        "caveat": "Terrain context only. Candidate interpretation still requires historic-map, field, or excavation corroboration.",
        "targets": sorted(TARGET_NAMES),
        "outputs": rendered,
        "hero": str(hero),
        "sources": {
            "LidarBC": "https://lidar.gov.bc.ca/",
            "BC Geographic Warehouse WFS": BCGW_WFS,
            "Freshwater Atlas streams": TOPO_LAYERS["streams"]["type_name"],
            "Digital Road Atlas roads": TOPO_LAYERS["roads"]["type_name"],
            "TRIM contour lines": TOPO_LAYERS["contours"]["type_name"],
        },
    }
    SUMMARY.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "rendered": [
            {
                "name": item["candidate"]["name"],
                "output": item["output"],
                "streams": item["topo_layers"]["streams"]["feature_count"],
                "roads": item["topo_layers"]["roads"]["feature_count"],
                "contours": item["topo_layers"]["contours"]["feature_count"],
                "creek_pixels": item["derived"]["creek_pixels"],
                "ridge_pixels": item["derived"]["ridge_pixels"],
            }
            for item in rendered
        ],
        "hero": str(hero),
        "summary": str(SUMMARY),
    }, indent=2))


if __name__ == "__main__":
    main()
