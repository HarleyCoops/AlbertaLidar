"""23 — Ghost River PLUZ Study Envelope (148.45 km²) LiDAR Coverage Audit & Multi-Scale Render Suite.

Examines the Ghost River foothills planning envelope (Townships 26-27,
Ranges 7-9, W5M) against the refreshed NRCan CanElevation COPC point-cloud index,
HRDEM 1m STAC COGs, GeoDiscover Alberta catalog, and MRDEM-30 bare-earth terrain:

  1. Runs polygon coverage audit over the 148.45 km² envelope + surrounding halo
  2. Builds four complete silos via 22_universal_explorer.py:
     - ghost_envelope_overview   (full 148.45 km² envelope, 16x16 km window)
     - ghost_river_crossing      (Ghost Crossing & valley benches, 3.6x3.6 km)
     - ghost_devils_gap          (Devils Gap mountain-front gateway, 4.0x4.0 km)
     - ghost_nearest_lidar_edge  (nearest COPC LiDAR tile 3.94 km E, streamed live!)
  3. Renders a 4-panel dark-theme overview plate at docs/images/ghost_application_lidar_audit.png
     stamped with Google Earth metadata.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
from PIL import Image
from PIL.PngImagePlugin import PngInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA_OUT = ROOT / "data" / "ghost_application"
AOI_PATH = DATA_OUT / "ghost_envelope.geojson"
HERO_OUT = ROOT / "docs" / "images" / "ghost_application_lidar_audit.png"


def _load(name: str, fname: str):
    spec = importlib.util.spec_from_file_location(name, str(HERE / fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


uni = _load("uni22", "22_universal_explorer.py")
earth = _load("ear08", "08_earth_links.py")


def build_ghost_suite() -> dict:
    DATA_OUT.mkdir(parents=True, exist_ok=True)
    audit = uni.audit_coverage(geojson_aoi=AOI_PATH, include_geodiscover=True)
    (DATA_OUT / "ghost_lidar_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")

    targets = [
        dict(
            lat=51.28322,
            lon=-115.07237,
            half_size_m=8000.0,
            name="Ghost Planning Envelope (148.45 km²)",
            slug="ghost_envelope_overview",
            geojson_aoi=AOI_PATH,
        ),
        dict(
            lat=51.28042,
            lon=-115.14481,
            half_size_m=1800.0,
            name="Ghost River Crossing & Valley Benches",
            slug="ghost_river_crossing",
            geojson_aoi=AOI_PATH,
        ),
        dict(
            lat=51.27036,
            lon=-115.17874,
            half_size_m=2000.0,
            name="Devils Gap — Ghost Mountain Front",
            slug="ghost_devils_gap",
            geojson_aoi=AOI_PATH,
        ),
        dict(
            lat=51.28646,
            lon=-114.86721,
            half_size_m=400.0,
            name="Upper Bow River COPC Edge (3.94 km E of Ghost AOI)",
            slug="ghost_nearest_lidar_edge",
            geojson_aoi=None,
        ),
    ]

    silos = []
    for t in targets:
        print(f"=== Exploring & rendering: {t['name']} ===", flush=True)
        meta = uni.explore_location(
            lat=t["lat"],
            lon=t["lon"],
            half_size_m=t["half_size_m"],
            name=t["name"],
            slug=t["slug"],
            geojson_aoi=t["geojson_aoi"],
            progress_cb=lambda st: print(f"    stage: {st}", flush=True),
        )
        silos.append(meta)

    # Render 4-panel Ghost Application LiDAR Audit + Terrain Plate
    aoi_gdf = gpd.read_file(AOI_PATH).to_crs("EPSG:4326")
    tiles_shp = HERE / "_index_cache" / "Index_LiDARtiles_tuileslidar" / "Index_LiDARtiles_tuileslidar.shp"
    bbox_map = (-115.30, 51.10, -114.70, 51.42)
    tiles_gdf = gpd.read_file(tiles_shp, bbox=bbox_map).set_crs("EPSG:4617", allow_override=True).to_crs("EPSG:4326")

    fig = plt.figure(figsize=(18, 12.5), dpi=160)
    fig.patch.set_facecolor("#0d1117")
    gs = fig.add_gridspec(2, 2, hspace=0.14, wspace=0.08)

    # Panel 1: Regional Coverage & Gap Map
    ax0 = fig.add_subplot(gs[0, 0])
    ax0.set_facecolor("#111822")
    if len(tiles_gdf):
        for proj_name, grp in tiles_gdf.groupby("Project"):
            grp.plot(ax=ax0, facecolor="#00e5ff", edgecolor="#00e5ff", alpha=0.28, linewidth=0.5)
            rp = grp.geometry.union_all().representative_point()
            ax0.text(
                rp.x, rp.y, proj_name.replace("_", " "), color="#00e5ff", fontsize=8.5,
                ha="center", va="center", fontweight="bold",
                path_effects=[pe.withStroke(linewidth=2.8, foreground="#0d1117")],
            )
    aoi_gdf.plot(ax=ax0, facecolor="#ffd166", alpha=0.18, edgecolor="none")
    aoi_gdf.boundary.plot(ax=ax0, color="#ffd166", linewidth=2.2, linestyle="--")

    # Landmarks & 3.94 km gap connector
    pts = [
        (-115.14481, 51.28042, "Ghost Crossing", "#f0f6fc"),
        (-115.17874, 51.27036, "Devils Gap", "#f0f6fc"),
        (-114.99457, 51.14311, "Old Bow Fort (F1)", "#00e5ff"),
        (-114.86721, 51.28646, "Nearest COPC Tile (3.94 km E)", "#00e5ff"),
    ]
    ax0.plot([-114.93, -114.86721], [51.286, 51.28646], color="#ff5da2", lw=2.0, ls=":")
    for lx, ly, lbl, col in pts:
        ax0.scatter([lx], [ly], c=col, s=34, zorder=5, edgecolors="#0d1117", linewidths=1.2)
        ax0.text(
            lx, ly + 0.009, lbl, color=col, fontsize=8.2, ha="center", fontweight="bold",
            path_effects=[pe.withStroke(linewidth=2.5, foreground="#0d1117")],
        )
    ax0.set_xlim(bbox_map[0], bbox_map[2])
    ax0.set_ylim(bbox_map[1], bbox_map[3])
    ax0.set_title(
        "1. Ghost Envelope (148.45 km², amber) vs Public CanElevation COPC LiDAR (cyan)",
        color="#f0f6fc", fontsize=11, fontweight="bold", loc="left",
    )
    ax0.tick_params(colors="#8b949e", labelsize=8)
    ax0.xaxis.label.set_color("#8b949e")
    ax0.yaxis.label.set_color("#8b949e")
    ax0.set_xlabel("Longitude (°W)", fontsize=8.5, color="#8b949e")
    ax0.set_ylabel("Latitude (°N)", fontsize=8.5, color="#8b949e")
    for sp in ax0.spines.values():
        sp.set_color("#30363d")

    # Panels 2, 3, 4: Load rendered plates from silos
    panel_specs = [
        (gs[0, 1], ROOT / "sites" / "ghost_envelope_overview" / "landform_fusion.png",
         "2. Full 148.45 km² Envelope — Bare-Earth MRDEM-30 + Drainage/Ridge Structure"),
        (gs[1, 0], ROOT / "sites" / "ghost_river_crossing" / "detections_overlay.png",
         "3. Ghost River Crossing — Low-Slope Terrace Benches (<5.5° Staging Screening)"),
        (gs[1, 1], ROOT / "sites" / "ghost_nearest_lidar_edge" / "dtm_annotated.png",
         "4. Nearest Public COPC Point Cloud (3.94 km E — Upper Bow River 2015, 7.3 pts/m²)"),
    ]
    for slot, img_path, title in panel_specs:
        ax = fig.add_subplot(slot)
        ax.set_facecolor("#0d1117")
        im = Image.open(img_path).convert("RGB")
        ax.imshow(im)
        ax.set_title(title, color="#f0f6fc", fontsize=11, fontweight="bold", loc="left")
        ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)

    fig.suptitle(
        "Ghost Application (Twps 26–27 Rges 7–9 W5M) — Open LiDAR Gap Audit & Multi-Tier Terrain Synthesis",
        color="#00e5ff", fontsize=14, fontweight="bold", y=0.985,
    )
    HERO_OUT.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(HERO_OUT, facecolor="#0d1117", bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)

    url = earth.earth_url(51.28322, -115.07237, eye_m=18000)
    with Image.open(HERO_OUT) as opened:
        im_copy = opened.copy()
    meta_png = PngInfo()
    for k, v in (
        ("SiteName", "Ghost Application Planning Envelope (148.45 km²)"),
        ("Lat", "51.283220"),
        ("Lon", "-115.072370"),
        ("GoogleEarthURL", url),
        ("Caveat", "Open CanElevation COPC LiDAR ends 3.94 km east of envelope; envelope terrain rendered from NRCan MRDEM-30."),
    ):
        meta_png.add_text(k, v)
    im_copy.save(HERO_OUT, pnginfo=meta_png)

    summary = {
        "audit": audit,
        "silos": silos,
        "hero_image": str(HERO_OUT.relative_to(ROOT)),
        "google_earth_url": url,
    }
    (DATA_OUT / "ghost_suite_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Wrote {HERO_OUT} and {DATA_OUT / 'ghost_suite_summary.json'}")
    return summary


if __name__ == "__main__":
    build_ghost_suite()
