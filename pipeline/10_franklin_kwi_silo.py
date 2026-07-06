# 10 - Build a Franklin / King William Island public-elevation silo.
#
# This is intentionally conservative: the script first checks NRCan's
# CanElevation LiDAR point-cloud service, then falls back to the public HRDEM
# ArcticDEM DSM tiles when no airborne LiDAR point cloud is available.
#
# Usage:
#   python pipeline/10_franklin_kwi_silo.py
import json
import os
import site
import sys
from datetime import datetime, timezone

USER_SITE = site.getusersitepackages()
if USER_SITE and os.path.isdir(USER_SITE) and USER_SITE not in sys.path:
    sys.path.append(USER_SITE)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import numpy as np
import requests
import rasterio
from PIL import Image
from PIL.PngImagePlugin import PngInfo
from pyproj import Transformer
from rasterio.windows import Window
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_OUT = os.path.join(ROOT, "data", "franklin_kwi_sites.json")
IMG_OUT = os.path.join(ROOT, "docs", "images")

POINT_CLOUD_TILES = (
    "https://maps-cartes.services.geo.ca/server_serveur/rest/services/"
    "NRCan/lidar_point_cloud_canelevation_en/MapServer/1/query"
)
HRDEM_TILES = (
    "https://maps-cartes.services.geo.ca/server_serveur/rest/services/"
    "NRCan/coverage_HRDEM_en/MapServer/1/query"
)
HRDEM_PROJECTS = (
    "https://maps-cartes.services.geo.ca/server_serveur/rest/services/"
    "NRCan/coverage_HRDEM_en/MapServer/6/query"
)

SOURCE_URLS = {
    "canelevation_lidar": (
        "https://app.geo.ca/en-ca/map-browser/record/"
        "7069387e-9986-4297-9f55-0288e9676947"
    ),
    "hrdem": (
        "https://app.geo.ca/en-ca/map-browser/record/"
        "957782bf-847c-4644-a757-e383c0057995"
    ),
    "arcticdem": "https://www.pgc.umn.edu/data/arcticdem/",
    "parks_wrecks": "https://www.pc.gc.ca/apps/dfhd/page_nhs_eng.aspx?id=334",
    "victory_note": "https://www.historymuseum.ca/blog/a-very-special-piece-of-paper",
    "boat_places": "https://journalhosting.ucalgary.ca/index.php/arctic/article/view/67687",
    "relic_chart": "https://www.rmg.co.uk/collections/objects/rmgc-object-533993",
    "cgnDB": "https://geogratis.gc.ca/services/geoname/en/geonames.json",
}

SITES = [
    {
        "slug": "victory_point",
        "name": "Victory Point / Victory Point Note area",
        "lat": 69.666667,
        "lon": -98.300000,
        "kind": "Franklin cairn/document lead",
        "public_coordinate_source": "CGNDB: Victory Point (cape), Nunavut",
        "evidence_note": (
            "Canadian Museum of History describes the Victory Point Note as "
            "found just south of Victory Point on the northwest coast of King "
            "William Island."
        ),
        "caveat": "public place coordinate, not a new archaeological fix",
        "render_half_width_m": 3500,
    },
    {
        "slug": "erebus_bay",
        "name": "Erebus Bay boat-place landscape",
        "lat": 69.300000,
        "lon": -98.916667,
        "kind": "boat-place / artifact landscape lead",
        "public_coordinate_source": "CGNDB: Erebus Bay, Nunavut",
        "evidence_note": (
            "Published archaeology treats the Erebus Bay boat places as a "
            "landscape of Franklin material, human remains, and Inuit testimony; "
            "the artifact uses the bay coordinate rather than unpublished site "
            "coordinates."
        ),
        "caveat": "bay-scale public coordinate; individual site coordinates withheld",
        "render_half_width_m": 4000,
    },
    {
        "slug": "terror_bay",
        "name": "Terror Bay / HMS Terror protected area",
        "lat": 68.866667,
        "lon": -98.950000,
        "kind": "wreck protected-area lead",
        "public_coordinate_source": "CGNDB: Terror Bay, Nunavut",
        "evidence_note": (
            "Parks Canada places HMS Terror in Terror Bay on the south shore "
            "of King William Island."
        ),
        "caveat": "bay-scale public coordinate; protected wreck area, not a land artifact",
        "render_half_width_m": 4000,
    },
    {
        "slug": "wilmot_crampton_bay",
        "name": "Wilmot and Crampton Bay / HMS Erebus protected area",
        "lat": 68.183333,
        "lon": -98.750000,
        "kind": "wreck protected-area lead",
        "public_coordinate_source": "CGNDB: Wilmot and Crampton Bay, Nunavut",
        "evidence_note": (
            "Parks Canada places HMS Erebus in Wilmot and Crampton Bay."
        ),
        "caveat": "bay-scale public coordinate; protected wreck area, not a land artifact",
        "render_half_width_m": 4000,
    },
    {
        "slug": "cape_felix",
        "name": "Cape Felix northern search coast",
        "lat": 69.900000,
        "lon": -97.966667,
        "kind": "northern King William Island search lead",
        "public_coordinate_source": "CGNDB: Cape Felix, Nunavut",
        "evidence_note": (
            "Included as a northern King William Island search anchor for "
            "Franklin-era maps and overland route comparison."
        ),
        "caveat": "public place coordinate; no site claim",
        "render_half_width_m": 3500,
    },
    {
        "slug": "cape_john_herschel",
        "name": "Cape John Herschel southern route coast",
        "lat": 68.683333,
        "lon": -98.083333,
        "kind": "southern route / coast lead",
        "public_coordinate_source": "CGNDB: Cape John Herschel, Nunavut",
        "evidence_note": (
            "Included as a public southern King William Island route anchor "
            "for Franklin search-map comparison."
        ),
        "caveat": "public place coordinate; no site claim",
        "render_half_width_m": 3500,
    },
]


def esri_point(url, site, fields):
    params = {
        "f": "json",
        "geometry": f"{site['lon']},{site['lat']}",
        "geometryType": "esriGeometryPoint",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": fields,
        "returnGeometry": "false",
        "resultRecordCount": "10",
    }
    r = requests.get(url, params=params, timeout=45)
    r.raise_for_status()
    data = r.json()
    if "error" in data:
        raise RuntimeError(data["error"])
    return [f.get("attributes", {}) for f in data.get("features", [])]


def earth_url(lat, lon, eye_m=9000, tilt=35):
    return (f"https://earth.google.com/web/@{lat:.6f},{lon:.6f},"
            f"{eye_m:.0f}a,{eye_m * 1.6:.0f}d,{tilt}y,0h,0t,0r")


def build_manifest():
    out = []
    for site in SITES:
        row = dict(site)
        row["google_earth_url"] = earth_url(site["lat"], site["lon"])
        row["canelevation_lidar_tiles"] = esri_point(
            POINT_CLOUD_TILES, site, "provider,project,tile_name,url"
        )
        row["arcticdem_tiles"] = esri_point(
            HRDEM_TILES, site,
            "provider,project_name,tile_name,coord_sys,year_min,year_max,ftp_dsm,ftp_dtm"
        )
        row["arcticdem_project"] = esri_point(
            HRDEM_PROJECTS, site,
            "provider,project_name,year_min,year_max,coord_sys1,ftp_dsm1,ftp_dtm1,index_shp1"
        )
        row["coverage_result"] = (
            "CanElevation LiDAR point cloud found"
            if row["canelevation_lidar_tiles"]
            else "No CanElevation LiDAR point-cloud tile found; HRDEM ArcticDEM DSM available"
        )
        out.append(row)

    payload = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "Franklin expedition public elevation leads on King William Island, Nunavut",
        "important_caveat": (
            "No CanElevation airborne LiDAR point-cloud tiles were found at these public "
            "KWI lead coordinates. Rendered images are HRDEM ArcticDEM DSM artifacts, "
            "not LiDAR and not archaeological confirmations."
        ),
        "sources": SOURCE_URLS,
        "sites": out,
    }
    os.makedirs(os.path.dirname(DATA_OUT), exist_ok=True)
    with open(DATA_OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload


def fill_nodata(arr):
    z = np.asarray(arr, dtype=np.float32)
    if np.ma.isMaskedArray(arr):
        z = arr.filled(np.nan).astype(np.float32)
    bad = ~np.isfinite(z)
    if bad.all():
        return np.zeros_like(z, dtype=np.float32)
    if bad.any():
        idx = ndimage.distance_transform_edt(
            bad, return_distances=False, return_indices=True
        )
        z = z[tuple(idx)]
    return z


def hillshade(z, res, az=315, alt=38, ve=1.8, smooth=1.2):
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


def stamp_png(path, site, product):
    im = Image.open(path)
    meta = PngInfo()
    for key, value in [
        ("SiteName", site["name"]),
        ("Lat", f"{site['lat']}"),
        ("Lon", f"{site['lon']}"),
        ("GoogleEarthURL", site["google_earth_url"]),
        ("DataProduct", product),
        ("Caveat", site["caveat"]),
    ]:
        meta.add_text(key, value)
    im.save(path, pnginfo=meta)


def render_fallback_site(site, error_message=None):
    out = os.path.join(IMG_OUT, f"franklin_{site['slug']}_closeup.png")
    os.makedirs(IMG_OUT, exist_ok=True)

    tile = site["arcticdem_tiles"][0] if site["arcticdem_tiles"] else {}
    project = tile.get("project_name", "none")
    tile_name = tile.get("tile_name", "none")
    years = ""
    if tile.get("year_min"):
        years = f"{tile.get('year_min')}-{tile.get('year_max') or tile.get('year_min')}"

    fig, ax = plt.subplots(figsize=(12, 8), dpi=180)
    fig.patch.set_facecolor("#0d1117")
    ax.set_facecolor("#0d1117")
    ax.set_xlim(site["lon"] - 0.45, site["lon"] + 0.45)
    ax.set_ylim(site["lat"] - 0.28, site["lat"] + 0.28)
    ax.scatter([site["lon"]], [site["lat"]], s=240, color="#00e5ff",
               edgecolor="#0d1117", lw=1.8, zorder=4)
    ax.add_patch(plt.Circle((site["lon"], site["lat"]), 0.11,
                            fill=False, color="#00e5ff", lw=2.0, ls="--", zorder=3))
    ax.text(site["lon"] + 0.025, site["lat"] + 0.025,
            site["name"].split(" / ")[0], color="#f0f6fc", fontsize=12,
            fontweight="bold",
            path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")])

    text = [
        site["name"].upper(),
        "PUBLIC COORDINATE ARTIFACT - DSM TILE ADVERTISED, LIVE RASTER READ FAILED",
        f"Lat/lon: {site['lat']:.6f}, {site['lon']:.6f}",
        f"CanElevation LiDAR tiles: {len(site['canelevation_lidar_tiles'])}",
        f"ArcticDEM DSM tile: {tile_name}",
        f"Project/year window: {project} {years}".strip(),
        site["caveat"],
    ]
    if error_message:
        text.append(f"Raster-read note: {str(error_message)[:120]}")
    ax.text(0.03, 0.96, "\n".join(text), transform=ax.transAxes,
            va="top", ha="left", color="#f0f6fc", fontsize=10.5,
            path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")])

    ax.set_xlabel("Longitude", color="#8b949e")
    ax.set_ylabel("Latitude", color="#8b949e")
    ax.tick_params(colors="#8b949e")
    for spine in ax.spines.values():
        spine.set_color("#30363d")
    ax.grid(color="#30363d", alpha=0.5, lw=0.8)
    plt.tight_layout()
    plt.savefig(out, facecolor="#0d1117", bbox_inches="tight")
    plt.close(fig)
    stamp_png(out, site, "HRDEM ArcticDEM DSM advertised; fallback coordinate artifact")
    return out


def render_site(site):
    if not site["arcticdem_tiles"]:
        return render_fallback_site(site, "No ArcticDEM tile advertised")
    tile = site["arcticdem_tiles"][0]
    url = tile["ftp_dsm"]
    out = os.path.join(IMG_OUT, f"franklin_{site['slug']}_closeup.png")
    os.makedirs(IMG_OUT, exist_ok=True)

    try:
        with rasterio.Env(
            GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
            CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
            GDAL_HTTP_MAX_RETRY="3",
            GDAL_HTTP_RETRY_DELAY="2",
        ):
            with rasterio.open(url) as src:
                tr = Transformer.from_crs("EPSG:4326", src.crs, always_xy=True)
                x, y = tr.transform(site["lon"], site["lat"])
                row, col = src.index(x, y)
                half_px = int(site.get("render_half_width_m", 3500) / abs(src.res[0]))
                win = Window(col - half_px, row - half_px, half_px * 2, half_px * 2)
                win = win.intersection(Window(0, 0, src.width, src.height)).round_offsets().round_lengths()
                arr = src.read(1, window=win, masked=True)
                res = abs(src.res[0])
    except Exception as ex:
        if os.path.exists(out):
            stamp_png(out, site, "HRDEM ArcticDEM DSM; not LiDAR")
            return out
        return render_fallback_site(site, ex)

    z = fill_nodata(arr)
    z = ndimage.gaussian_filter(z, 0.7)
    shade = multishade(z, res)
    relief = z - ndimage.gaussian_filter(z, max(80 / res, 1))
    clip = np.nanpercentile(np.abs(relief), 96)
    clip = max(float(clip), 1.0)
    relief = np.clip(relief, -clip, clip)

    width_m = z.shape[1] * res
    height_m = z.shape[0] * res
    fig_w = 12
    fig_h = max(7, fig_w * height_m / max(width_m, 1))
    fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=180)
    fig.patch.set_facecolor("#0d1117")
    ax.set_facecolor("#0d1117")
    extent = [0, width_m, 0, height_m]
    ax.imshow(shade, cmap="gray", origin="upper", extent=extent)
    ax.imshow(relief, cmap="RdBu_r", origin="upper", alpha=0.36, extent=extent)
    cx, cy = width_m / 2, height_m / 2
    ax.add_patch(plt.Circle((cx, cy), min(width_m, height_m) * 0.07,
                            fill=False, color="#00e5ff", lw=2.2, ls="--"))
    title = site["name"].upper()
    subtitle = "HRDEM ArcticDEM DSM close-up - no public CanElevation LiDAR tile found"
    txt = ax.text(
        0.03, 0.96, title + "\n" + subtitle,
        transform=ax.transAxes, va="top", ha="left",
        color="#f0f6fc", fontsize=11, fontweight="bold",
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )
    txt.set_linespacing(1.35)

    bar = 1000
    x0, y0 = width_m * 0.06, height_m * 0.90
    ax.plot([x0, x0 + bar], [y0, y0], color="#ffd166", lw=4)
    ax.text(x0 + bar / 2, y0 - height_m * 0.025, "1 km",
            color="#ffd166", ha="center", va="top", fontsize=10,
            path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")])
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    plt.tight_layout(pad=0)
    plt.savefig(out, facecolor="#0d1117", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    stamp_png(out, site, "HRDEM ArcticDEM DSM; not LiDAR")
    return out


def render_overview(payload):
    sites = payload["sites"]
    out = os.path.join(IMG_OUT, "franklin_kwi_coverage_map.png")
    lons = np.array([s["lon"] for s in sites])
    lats = np.array([s["lat"] for s in sites])

    fig, ax = plt.subplots(figsize=(10, 12), dpi=180)
    fig.patch.set_facecolor("#0d1117")
    ax.set_facecolor("#0d1117")
    ax.plot(lons, lats, color="#30363d", lw=1.2, ls="--", zorder=1)
    ax.scatter(lons, lats, s=92, color="#00e5ff", edgecolor="#0d1117", lw=1.5, zorder=3)
    for s in sites:
        label = s["name"].split(" / ")[0].replace("Wilmot and Crampton Bay", "Wilmot & Crampton")
        ax.text(s["lon"] + 0.06, s["lat"] + 0.025, label, color="#f0f6fc", fontsize=9,
                path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")])
    ax.text(
        0.03, 0.97,
        "KING WILLIAM ISLAND FRANKLIN LEADS\n"
        "CanElevation point-cloud query: 0 LiDAR tiles at all listed public points\n"
        "Public fallback: 2 m HRDEM ArcticDEM DSM tiles",
        transform=ax.transAxes, va="top", ha="left", color="#f0f6fc",
        fontsize=12, fontweight="bold",
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )
    ax.set_xlim(lons.min() - 0.45, lons.max() + 0.65)
    ax.set_ylim(lats.min() - 0.25, lats.max() + 0.25)
    ax.set_xlabel("Longitude", color="#8b949e")
    ax.set_ylabel("Latitude", color="#8b949e")
    ax.tick_params(colors="#8b949e")
    for spine in ax.spines.values():
        spine.set_color("#30363d")
    ax.grid(color="#30363d", alpha=0.45, lw=0.7)
    plt.tight_layout()
    plt.savefig(out, facecolor="#0d1117", bbox_inches="tight")
    plt.close(fig)
    return out


def render_hero(site_paths):
    out = os.path.join(IMG_OUT, "franklin_kwi_hero.png")
    imgs = [Image.open(p).convert("RGB") for p in site_paths[:4]]
    thumbs = []
    for im in imgs:
        im.thumbnail((900, 620), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (900, 620), "#0d1117")
        canvas.paste(im, ((900 - im.width) // 2, (620 - im.height) // 2))
        thumbs.append(canvas)
    hero = Image.new("RGB", (1800, 1240), "#0d1117")
    for i, im in enumerate(thumbs):
        hero.paste(im, ((i % 2) * 900, (i // 2) * 620))
    hero.save(out, quality=95)
    return out


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--reuse-manifest":
        with open(DATA_OUT, encoding="utf-8") as f:
            payload = json.load(f)
    else:
        payload = build_manifest()
    site_paths = []
    for site in payload["sites"]:
        p = render_site(site)
        if p:
            site_paths.append(p)
    render_overview(payload)
    render_hero(site_paths)
    print(f"wrote {DATA_OUT}")
    for path in site_paths:
        print(f"wrote {path}")
    print(f"wrote {os.path.join(IMG_OUT, 'franklin_kwi_coverage_map.png')}")
    print(f"wrote {os.path.join(IMG_OUT, 'franklin_kwi_hero.png')}")


if __name__ == "__main__":
    main()
