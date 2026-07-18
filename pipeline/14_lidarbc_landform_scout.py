# 14 - LidarBC landform scout.
#
# Finds public LiDAR-derived DEM coverage around passes, river forks, and
# valley towns, then renders only clean valid-data windows. Outputs are context
# artifacts for visual inspection, not archaeological confirmations.
#
# Usage:
#   python pipeline/14_lidarbc_landform_scout.py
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
from rasterio.windows import Window
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "images"
SUMMARY = ROOT / "data" / "landform_scout.json"

DEM_LAYER = "https://services6.arcgis.com/ubm4tcTYICKBpist/arcgis/rest/services/LiDAR_BC_S3_Public/FeatureServer/6/query"
POINT_CLOUD_LAYER = "https://services6.arcgis.com/ubm4tcTYICKBpist/arcgis/rest/services/LiDAR_BC_S3_Public/FeatureServer/4/query"

CANDIDATES = [
    {
        "name": "Fort Langley National Historic Site of Canada",
        "tag": "river valley / known historic place",
        "lat": 49.168056,
        "lon": -122.569440,
        "source": "CGNDB",
        "note": "Known historic place in the Fraser lowland; included as a data-quality control.",
    },
    {
        "name": "Hope",
        "tag": "river fork / valley",
        "lat": 49.380000,
        "lon": -121.441389,
        "source": "CGNDB",
        "note": "Fraser/Coquihalla valley junction.",
    },
    {
        "name": "Castlegar",
        "tag": "river fork / valley",
        "lat": 49.324444,
        "lon": -117.666944,
        "source": "CGNDB",
        "note": "Columbia/Kootenay confluence valley.",
    },
    {
        "name": "Golden",
        "tag": "river fork / valley",
        "lat": 51.297778,
        "lon": -116.964722,
        "source": "CGNDB",
        "note": "Columbia valley town at the Kicking Horse River junction.",
    },
    {
        "name": "Revelstoke",
        "tag": "river fork / valley",
        "lat": 50.998889,
        "lon": -118.195833,
        "source": "CGNDB",
        "note": "Columbia/Illecillewaet valley corridor.",
    },
    {
        "name": "Fernie",
        "tag": "valley",
        "lat": 49.504167,
        "lon": -115.062778,
        "source": "CGNDB",
        "note": "Elk River valley corridor.",
    },
    {
        "name": "Crowsnest Pass",
        "tag": "pass corridor",
        "lat": 49.628056,
        "lon": -114.675278,
        "source": "CGNDB",
        "note": "Rocky Mountain pass on the Alberta/BC boundary.",
    },
    {
        "name": "Eagle Pass",
        "tag": "pass corridor",
        "lat": 50.965278,
        "lon": -118.369444,
        "source": "CGNDB",
        "note": "Monashee pass corridor near Revelstoke.",
    },
    {
        "name": "Rogers Pass National Historic Site of Canada",
        "tag": "pass corridor",
        "lat": 51.294444,
        "lon": -117.516670,
        "source": "CGNDB",
        "note": "Named pass point; nearby public LiDAR DEM coverage is offset east.",
    },
    {
        "name": "Kicking Horse Pass",
        "tag": "pass corridor",
        "lat": 51.452778,
        "lon": -116.284720,
        "source": "CGNDB",
        "note": "Continental Divide pass and transport corridor.",
    },
]

WINDOW_M = 2600
MIN_VALID_FRACTION = 0.92
MAX_RENDERED = 4
MAX_DEM_RECORDS_PER_CANDIDATE = 4


def slugify(value):
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


def earth_url(lat, lon, eye_m=3200, tilt=35):
    return (f"https://earth.google.com/web/@{lat:.6f},{lon:.6f},"
            f"{eye_m:.0f}a,{eye_m * 1.6:.0f}d,{tilt}y,0h,0t,0r")


def query_layer(layer_url, candidate, bbox_deg=0.22, count=30):
    lon, lat = candidate["lon"], candidate["lat"]
    params = {
        "f": "json",
        "where": "1=1",
        "outFields": "*",
        "returnGeometry": "true",
        "geometry": f"{lon - bbox_deg},{lat - bbox_deg},{lon + bbox_deg},{lat + bbox_deg}",
        "geometryType": "esriGeometryEnvelope",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outSR": "4326",
        "resultRecordCount": str(count),
    }
    last_error = None
    for _ in range(2):
        try:
            r = requests.get(layer_url, params=params, timeout=8)
            r.raise_for_status()
            return r.json().get("features", []), None
        except requests.RequestException as exc:
            last_error = str(exc)
    return [], last_error


def fill_nodata(masked):
    z = masked.filled(np.nan).astype(np.float32) if np.ma.isMaskedArray(masked) else masked.astype(np.float32)
    bad = ~np.isfinite(z)
    if bad.any() and not bad.all():
        idx = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True)
        z = z[tuple(idx)]
    elif bad.all():
        z = np.zeros_like(z, dtype=np.float32)
    return z


def hillshade(z, res, az=315, alt=42, ve=1.6, smooth=1.0):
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


def feature_distance_m(feature, candidate):
    geometry = feature.get("geometry") or {}
    rings = geometry.get("rings") or []
    points = [pt for ring in rings for pt in ring]
    if not points:
        return float("inf")
    xs = [pt[0] for pt in points]
    ys = [pt[1] for pt in points]
    lon, lat = candidate["lon"], candidate["lat"]
    dx = max(min(xs) - lon, 0, lon - max(xs), 0)
    dy = max(min(ys) - lat, 0, lat - max(ys), 0)
    metres_per_lon = 111_320 * math.cos(math.radians(lat))
    metres_per_lat = 110_540
    return math.hypot(dx * metres_per_lon, dy * metres_per_lat)


def choose_clean_window(src, candidate):
    site_to_utm = Transformer.from_crs("EPSG:4326", src.crs, always_xy=True)
    site_e, site_n = site_to_utm.transform(candidate["lon"], candidate["lat"])
    site_row, site_col = src.index(site_e, site_n)

    over_h = max(1, src.height // 25)
    over_w = max(1, src.width // 25)
    mask = (src.read_masks(1, out_shape=(over_h, over_w)) > 0).astype(np.uint8)
    if mask.sum() == 0:
        return None

    scale_r = src.height / mask.shape[0]
    scale_c = src.width / mask.shape[1]
    win_h = max(1, int(round(WINDOW_M / (abs(src.res[1]) * scale_r))))
    win_w = max(1, int(round(WINDOW_M / (abs(src.res[0]) * scale_c))))
    if win_h >= mask.shape[0] or win_w >= mask.shape[1]:
        return None

    sat = np.pad(mask, ((1, 0), (1, 0)), mode="constant").cumsum(0).cumsum(1)
    sums = sat[win_h:, win_w:] - sat[:-win_h, win_w:] - sat[win_h:, :-win_w] + sat[:-win_h, :-win_w]
    fractions = sums / (win_h * win_w)
    ok = fractions >= MIN_VALID_FRACTION
    if not ok.any():
        return None

    site_over_row = site_row / scale_r
    site_over_col = site_col / scale_c
    centers_r = np.arange(fractions.shape[0]) + win_h / 2
    centers_c = np.arange(fractions.shape[1]) + win_w / 2
    rr, cc = np.meshgrid(centers_r, centers_c, indexing="ij")
    distances = np.hypot((rr - site_over_row) * scale_r, (cc - site_over_col) * scale_c)
    row_i, col_i = np.unravel_index(np.argmin(np.where(ok, distances, np.inf)), fractions.shape)

    native_row = (row_i + win_h / 2) * scale_r
    native_col = (col_i + win_w / 2) * scale_c
    center_e, center_n = src.xy(native_row, native_col)
    return {
        "center_e": float(center_e),
        "center_n": float(center_n),
        "distance_m": float(distances[row_i, col_i]),
        "overview_valid_fraction": float(fractions[row_i, col_i]),
        "site_easting": float(site_e),
        "site_northing": float(site_n),
        "site_row_col": [int(site_row), int(site_col)],
        "focus_row_col": [round(float(native_row), 1), round(float(native_col), 1)],
    }


def score_candidate(candidate):
    dem_features, dem_query_error = query_layer(DEM_LAYER, candidate)
    pc_features, pc_query_error = query_layer(POINT_CLOUD_LAYER, candidate, bbox_deg=0.08, count=10)
    scored = []
    if dem_query_error:
        scored.append({
            "candidate": candidate,
            "phase": "DEM index query",
            "error": dem_query_error,
        })
    if pc_query_error:
        scored.append({
            "candidate": candidate,
            "phase": "point-cloud index query",
            "error": pc_query_error,
        })
    dem_features = sorted(dem_features, key=lambda feature: feature_distance_m(feature, candidate))
    for feature in dem_features[:MAX_DEM_RECORDS_PER_CANDIDATE]:
        attr = feature.get("attributes", {})
        url = attr.get("s3Url")
        if not url:
            continue
        try:
            with rasterio.Env(
                GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
                GDAL_HTTP_CONNECTTIMEOUT="8",
                GDAL_HTTP_TIMEOUT="18",
                GDAL_HTTP_MAX_RETRY="2",
                GDAL_HTTP_RETRY_DELAY="1",
            ):
                with rasterio.open(url) as src:
                    pick = choose_clean_window(src, candidate)
                    if not pick:
                        continue
                    tr_to_ll = Transformer.from_crs(src.crs, "EPSG:4326", always_xy=True)
                    focus_lon, focus_lat = tr_to_ll.transform(pick["center_e"], pick["center_n"])
                    scored.append({
                        "candidate": candidate,
                        "dem": attr,
                        "dem_url": url,
                        "crs": str(src.crs),
                        "resolution_m": abs(float(src.res[0])),
                        "focus": {
                            "lat": float(focus_lat),
                            "lon": float(focus_lon),
                            "easting": pick["center_e"],
                            "northing": pick["center_n"],
                        },
                        "distance_from_named_point_m": pick["distance_m"],
                        "overview_valid_fraction": pick["overview_valid_fraction"],
                        "point_cloud_index_hits_near_named_point": len(pc_features),
                        "selection": pick,
                    })
        except Exception as exc:
            scored.append({
                "candidate": candidate,
                "dem": attr,
                "dem_url": url,
                "error": str(exc),
            })
    usable = [row for row in scored if "focus" in row]
    if not usable:
        return None, scored
    usable.sort(key=lambda row: (row["distance_from_named_point_m"], -row["overview_valid_fraction"]))
    return usable[0], scored


def read_crop(item):
    with rasterio.Env(
        GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
        GDAL_HTTP_MAX_RETRY="3",
        GDAL_HTTP_RETRY_DELAY="2",
    ):
        with rasterio.open(item["dem_url"]) as src:
            row, col = src.index(item["focus"]["easting"], item["focus"]["northing"])
            half = int(WINDOW_M / (2 * abs(src.res[0])))
            win = Window(col - half, row - half, half * 2, half * 2)
            win = win.intersection(Window(0, 0, src.width, src.height)).round_offsets().round_lengths()
            arr = src.read(1, window=win, masked=True)
            bounds = rasterio.windows.bounds(win, src.transform)
            valid = ~np.ma.getmaskarray(arr)
            return fill_nodata(arr), valid, abs(float(src.res[0])), bounds


def stamp_png(path, item, title):
    with Image.open(path) as opened:
        im = opened.copy()
    meta = PngInfo()
    for k, v in [
        ("Artifact", title),
        ("SiteName", item["candidate"]["name"]),
        ("Lat", f"{item['focus']['lat']}"),
        ("Lon", f"{item['focus']['lon']}"),
        ("GoogleEarthURL", earth_url(item["focus"]["lat"], item["focus"]["lon"])),
        ("DataProduct", "LidarBC 1 m DEM derived from LiDAR; context scout artifact"),
        ("Caveat", "context landform image; not an archaeological confirmation"),
    ]:
        meta.add_text(k, v)
    im.save(path, pnginfo=meta)


def render_item(item, rank):
    dem, valid, res, bounds = read_crop(item)
    shade = multishade(dem, res)
    lrm = ndimage.gaussian_filter(dem, max(1.2 / res, 1)) - ndimage.gaussian_filter(dem, max(28.0 / res, 1))

    alpha = ndimage.binary_erosion(valid, iterations=2).astype(float)
    width_m = dem.shape[1] * res
    height_m = dem.shape[0] * res
    extent = [0, width_m, 0, height_m]

    slug = slugify(item["candidate"]["name"])
    out_path = OUT_DIR / f"landform_scout_{rank:02d}_{slug}.png"
    fig, axes = plt.subplots(1, 2, figsize=(16, 8), dpi=180)
    fig.patch.set_facecolor("#0d1117")
    for ax in axes:
        ax.set_facecolor("#0d1117")
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)

    axes[0].imshow(shade, cmap="gray", origin="upper", extent=extent, alpha=alpha)
    axes[0].imshow(np.clip(lrm, -2.0, 2.0), cmap="RdBu_r", origin="upper", extent=extent, alpha=alpha * 0.36)
    axes[0].text(
        0.03,
        0.95,
        f"{item['candidate']['name']} - DEM + LRM context",
        transform=axes[0].transAxes,
        va="top",
        ha="left",
        color="#f0f6fc",
        fontsize=10.5,
        fontweight="bold",
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )
    axes[0].text(
        0.03,
        0.88,
        f"{item['candidate']['tag']} | focus {item['distance_from_named_point_m'] / 1000:.1f} km from named point",
        transform=axes[0].transAxes,
        va="top",
        ha="left",
        color="#ffd166",
        fontsize=9,
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )

    lrm_show = np.ma.array(lrm, mask=~valid)
    axes[1].imshow(lrm_show, cmap="RdBu_r", origin="upper", vmin=-2, vmax=2, extent=extent)
    axes[1].text(
        0.03,
        0.95,
        "LRM only - linear benches / cuts stand out here",
        transform=axes[1].transAxes,
        va="top",
        ha="left",
        color="#f0f6fc",
        fontsize=10.5,
        fontweight="bold",
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )

    plt.tight_layout(pad=0.05)
    plt.savefig(out_path, facecolor="#0d1117", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    stamp_png(out_path, item, f"Landform scout {item['candidate']['name']}")
    item["output"] = str(out_path)
    item["focus_bounds_utm"] = [float(v) for v in bounds]
    item["valid_fraction_render_window"] = round(float(valid.mean()), 4)
    return out_path


def build_contact_sheet(rendered):
    thumbs = []
    for item in rendered:
        im = Image.open(item["output"]).convert("RGB")
        im.thumbnail((760, 380), Image.Resampling.LANCZOS)
        panel = Image.new("RGB", (780, 430), "#0d1117")
        panel.paste(im, ((780 - im.width) // 2, 8))
        draw = ImageDraw.Draw(panel)
        title = item["candidate"]["name"][:58]
        subtitle = f"{item['candidate']['tag']} | {item['distance_from_named_point_m'] / 1000:.1f} km from named point"
        draw.text((14, 392), title, fill="#f0f6fc")
        draw.text((14, 410), subtitle, fill="#ffd166")
        thumbs.append(panel)

    cols = 1 if len(thumbs) == 1 else 2
    rows = math.ceil(len(thumbs) / cols)
    sheet = Image.new("RGB", (cols * 780, rows * 430 + 70), "#0d1117")
    draw = ImageDraw.Draw(sheet)
    draw.text((18, 16), "LidarBC landform scout - clean public DEM crops", fill="#f0f6fc")
    draw.text((18, 40), "Context only: valley/fork/pass terrain, not archaeological confirmations.", fill="#ffd166")
    for idx, panel in enumerate(thumbs):
        x = (idx % cols) * 780
        y = 70 + (idx // cols) * 430
        sheet.paste(panel, (x, y))
    out_path = OUT_DIR / "landform_scout_hero.png"
    sheet.save(out_path, quality=94)
    return out_path


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SUMMARY.parent.mkdir(parents=True, exist_ok=True)

    best = []
    diagnostics = []
    for candidate in CANDIDATES:
        print(f"checking {candidate['name']} ({candidate['tag']})", flush=True)
        item, scored = score_candidate(candidate)
        diagnostics.append({
            "candidate": candidate,
            "usable": item is not None,
            "checked_dem_records": len(scored),
            "errors": [row for row in scored if "error" in row][:3],
        })
        if item:
            best.append(item)
        if len(best) >= MAX_RENDERED:
            break

    best.sort(key=lambda row: (
        0 if "fork" in row["candidate"]["tag"] else 1,
        row["distance_from_named_point_m"],
        -row["overview_valid_fraction"],
    ))
    rendered = best[:MAX_RENDERED]
    for rank, item in enumerate(rendered, start=1):
        render_item(item, rank)
    hero = build_contact_sheet(rendered) if rendered else None

    payload = {
        "purpose": "Find public LiDAR-derived terrain around passes, river forks, and valleys for visual trail/grade inspection.",
        "caveat": "These are context artifacts. They do not confirm archaeological features without historic-map, field, or excavation corroboration.",
        "min_valid_fraction": MIN_VALID_FRACTION,
        "window_m": WINDOW_M,
        "max_dem_records_per_candidate": MAX_DEM_RECORDS_PER_CANDIDATE,
        "rendered": rendered,
        "hero": str(hero) if hero else None,
        "diagnostics": diagnostics,
        "sources": {
            "LidarBC": "https://lidar.gov.bc.ca/",
            "Geo.ca LidarBC metadata": "https://app.geo.ca/en-ca/map-browser/record/d08b2795-d192-4377-8056-eccef50296e6",
            "CGNDB": "https://geogratis.gc.ca/services/geoname/en/geonames.json",
            "LidarBC DEM index layer": DEM_LAYER,
            "LidarBC point-cloud index layer": POINT_CLOUD_LAYER,
        },
    }
    SUMMARY.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "rendered": [
            {
                "name": item["candidate"]["name"],
                "tag": item["candidate"]["tag"],
                "distance_km": round(item["distance_from_named_point_m"] / 1000, 2),
                "valid_fraction": item["valid_fraction_render_window"],
                "output": item["output"],
            }
            for item in rendered
        ],
        "hero": str(hero) if hero else None,
        "summary": str(SUMMARY),
    }, indent=2))


if __name__ == "__main__":
    main()
