# Big Hill Springs Provincial Park public LiDAR terrain-context scout.
#
# This pipeline works only at park scale. It must not encode or publish the
# location of protected archaeological resources.
import argparse
import json
import shutil
import subprocess
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import laspy
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
from PIL import Image, PngImagePlugin
from scipy import ndimage


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "big_hill_springs"
RAW_DIR = DATA_DIR / "raw"
IMAGE_DIR = ROOT / "docs" / "images"
MANIFEST_PATH = DATA_DIR / "big_hill_springs_scout.json"
CROP_CACHE = DATA_DIR / "big_hill_springs_crop.npz"

PROJECT = "Calgary_West_utm11_2020"
SOURCE_ROOT = (
    "https://canelevation-lidar-point-clouds.s3.ca-central-1.amazonaws.com/"
    "pointclouds_nuagespoints/NRCAN/Calgary_West_utm11_2020"
)
TILE_NAMES = (
    "AB_Calgary2020_20200529_NAD83CSRS_UTM11_1km_E6810_N56800_CLASS.copc.laz",
    "AB_Calgary2020_20200529_NAD83CSRS_UTM11_1km_E6810_N56810_CLASS.copc.laz",
    "AB_Calgary2020_20200529_NAD83CSRS_UTM11_1km_E6820_N56800_CLASS.copc.laz",
    "AB_Calgary2020_20200529_NAD83CSRS_UTM11_1km_E6820_N56810_CLASS.copc.laz",
)
TILES = tuple(
    {"name": name, "url": f"{SOURCE_ROOT}/{name}", "project": PROJECT}
    for name in TILE_NAMES
)

# The analysis window is a park-scale approximation read from Alberta Parks'
# public map and anchored to its public entrance coordinate. It is not a legal
# boundary and must not be treated as an archaeological site boundary.
BOUNDS = (681_500.0, 682_700.0, 5_680_700.0, 5_681_650.0)
ENTRANCE = {
    "name": "Big Hill Springs Provincial Park",
    "lat": 51.2517163069,
    "lon": -114.387743067,
    "easting": 682_294.8259,
    "northing": 5_681_058.5619,
    "coordinate_role": "public park entrance",
}

NOISE_CLASSES = (7, 18)
FORBIDDEN_PUBLIC_KEYS = (
    "protected_site",
    "archaeological_coordinates",
    "ehpo_45_coordinates",
)
BACKGROUND = "#0d1117"
PANEL = "#161b22"
TEXT = "#f0f6fc"
MUTED = "#9da7b3"
CYAN = "#00e5ff"
AMBER = "#ffd166"
MAGENTA = "#ff5da2"

RELIEF_CMAP = LinearSegmentedColormap.from_list(
    "big_hill_relief",
    ["#08a6c9", "#14313d", "#111820", "#3a3320", "#ffd166"],
)


def _normalize(values):
    arr = np.asarray(values, dtype=np.float32)
    out = np.zeros(arr.shape, dtype=np.float32)
    valid = np.isfinite(arr)
    if not valid.any():
        return out
    lo, hi = np.nanpercentile(arr[valid], [2, 98])
    if not np.isfinite(lo) or not np.isfinite(hi) or hi <= lo:
        return out
    out[valid] = np.clip((arr[valid] - lo) / (hi - lo), 0, 1)
    return out


def derive_terrain_products(dem, resolution_m):
    fine_sigma = max(1.0 / resolution_m, 1)
    smooth = ndimage.gaussian_filter(dem, fine_sigma)
    micro_lrm = smooth - ndimage.gaussian_filter(
        dem, max(8.0 / resolution_m, 1)
    )
    macro_lrm = smooth - ndimage.gaussian_filter(
        dem, max(30.0 / resolution_m, 1)
    )
    gy, gx = np.gradient(smooth, resolution_m)
    return {
        "micro_lrm": micro_lrm.astype(np.float32),
        "macro_lrm": macro_lrm.astype(np.float32),
        "slope": np.hypot(gx, gy).astype(np.float32),
        "drainage_score": _normalize(-macro_lrm),
        "crest_score": _normalize(macro_lrm),
    }


def validate_public_payload(payload):
    if isinstance(payload, dict):
        for key, value in payload.items():
            lowered = str(key).lower()
            if any(token in lowered for token in FORBIDDEN_PUBLIC_KEYS):
                raise ValueError(f"protected location field is not public: {key}")
            validate_public_payload(value)
    elif isinstance(payload, (list, tuple)):
        for value in payload:
            validate_public_payload(value)


def stream_crop(tile_paths, bounds):
    e0, e1, n0, n1 = bounds
    xyz_parts = []
    class_parts = []
    intensity_parts = []
    source_counts = []

    for tile_path in [Path(path) for path in tile_paths]:
        with laspy.open(tile_path) as reader:
            source_counts.append(int(reader.header.point_count))
            for points in reader.chunk_iterator(2_000_000):
                # ScaledArrayView boolean indexing is inconsistent across laspy
                # versions; materialize NumPy arrays before filtering.
                x = np.asarray(points.x)
                y = np.asarray(points.y)
                z = np.asarray(points.z)
                classification = np.asarray(points.classification)
                keep = (
                    (x >= e0)
                    & (x < e1)
                    & (y >= n0)
                    & (y < n1)
                    & ~np.isin(classification, NOISE_CLASSES)
                )
                if not keep.any():
                    continue
                xyz_parts.append(
                    np.column_stack([x[keep], y[keep], z[keep]]).astype(np.float32)
                )
                class_parts.append(classification[keep].astype(np.uint8))
                intensity_parts.append(
                    np.asarray(points.intensity)[keep].astype(np.float32)
                )

    if xyz_parts:
        xyz = np.concatenate(xyz_parts)
        classification = np.concatenate(class_parts)
        intensity = np.concatenate(intensity_parts)
    else:
        xyz = np.empty((0, 3), dtype=np.float32)
        classification = np.empty(0, dtype=np.uint8)
        intensity = np.empty(0, dtype=np.float32)

    return {
        "xyz": xyz,
        "classification": classification,
        "intensity": intensity,
        "source_point_counts": source_counts,
    }


def make_dem(xyz, classification, bounds, resolution_m):
    ground = np.asarray(classification) == 2
    if not ground.any():
        raise ValueError("crop contains no class-2 ground returns")

    e0, e1, n0, n1 = bounds
    width = int(np.ceil((e1 - e0) / resolution_m))
    height = int(np.ceil((n1 - n0) / resolution_m))
    easting = xyz[ground, 0]
    northing = xyz[ground, 1]
    elevation = xyz[ground, 2]
    cols = np.floor((easting - e0) / resolution_m).astype(np.int64)
    rows = np.floor((northing - n0) / resolution_m).astype(np.int64)
    inside = (
        (cols >= 0)
        & (cols < width)
        & (rows >= 0)
        & (rows < height)
        & np.isfinite(elevation)
    )
    flat = rows[inside] * width + cols[inside]
    zmax = np.full(height * width, -np.inf, dtype=np.float32)
    np.maximum.at(zmax, flat, elevation[inside].astype(np.float32))
    dem = zmax.reshape(height, width)
    observed = np.isfinite(dem)
    if not observed.any():
        raise ValueError("ground returns did not fall inside the analysis grid")
    nearest = ndimage.distance_transform_edt(
        ~observed, return_distances=False, return_indices=True
    )
    dem = dem[tuple(nearest)].astype(np.float32)
    return dem, observed


def multidirectional_hillshade(dem, resolution_m):
    gy, gx = np.gradient(dem, resolution_m)
    slope = np.pi / 2.0 - np.arctan(np.hypot(gx, gy) * 2.2)
    aspect = np.arctan2(-gx, gy)
    altitude = np.deg2rad(42.0)
    shades = []
    for azimuth in (225.0, 270.0, 315.0, 360.0):
        azimuth_rad = np.deg2rad(azimuth)
        shade = (
            np.sin(altitude) * np.sin(slope)
            + np.cos(altitude)
            * np.cos(slope)
            * np.cos(azimuth_rad - aspect)
        )
        shades.append(shade)
    return _normalize(np.mean(shades, axis=0))


def choose_resolution(ground_count, bounds):
    e0, e1, n0, n1 = bounds
    density = ground_count / ((e1 - e0) * (n1 - n0))
    if density >= 12:
        return 0.25
    if density >= 5:
        return 0.5
    return 0.75


def build_public_manifest(
    tile_records,
    point_count,
    ground_count,
    resolution_m,
    image_paths,
    bounds=BOUNDS,
):
    e0, e1, n0, n1 = bounds
    ground_density = ground_count / ((e1 - e0) * (n1 - n0))
    manifest = {
        "name": "Big Hill Springs Provincial Park LiDAR terrain-context scout",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "location": {
            "name": ENTRANCE["name"],
            "lat": ENTRANCE["lat"],
            "lon": ENTRANCE["lon"],
            "coordinate_role": ENTRANCE["coordinate_role"],
            "borden_block": "EhPo",
        },
        "analysis": {
            "purpose": (
                "Public park-scale landform context: creek corridor, terraces, "
                "slopes, crests, and visible modern-use surfaces."
            ),
            "crs": "NAD83(CSRS) / UTM zone 11N (EPSG:2955)",
            "bounds": [float(value) for value in bounds],
            "bounds_role": (
                "Approximate public park scout window derived from the Alberta "
                "Parks visitor map; not a legal or archaeological boundary."
            ),
            "point_count": int(point_count),
            "ground_count": int(ground_count),
            "ground_density_pts_m2": float(ground_density),
            "resolution_m": float(resolution_m),
            "products": [
                "ground-return DTM",
                "multidirectional hillshade",
                "8 m local relief model",
                "30 m local relief model",
                "terrain-derived drainage and crest context",
            ],
        },
        "tiles": [dict(record) for record in tile_records],
        "images": list(image_paths),
        "interpretation": {
            "status": "terrain context, not archaeological identification",
            "limits": (
                "LiDAR morphology is non-diagnostic. Trails, drainage, vegetation, "
                "erosion, and historic park infrastructure can produce overlapping "
                "surface signatures."
            ),
            "public_safety": (
                "No protected archaeological-resource coordinates or feature-level "
                "location claims are included."
            ),
        },
        "source_notes": [
            {
                "title": "Big Hill Springs Provincial Park research and management",
                "url": (
                    "https://www.albertaparks.ca/parks/kananaskis/"
                    "big-hill-springs-pp/park-research-management/"
                ),
                "note": (
                    "Official park area and public historic-landscape context, "
                    "including springs, terraces, fish hatchery, and creamery."
                ),
            },
            {
                "title": "Big Hill Springs Provincial Park visitor map",
                "url": (
                    "https://www.albertaparks.ca/media/6496989/"
                    "big-hill-springs-map.pdf"
                ),
                "note": "Public trail, creek, entrance, and park-context reference.",
            },
            {
                "title": "Archaeology in Alberta 1979",
                "url": (
                    "https://open.alberta.ca/dataset/"
                    "0246d7f2-564a-4406-a450-247165e03404/resource/"
                    "94b4ffc2-4128-4ed1-861f-4e6ee377ac40/download/"
                    "occasional15-albertaarchaeology-1980.pdf"
                ),
                "note": (
                    "Public report documents archaeological sensitivity in the "
                    "valley. The scout deliberately withholds protected locations."
                ),
            },
        ],
    }
    validate_public_payload(manifest)
    return manifest


def _download_tile(record, target):
    if target.exists() and target.stat().st_size > 1_000_000:
        return
    curl = shutil.which("curl.exe") or shutil.which("curl")
    if curl:
        subprocess.run(
            [
                curl,
                "-L",
                "--fail",
                "--retry",
                "5",
                "--retry-all-errors",
                "-C",
                "-",
                "-o",
                str(target),
                record["url"],
            ],
            check=True,
        )
        return
    urllib.request.urlretrieve(record["url"], target)


def _stamp_png(path, title, product):
    google_earth = (
        "https://earth.google.com/web/@"
        f"{ENTRANCE['lat']},{ENTRANCE['lon']},1300a,2080d,35y,0h,0t,0r"
    )
    with Image.open(path) as image:
        metadata = PngImagePlugin.PngInfo()
        metadata.add_text("Artifact", path.stem)
        metadata.add_text("Title", title)
        metadata.add_text("SiteName", ENTRANCE["name"])
        metadata.add_text("Latitude", str(ENTRANCE["lat"]))
        metadata.add_text("Longitude", str(ENTRANCE["lon"]))
        metadata.add_text("CoordinateRole", ENTRANCE["coordinate_role"])
        metadata.add_text("GoogleEarthURL", google_earth)
        metadata.add_text("DataProduct", product)
        metadata.add_text(
            "Caveat",
            "Park-scale terrain context only; no protected archaeological locations.",
        )
        temp_path = path.with_suffix(".stamped.png")
        image.save(temp_path, pnginfo=metadata, optimize=True)
    temp_path.replace(path)


def _axis_base(ax, title, subtitle=None):
    ax.set_facecolor(PANEL)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color("#30363d")
        spine.set_linewidth(0.8)
    ax.set_title(title, loc="left", color=TEXT, fontsize=14, fontweight="bold", pad=11)
    if subtitle:
        ax.text(
            0,
            1.005,
            subtitle,
            transform=ax.transAxes,
            color=MUTED,
            fontsize=8.5,
            va="bottom",
        )


def _add_scale_bar(ax, width_m, label=None, color=TEXT):
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    x = x0 + (x1 - x0) * 0.055
    y = y0 + (y1 - y0) * 0.065
    ax.plot([x, x + width_m], [y, y], color=color, lw=3, solid_capstyle="butt")
    ax.plot([x, x], [y - 8, y + 8], color=color, lw=1.5)
    ax.plot([x + width_m, x + width_m], [y - 8, y + 8], color=color, lw=1.5)
    ax.text(
        x + width_m / 2,
        y + 16,
        label or f"{width_m:g} m",
        color=color,
        fontsize=8,
        ha="center",
        va="bottom",
    )


def _extent(bounds):
    e0, e1, n0, n1 = bounds
    return (e0, e1, n0, n1)


def _relief_limit(values, floor, ceiling):
    limit = float(np.nanpercentile(np.abs(values), 98))
    return float(np.clip(limit, floor, ceiling))


def _landform_rgba(products):
    shape = products["drainage_score"].shape
    overlay = np.zeros((*shape, 4), dtype=np.float32)
    drainage = np.clip((products["drainage_score"] - 0.62) / 0.38, 0, 1)
    crest = np.clip((products["crest_score"] - 0.68) / 0.32, 0, 1)
    cyan = np.array([0.0, 0.898, 1.0], dtype=np.float32)
    amber = np.array([1.0, 0.82, 0.4], dtype=np.float32)
    total = drainage + crest + 1e-6
    overlay[..., :3] = (
        drainage[..., None] * cyan + crest[..., None] * amber
    ) / total[..., None]
    overlay[..., 3] = np.maximum(drainage * 0.68, crest * 0.52)
    return overlay


def render_coverage(hillshade, bounds, output_path):
    extent = _extent(bounds)
    fig, ax = plt.subplots(figsize=(16, 10), facecolor=BACKGROUND)
    fig.subplots_adjust(left=0.055, right=0.98, bottom=0.07, top=0.86)
    ax.imshow(
        hillshade,
        cmap="gray",
        origin="lower",
        extent=extent,
        vmin=0.08,
        vmax=0.98,
    )
    ax.imshow(
        np.ones((*hillshade.shape, 4), dtype=np.float32)
        * np.array([0.03, 0.09, 0.11, 0.22]),
        origin="lower",
        extent=extent,
    )
    for easting in (681_000, 682_000):
        for northing in (5_680_000, 5_681_000):
            ax.add_patch(
                Rectangle(
                    (easting, northing),
                    1_000,
                    1_000,
                    fill=False,
                    edgecolor=CYAN,
                    linewidth=1.6,
                    alpha=0.78,
                )
            )
            ax.text(
                max(easting + 28, bounds[0] + 22),
                min(northing + 952, bounds[3] - 22),
                f"E{easting // 1000} / N{northing // 1000}",
                color=CYAN,
                fontsize=8.5,
                va="top",
            )
    ax.scatter(
        ENTRANCE["easting"],
        ENTRANCE["northing"],
        marker="*",
        s=210,
        color=AMBER,
        edgecolor=BACKGROUND,
        linewidth=1.2,
        zorder=8,
    )
    ax.annotate(
        "PUBLIC PARK ENTRANCE",
        (ENTRANCE["easting"], ENTRANCE["northing"]),
        xytext=(24, 25),
        textcoords="offset points",
        color=TEXT,
        fontsize=9,
        fontweight="bold",
        arrowprops={"arrowstyle": "-", "color": AMBER, "lw": 1.2},
    )
    ax.set_xlim(bounds[0], bounds[1])
    ax.set_ylim(bounds[2], bounds[3])
    _add_scale_bar(ax, 250)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.text(
        0.055,
        0.94,
        "BIG HILL SPRINGS",
        color=TEXT,
        fontsize=28,
        fontweight="bold",
    )
    fig.text(
        0.055,
        0.895,
        "Four-tile public LiDAR coverage / Calgary West 2020",
        color=CYAN,
        fontsize=13,
    )
    fig.text(
        0.98,
        0.033,
        "NAD83(CSRS) UTM 11N | Park-scale terrain context",
        color=MUTED,
        fontsize=8.5,
        ha="right",
    )
    fig.savefig(output_path, dpi=150, facecolor=BACKGROUND)
    plt.close(fig)
    _stamp_png(output_path, "Big Hill Springs LiDAR coverage", "coverage")


def render_terrain(hillshade, products, bounds, output_path):
    extent = _extent(bounds)
    micro = products["micro_lrm"]
    macro = products["macro_lrm"]
    micro_limit = _relief_limit(micro, 0.12, 0.65)
    macro_limit = _relief_limit(macro, 0.7, 7.0)
    fig, axes = plt.subplots(1, 3, figsize=(18, 8.8), facecolor=BACKGROUND)
    fig.subplots_adjust(left=0.035, right=0.985, bottom=0.09, top=0.82, wspace=0.035)
    axes[0].imshow(
        hillshade,
        cmap="gray",
        origin="lower",
        extent=extent,
        vmin=0.08,
        vmax=0.98,
    )
    _axis_base(
        axes[0],
        "GROUND FORM",
        "Multidirectional hillshade / vegetation removed",
    )
    axes[1].imshow(
        micro,
        cmap=RELIEF_CMAP,
        origin="lower",
        extent=extent,
        vmin=-micro_limit,
        vmax=micro_limit,
    )
    _axis_base(axes[1], "SURFACE TEXTURE", "8 m local relief / fine morphology")
    axes[2].imshow(
        macro,
        cmap=RELIEF_CMAP,
        origin="lower",
        extent=extent,
        vmin=-macro_limit,
        vmax=macro_limit,
    )
    _axis_base(axes[2], "VALLEY STRUCTURE", "30 m local relief / benches and swales")
    for ax in axes:
        ax.set_xlim(bounds[0], bounds[1])
        ax.set_ylim(bounds[2], bounds[3])
    _add_scale_bar(axes[0], 250)
    fig.text(
        0.035,
        0.925,
        "THE SPRING VALLEY, WITH THE CANOPY LIFTED",
        color=TEXT,
        fontsize=24,
        fontweight="bold",
    )
    fig.text(
        0.035,
        0.865,
        "One public landscape. Three terrain frequencies.",
        color=AMBER,
        fontsize=13,
    )
    fig.text(
        0.985,
        0.035,
        "Cyan = local low / amber = local high | Context, not identification",
        color=MUTED,
        fontsize=8.5,
        ha="right",
    )
    fig.savefig(output_path, dpi=150, facecolor=BACKGROUND)
    plt.close(fig)
    _stamp_png(output_path, "Big Hill Springs terrain frequencies", "terrain")


def render_landforms(hillshade, products, bounds, output_path):
    extent = _extent(bounds)
    overlay = _landform_rgba(products)
    fig, ax = plt.subplots(figsize=(16, 10), facecolor=BACKGROUND)
    fig.subplots_adjust(left=0.055, right=0.98, bottom=0.07, top=0.84)
    ax.imshow(
        hillshade,
        cmap="gray",
        origin="lower",
        extent=extent,
        vmin=0.08,
        vmax=0.98,
    )
    ax.imshow(overlay, origin="lower", extent=extent)
    ax.scatter(
        ENTRANCE["easting"],
        ENTRANCE["northing"],
        marker="*",
        s=160,
        color=TEXT,
        edgecolor=BACKGROUND,
        linewidth=1,
        zorder=8,
    )
    _add_scale_bar(ax, 250)
    ax.set_xlim(bounds[0], bounds[1])
    ax.set_ylim(bounds[2], bounds[3])
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.text(
        0.055,
        0.925,
        "LANDFORM SIGNAL",
        color=TEXT,
        fontsize=28,
        fontweight="bold",
    )
    fig.text(
        0.055,
        0.875,
        "Terrain-derived corridors and shoulders across the public park window",
        color=MUTED,
        fontsize=12,
    )
    fig.text(0.70, 0.925, "DRAINAGE / LOCAL LOW", color=CYAN, fontsize=10)
    fig.text(0.86, 0.925, "CREST / LOCAL HIGH", color=AMBER, fontsize=10)
    fig.text(
        0.98,
        0.034,
        "Morphology only: hydrology, trails, erosion, and infrastructure can overlap",
        color=MUTED,
        fontsize=8.5,
        ha="right",
    )
    fig.savefig(output_path, dpi=150, facecolor=BACKGROUND)
    plt.close(fig)
    _stamp_png(output_path, "Big Hill Springs landform signal", "landforms")


def render_hero(hillshade, products, bounds, output_path):
    extent = _extent(bounds)
    micro = products["micro_lrm"]
    micro_limit = _relief_limit(micro, 0.12, 0.65)
    overlay = _landform_rgba(products)
    relief_rgb = RELIEF_CMAP(
        np.clip((micro + micro_limit) / (2 * micro_limit), 0, 1)
    )[..., :3]
    hero_rgb = np.clip(relief_rgb * (0.36 + hillshade[..., None] * 0.86), 0, 1)

    fig = plt.figure(figsize=(20, 11.25), facecolor=BACKGROUND)
    grid = fig.add_gridspec(
        2,
        2,
        width_ratios=(1.67, 1),
        height_ratios=(1, 1),
        left=0.035,
        right=0.985,
        bottom=0.06,
        top=0.83,
        wspace=0.025,
        hspace=0.055,
    )
    main = fig.add_subplot(grid[:, 0])
    texture = fig.add_subplot(grid[0, 1])
    signal = fig.add_subplot(grid[1, 1])

    main.imshow(hero_rgb, origin="lower", extent=extent)
    main.scatter(
        ENTRANCE["easting"],
        ENTRANCE["northing"],
        marker="*",
        s=170,
        color=AMBER,
        edgecolor=BACKGROUND,
        linewidth=1.1,
        zorder=8,
    )
    main.annotate(
        "public entrance",
        (ENTRANCE["easting"], ENTRANCE["northing"]),
        xytext=(17, -23),
        textcoords="offset points",
        color=TEXT,
        fontsize=8.5,
        arrowprops={"arrowstyle": "-", "color": AMBER, "lw": 1},
    )
    _axis_base(main, "CANOPY-OFF TERRAIN", "Ground returns + 8 m local relief")
    _add_scale_bar(main, 250)

    texture.imshow(
        micro,
        cmap=RELIEF_CMAP,
        origin="lower",
        extent=extent,
        vmin=-micro_limit,
        vmax=micro_limit,
    )
    _axis_base(texture, "MICRO-RELIEF", "Fine surface continuity")

    signal.imshow(
        hillshade,
        cmap="gray",
        origin="lower",
        extent=extent,
        vmin=0.08,
        vmax=0.98,
    )
    signal.imshow(overlay, origin="lower", extent=extent)
    _axis_base(signal, "LANDFORM CONTEXT", "Cyan lows / amber highs")

    for ax in (main, texture, signal):
        ax.set_xlim(bounds[0], bounds[1])
        ax.set_ylim(bounds[2], bounds[3])

    fig.text(
        0.035,
        0.935,
        "BIG HILL SPRINGS",
        color=TEXT,
        fontsize=32,
        fontweight="bold",
    )
    fig.text(
        0.035,
        0.875,
        "A public LiDAR reading of creek, terrace, trail, and slope",
        color=CYAN,
        fontsize=15,
    )
    fig.text(
        0.985,
        0.026,
        "Calgary West 2020 | Terrain context only | Protected locations withheld",
        color=MUTED,
        fontsize=9,
        ha="right",
    )
    fig.savefig(output_path, dpi=150, facecolor=BACKGROUND)
    plt.close(fig)
    _stamp_png(output_path, "Big Hill Springs LiDAR hero", "hero")


def _tile_record(record, path, point_count):
    return {
        "name": record["name"],
        "url": record["url"],
        "project": record["project"],
        "bytes": int(path.stat().st_size),
        "point_count": int(point_count),
    }


def run(force_crop=False):
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    for record in TILES:
        _download_tile(record, RAW_DIR / record["name"])

    tile_paths = [RAW_DIR / record["name"] for record in TILES]
    if CROP_CACHE.exists() and not force_crop:
        with np.load(CROP_CACHE) as cached:
            crop = {
                "xyz": cached["xyz"],
                "classification": cached["classification"],
                "intensity": cached["intensity"],
                "source_point_counts": cached["source_point_counts"].tolist(),
            }
    else:
        crop = stream_crop(tile_paths, BOUNDS)
        np.savez(
            CROP_CACHE,
            xyz=crop["xyz"],
            classification=crop["classification"],
            intensity=crop["intensity"],
            source_point_counts=np.asarray(crop["source_point_counts"], dtype=np.int64),
            bounds=np.asarray(BOUNDS, dtype=np.float64),
        )

    point_count = len(crop["classification"])
    ground_count = int(np.count_nonzero(crop["classification"] == 2))
    resolution_m = choose_resolution(ground_count, BOUNDS)
    dem, observed = make_dem(
        crop["xyz"],
        crop["classification"],
        BOUNDS,
        resolution_m,
    )
    products = derive_terrain_products(dem, resolution_m)
    hillshade = multidirectional_hillshade(dem, resolution_m)

    outputs = {
        "coverage": IMAGE_DIR / "big_hill_springs_coverage.png",
        "terrain": IMAGE_DIR / "big_hill_springs_terrain.png",
        "landforms": IMAGE_DIR / "big_hill_springs_landforms.png",
        "hero": IMAGE_DIR / "big_hill_springs_hero.png",
    }
    render_coverage(hillshade, BOUNDS, outputs["coverage"])
    render_terrain(hillshade, products, BOUNDS, outputs["terrain"])
    render_landforms(hillshade, products, BOUNDS, outputs["landforms"])
    render_hero(hillshade, products, BOUNDS, outputs["hero"])

    tile_records = [
        _tile_record(record, path, count)
        for record, path, count in zip(
            TILES, tile_paths, crop["source_point_counts"], strict=True
        )
    ]
    image_paths = [path.relative_to(ROOT).as_posix() for path in outputs.values()]
    manifest = build_public_manifest(
        tile_records,
        point_count,
        ground_count,
        resolution_m,
        image_paths,
    )
    manifest["analysis"]["observed_cell_fraction"] = float(observed.mean())
    validate_public_payload(manifest)
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    return {
        "point_count": point_count,
        "ground_count": ground_count,
        "resolution_m": resolution_m,
        "observed_cell_fraction": float(observed.mean()),
        "outputs": outputs,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Render a public park-scale LiDAR scout for Big Hill Springs."
    )
    parser.add_argument(
        "--force-crop",
        action="store_true",
        help="Re-read source tiles instead of reusing the local crop cache.",
    )
    args = parser.parse_args()
    result = run(force_crop=args.force_crop)
    print(
        "Big Hill Springs scout complete: "
        f"{result['point_count']:,} retained points, "
        f"{result['ground_count']:,} ground, "
        f"{result['resolution_m']:.2f} m DTM, "
        f"{result['observed_cell_fraction']:.1%} observed cells."
    )
    for name, path in result["outputs"].items():
        print(f"  {name}: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
