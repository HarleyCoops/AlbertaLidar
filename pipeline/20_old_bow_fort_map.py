"""Build the public Old Bow Fort evidence/reconstruction LiDAR plate.

The module keeps measured relief (cyan) visually distinct from the schematic
interpretation (amber). Coordinates supplied to ``render_paired_plate`` are
local metres from the southwest corner of the displayed crop.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy import ndimage


BACKGROUND = "#0d1117"
CYAN = "#00e5ff"
AMBER = "#ffd166"
INK = "#e6edf3"
MUTED = "#9da7b3"


def stable_anomaly_mask(lrms, threshold_m=0.12, min_scales=2):
    """Return cells whose signed relief anomaly recurs at multiple scales."""
    stack = np.asarray(lrms, dtype=np.float32)
    if stack.ndim != 3:
        raise ValueError("lrms must have shape (scales, rows, columns)")
    if not 1 <= min_scales <= stack.shape[0]:
        raise ValueError("min_scales must be within the supplied scale count")
    negative = np.count_nonzero(stack <= -abs(threshold_m), axis=0)
    positive = np.count_nonzero(stack >= abs(threshold_m), axis=0)
    return (negative >= min_scales) | (positive >= min_scales)


def render_paired_plate(
    dem,
    stable_mask,
    reconstruction,
    output_path,
    resolution_m,
    title="Old Bow Fort F1 - measured LiDAR and candidate interpretation",
):
    """Render equal-extent evidence and reconstruction panels over one DTM."""
    terrain = np.asarray(dem, dtype=np.float32)
    observed = np.asarray(stable_mask, dtype=bool)
    if terrain.ndim != 2 or observed.shape != terrain.shape:
        raise ValueError("dem and stable_mask must be matching 2-D arrays")

    height_m = terrain.shape[0] * float(resolution_m)
    width_m = terrain.shape[1] * float(resolution_m)
    extent = [0.0, width_m, 0.0, height_m]
    smoothed = ndimage.gaussian_filter(terrain, 1.2)
    gy, gx = np.gradient(smoothed * 2.5, resolution_m)
    slope = np.pi / 2 - np.arctan(np.hypot(gx, gy))
    aspects = np.arctan2(-gx, gy)
    shades = []
    altitude = np.radians(42)
    for azimuth in (225, 270, 315, 360):
        az = np.radians(azimuth)
        shades.append(
            np.clip(
                np.sin(altitude) * np.sin(slope)
                + np.cos(altitude)
                * np.cos(slope)
                * np.cos((az - np.pi / 2) - aspects),
                0,
                1,
            )
        )
    shade = np.mean(shades, axis=0)
    terrain_cmap = LinearSegmentedColormap.from_list(
        "old_bow_terrain", ["#141a20", "#53606a", "#d9d4c5"]
    )

    fig, axes = plt.subplots(1, 2, figsize=(14, 7.3), dpi=180, sharex=True, sharey=True)
    fig.patch.set_facecolor(BACKGROUND)
    for ax in axes:
        ax.set_facecolor(BACKGROUND)
        ax.imshow(shade, cmap=terrain_cmap, origin="lower", extent=extent, vmin=0, vmax=1)
        ax.set_xlim(0, width_m)
        ax.set_ylim(0, height_m)
        ax.set_aspect("equal")
        ax.tick_params(colors=MUTED, labelsize=8)
        for spine in ax.spines.values():
            spine.set_color("#30363d")
        ax.set_xlabel("local metres east", color=MUTED, fontsize=8)

    axes[0].set_ylabel("local metres north", color=MUTED, fontsize=8)
    axes[0].set_title("MEASURED RELIEF EVIDENCE", color=CYAN, fontsize=12, weight="bold")
    axes[1].set_title(
        "TEXT-CONSTRAINED INTERPRETATION", color=AMBER, fontsize=12, weight="bold"
    )

    if observed.any() and not observed.all():
        x = (np.arange(terrain.shape[1]) + 0.5) * resolution_m
        y = (np.arange(terrain.shape[0]) + 0.5) * resolution_m
        axes[0].contour(x, y, observed.astype(np.uint8), levels=[0.5], colors=[CYAN], linewidths=1.4)

    enclosure = reconstruction.get("enclosure", [])
    if enclosure:
        px, py = zip(*enclosure)
        axes[1].plot(px, py, color=AMBER, lw=2.1, linestyle="--")
    for polygon in reconstruction.get("building_footprints", []):
        if polygon:
            px, py = zip(*polygon)
            axes[1].plot(px, py, color=AMBER, lw=1.8)

    scale_m = 20 if width_m >= 80 else 10
    sx, sy = 0.07 * width_m, 0.07 * height_m
    for ax in axes:
        ax.plot([sx, sx + scale_m], [sy, sy], color=INK, lw=3, solid_capstyle="butt")
        ax.text(sx + scale_m / 2, sy + 0.018 * height_m, f"{scale_m} m", color=INK, ha="center", fontsize=7)
        ax.annotate(
            "N",
            xy=(0.92 * width_m, 0.90 * height_m),
            xytext=(0.92 * width_m, 0.78 * height_m),
            color=INK,
            ha="center",
            weight="bold",
            arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 1.4},
        )

    fig.suptitle(title, color=INK, fontsize=17, weight="bold", y=0.975)
    fig.text(
        0.5,
        0.018,
        "Cyan = measured relief  |  Amber = interpretation  |  archaeological origin not confirmed",
        color=MUTED,
        ha="center",
        fontsize=8.5,
    )
    fig.subplots_adjust(left=0.055, right=0.985, bottom=0.085, top=0.90, wspace=0.08)
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(target, facecolor=BACKGROUND)
    plt.close(fig)

    shared_extent = [0.0, width_m, 0.0, height_m]
    return {
        "output": str(target),
        "left_extent_m": shared_extent,
        "right_extent_m": shared_extent.copy(),
        "coordinate_role": "local metres from crop origin",
    }


def build_map_from_slice(
    slice_path,
    output_path,
    manifest_path,
    crop_bounds_local,
    reconstruction,
    resolution_m=0.2,
    coarse_scales_m=(6.0, 9.0, 12.0),
    threshold_m=0.12,
):
    """Derive a ground DTM, multi-scale evidence mask, plate, and audit manifest."""
    source = np.load(slice_path)
    xyz = source["xyz"].astype(np.float64)
    classification = source["cls"]
    source_origin = source["origin"].astype(np.float64)
    x0, x1, y0, y1 = (float(value) for value in crop_bounds_local)
    selected = (
        (classification == 2)
        & (xyz[:, 0] >= x0)
        & (xyz[:, 0] < x1)
        & (xyz[:, 1] >= y0)
        & (xyz[:, 1] < y1)
    )
    ground = xyz[selected]
    if not len(ground):
        raise ValueError("crop contains no classified ground returns")

    width = int(np.ceil((x1 - x0) / resolution_m))
    height = int(np.ceil((y1 - y0) / resolution_m))
    ix = np.clip(((ground[:, 0] - x0) / resolution_m).astype(int), 0, width - 1)
    iy = np.clip(((ground[:, 1] - y0) / resolution_m).astype(int), 0, height - 1)
    dem = np.full((height, width), -np.inf, dtype=np.float64)
    np.maximum.at(dem, (iy, ix), ground[:, 2])
    missing = ~np.isfinite(dem)
    if missing.any():
        nearest = ndimage.distance_transform_edt(
            missing, return_distances=False, return_indices=True
        )
        dem = dem[tuple(nearest)]

    fine_m = max(0.45, 2 * resolution_m)
    lrms = np.stack(
        [
            ndimage.gaussian_filter(dem, fine_m / resolution_m)
            - ndimage.gaussian_filter(dem, scale / resolution_m)
            for scale in coarse_scales_m
        ]
    )
    stable = stable_anomaly_mask(
        lrms, threshold_m=threshold_m, min_scales=min(2, len(coarse_scales_m))
    )
    labels, component_count = ndimage.label(stable)
    component_cells = np.bincount(labels.ravel())
    component_area_m2 = component_cells * resolution_m * resolution_m
    keep = (component_area_m2 >= 0.8) & (component_area_m2 <= 40.0)
    keep[0] = False
    stable = keep[labels]

    plate = render_paired_plate(
        dem,
        stable,
        reconstruction,
        output_path,
        resolution_m,
    )
    output_parts = Path(output_path).parts
    source_parts = Path(slice_path).parts
    plate["output"] = "/".join(output_parts[-3:])
    epsg = int(source["epsg"]) if "epsg" in source else 2955
    manifest = {
        **plate,
        "source_slice": "/".join(source_parts[-3:]),
        "source_crs": f"EPSG:{epsg}",
        "crop_bounds_local_m": [x0, x1, y0, y1],
        "crop_origin_utm": [float(source_origin[0] + x0), float(source_origin[1] + y0)],
        "ground_points": int(len(ground)),
        "ground_density_pts_m2": round(float(len(ground) / ((x1 - x0) * (y1 - y0))), 2),
        "resolution_m": float(resolution_m),
        "lrm_coarse_scales_m": [float(scale) for scale in coarse_scales_m],
        "stable_threshold_m": float(threshold_m),
        "stable_cells": int(stable.sum()),
        "stable_components": int(
            sum(keep[label] for label in range(1, component_count + 1))
        ),
        "status": "leading candidate",
        "caveat": "LiDAR candidate - archaeological origin not confirmed.",
        "modern_land_use_check": {
            "campground": "Stoney Park Campgrounds",
            "section": "F",
            "closest_campsite": "F1",
            "target_to_estimated_pad_center_m": 6,
            "map_uncertainty_m": 15,
            "method": "official campground schematic crosswalked to OSM Loop F road",
        },
    }
    manifest_target = Path(manifest_path)
    manifest_target.parent.mkdir(parents=True, exist_ok=True)
    manifest_target.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    repo = Path(__file__).resolve().parents[1]
    evidence = json.loads(
        (repo / "data" / "old_bow_fort_evidence.json").read_text(encoding="utf-8")
    )
    candidate_reconstruction = {
        "enclosure": [(36, 22), (94, 22), (94, 58), (66, 74), (36, 60), (36, 22)],
        "building_footprints": [
            [(40, 27), (53, 27), (53, 40), (40, 40), (40, 27)],
            [(55, 25), (68, 25), (68, 38), (55, 38), (55, 25)],
            [(70, 25), (84, 25), (84, 38), (70, 38), (70, 25)],
            [(82, 42), (94, 42), (94, 56), (82, 56), (82, 42)],
            [(62, 54), (77, 54), (77, 68), (62, 68), (62, 54)],
            [(36, 44), (50, 44), (50, 58), (36, 58), (36, 44)],
        ],
    }
    public_manifest = repo / "data" / "old_bow_fort_lidar_map.json"
    result = build_map_from_slice(
        repo / "sites" / "old_bow_fort" / "slice.npz",
        repo / "docs" / "images" / "old_bow_fort_lidar_foundations.png",
        public_manifest,
        crop_bounds_local=(300, 410, 245, 350),
        reconstruction=candidate_reconstruction,
        resolution_m=0.2,
        coarse_scales_m=(6, 9, 12),
        threshold_m=0.12,
    )
    result.update(
        {
            "site": "Old Bow Fort",
            "borden": "EgPr-?",
            "historic_observation_wgs84": [51.15, -115.072778],
            "search_anchor_wgs84": [51.1427778, -114.9961111],
            "search_anchor_role": "official Old Fort Creek mouth",
            "candidate_center_wgs84": [51.143114, -114.994567],
            "candidate_status": evidence["verdict"]["status"],
            "source_project": "NRCan Upper_Bow_River (2015)",
            "source_tile": "pc_082O02NW08NW_20151005.copc.laz",
            "source_tile_url": (
                "https://canelevation-lidar-point-clouds.s3.ca-central-1.amazonaws.com/"
                "pointclouds_nuagespoints/AB/Upper_Bow_River/"
                "pc_082O02NW08NW_20151005.copc.laz"
            ),
            "interpretation": evidence["verdict"]["caveat"],
            "reported_nesbitt_wgs84": evidence["coordinates"]["nesbitt_reported"][
                "wgs84"
            ],
            "reported_nesbitt_to_candidate_m": evidence["coordinates"][
                "nesbitt_to_f1_m"
            ],
            "reported_nesbitt_qualification": evidence["coordinates"][
                "nesbitt_reported"
            ]["qualification"],
            "modern_land_use_check": evidence["modern_land_use"],
        }
    )
    public_manifest.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
