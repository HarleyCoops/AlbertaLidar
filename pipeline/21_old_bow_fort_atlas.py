"""Build the evidence-led Old Bow Fort forensic atlas."""

import json
from pathlib import Path
import textwrap
from typing import NamedTuple, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, Polygon, Rectangle
import numpy as np
from PIL import Image
from pyproj import Geod
from pyproj import Transformer
from scipy import ndimage


ALLOWED_EVIDENCE_STATUSES = {
    "primary-confirmed",
    "published-account",
    "owner-derived",
    "measured",
    "interpretive",
    "unresolved",
    "cataloged",
}
REQUIRED_SOURCE_IDS = {
    "1eh0onu0yUnxspN_xa92huE2vIUlDAxzt",
    "1oT3arypAxobzaZwtKRSE4hrxBKtfZbug",
    "1Y6aKGNQenc3dyipSp3j38WYuXuna0Bp3",
    "1fZYvLF9IFfuxifizir4Bi9AnhJ9q0lp7",
    "18iGngBPVqz0ph1jezJ9qj3DoF4cg4bj3fOeHDikOnZU",
}
REQUIRED_ARTIFACT_ROLES = {
    "hero",
    "coordinates",
    "archaeology",
    "chronology",
    "modern_control",
}
REQUIRED_ARCHIVAL_ROLES = {
    "palliser_coordinate",
    "hector_arrival",
    "hector_departure",
    "macleod_description",
}
GEOD = Geod(ellps="WGS84")
BACKGROUND = "#0d1117"
PANEL = "#161b22"
INK = "#f0f3f6"
MUTED = "#9da7b3"
CYAN = "#00e5ff"
AMBER = "#ffd166"
RED = "#ff7b72"
TERRAIN_CMAP = LinearSegmentedColormap.from_list(
    "old_bow_atlas", ["#111820", "#33414a", "#8c948c", "#d4cbb7"]
)


class TerrainContext(NamedTuple):
    dem: np.ndarray
    hillshade: np.ndarray
    lrm: np.ndarray
    stable_mask: np.ndarray
    extent_m: tuple[float, float, float, float]
    resolution_m: float
    crop_origin_utm: tuple[float, float]
    candidate_local_m: tuple[float, float]
    source_points: int
    source_epsg: int


def dms_to_decimal(
    degrees: int, minutes: int, seconds: float, hemisphere: str
) -> float:
    """Convert a cardinal DMS coordinate to signed decimal degrees."""
    cardinal = hemisphere.upper()
    if cardinal not in {"N", "S", "E", "W"}:
        raise ValueError("hemisphere must be N, S, E, or W")
    if minutes < 0 or minutes >= 60 or seconds < 0 or seconds >= 60:
        raise ValueError("minutes and seconds must be within a degree")
    decimal = abs(float(degrees)) + minutes / 60.0 + seconds / 3600.0
    return -decimal if cardinal in {"S", "W"} else decimal


def geodesic_distance_m(a: Sequence[float], b: Sequence[float]) -> float:
    """Return WGS84 geodesic distance between ``[lat, lon]`` pairs."""
    if len(a) != 2 or len(b) != 2:
        raise ValueError("coordinates must be [latitude, longitude]")
    _, _, distance = GEOD.inv(float(a[1]), float(a[0]), float(b[1]), float(b[0]))
    return abs(float(distance))


def validate_evidence(evidence: dict) -> None:
    """Validate the public claim, canonical sources, and artifact contract."""
    required = {
        "verdict",
        "coordinates",
        "sources",
        "observations",
        "lidar",
        "modern_land_use",
        "archival_assets",
        "artifacts",
    }
    missing = required - evidence.keys()
    if missing:
        raise ValueError(f"evidence manifest is missing: {sorted(missing)}")
    if evidence["verdict"].get("status") != "leading candidate":
        raise ValueError("Old Bow Fort public status must be leading candidate")

    qualification = evidence["coordinates"]["nesbitt_reported"].get(
        "qualification", ""
    )
    if "owner's research notes" not in qualification:
        raise ValueError(
            "Nesbitt coordinate must be qualified as reported in the owner's research notes"
        )

    source_ids = set()
    for source in evidence["sources"]:
        if not source.get("id") or not source.get("title"):
            raise ValueError("every source requires an id and title")
        if source.get("status") not in ALLOWED_EVIDENCE_STATUSES:
            raise ValueError(f"invalid source status for {source['title']}")
        source_ids.add(source["id"])
    missing_sources = REQUIRED_SOURCE_IDS - source_ids
    if missing_sources:
        raise ValueError(f"canonical source IDs missing: {sorted(missing_sources)}")

    if set(evidence["artifacts"]) != REQUIRED_ARTIFACT_ROLES:
        raise ValueError("evidence manifest must define the five atlas artifacts")
    for role, artifact in evidence["artifacts"].items():
        if not artifact.get("path", "").startswith("docs/images/"):
            raise ValueError(f"artifact {role} must be stored under docs/images")

    if set(evidence["archival_assets"]) != REQUIRED_ARCHIVAL_ROLES:
        raise ValueError("evidence manifest must define four archival assets")
    for role, asset in evidence["archival_assets"].items():
        if asset.get("display_mode") not in {"crop", "transcription"}:
            raise ValueError(f"archival asset {role} has an invalid display mode")
        for field in ("source_id", "page", "inspection_status", "rights"):
            if not asset.get(field):
                raise ValueError(f"archival asset {role} is missing {field}")
        if asset["inspection_status"] != "page-confirmed":
            raise ValueError(f"archival asset {role} must be page-confirmed")
        if asset["display_mode"] == "crop" and not asset.get("path", "").startswith(
            "docs/images/sources/old_bow_fort/"
        ):
            raise ValueError(f"archival crop {role} must be stored with provenance")
        if asset["display_mode"] == "transcription" and len(
            asset.get("transcription", "")
        ) < 20:
            raise ValueError(f"archival transcription {role} is too short")


def load_evidence(path: Path) -> dict:
    """Load, validate, and recompute coordinate comparisons."""
    evidence = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_evidence(evidence)
    coordinates = evidence["coordinates"]
    f1 = coordinates["f1_candidate"]["wgs84"]
    coordinates["nesbitt_to_f1_m"] = geodesic_distance_m(
        coordinates["nesbitt_reported"]["wgs84"], f1
    )
    coordinates["palliser_final_to_f1_km"] = geodesic_distance_m(
        coordinates["palliser_final"]["wgs84"], f1
    ) / 1000.0
    coordinates["palliser_individual_to_f1_km"] = geodesic_distance_m(
        coordinates["palliser_individual"]["wgs84"], f1
    ) / 1000.0
    return evidence


def _multidirectional_hillshade(dem: np.ndarray, resolution_m: float) -> np.ndarray:
    smoothed = ndimage.gaussian_filter(dem, 1.2)
    gy, gx = np.gradient(smoothed * 2.6, resolution_m)
    slope = np.pi / 2 - np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    altitude = np.radians(42)
    shades = []
    for azimuth in (225, 270, 315, 360):
        azimuth_rad = np.radians(azimuth)
        shades.append(
            np.clip(
                np.sin(altitude) * np.sin(slope)
                + np.cos(altitude)
                * np.cos(slope)
                * np.cos((azimuth_rad - np.pi / 2) - aspect),
                0,
                1,
            )
        )
    return np.mean(shades, axis=0)


def _fill_dtm(
    ground: np.ndarray,
    crop_bounds: Sequence[float],
    resolution_m: float,
) -> np.ndarray:
    x0, x1, y0, y1 = (float(value) for value in crop_bounds)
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
    return dem


def build_terrain_context(slice_path: Path, evidence: dict) -> TerrainContext:
    """Build the shared measured surface used by every atlas plate."""
    source = np.load(slice_path)
    xyz = source["xyz"].astype(np.float64)
    classifications = source["cls"]
    source_origin = source["origin"].astype(np.float64)
    x0, x1, y0, y1 = evidence["lidar"]["crop_bounds_local_m"]
    resolution_m = float(evidence["lidar"]["resolution_m"])
    selected = (
        (classifications == 2)
        & (xyz[:, 0] >= x0)
        & (xyz[:, 0] < x1)
        & (xyz[:, 1] >= y0)
        & (xyz[:, 1] < y1)
    )
    ground = xyz[selected]
    if not len(ground):
        raise ValueError("Old Bow Fort crop contains no classified ground returns")

    dem = _fill_dtm(ground, (x0, x1, y0, y1), resolution_m)
    fine_m = max(0.45, 2 * resolution_m)
    lrms = np.stack(
        [
            ndimage.gaussian_filter(dem, fine_m / resolution_m)
            - ndimage.gaussian_filter(dem, scale / resolution_m)
            for scale in evidence["lidar"]["lrm_coarse_scales_m"]
        ]
    )
    threshold = float(evidence["lidar"]["stable_threshold_m"])
    recurrence = (np.count_nonzero(lrms <= -threshold, axis=0) >= 2) | (
        np.count_nonzero(lrms >= threshold, axis=0) >= 2
    )
    labels, count = ndimage.label(recurrence)
    component_cells = np.bincount(labels.ravel(), minlength=count + 1)
    component_area = component_cells * resolution_m * resolution_m
    keep = (component_area >= 0.8) & (component_area <= 40.0)
    keep[0] = False
    stable = keep[labels]

    epsg = int(source["epsg"]) if "epsg" in source else 2955
    crop_origin = (float(source_origin[0] + x0), float(source_origin[1] + y0))
    candidate = evidence["coordinates"]["f1_candidate"]["wgs84"]
    transformer = Transformer.from_crs(4326, epsg, always_xy=True)
    candidate_e, candidate_n = transformer.transform(candidate[1], candidate[0])
    candidate_local = (
        float(candidate_e - crop_origin[0]),
        float(candidate_n - crop_origin[1]),
    )
    return TerrainContext(
        dem=dem,
        hillshade=_multidirectional_hillshade(dem, resolution_m),
        lrm=np.mean(lrms, axis=0),
        stable_mask=stable,
        extent_m=(0.0, float(x1 - x0), 0.0, float(y1 - y0)),
        resolution_m=resolution_m,
        crop_origin_utm=crop_origin,
        candidate_local_m=candidate_local,
        source_points=int(len(ground)),
        source_epsg=epsg,
    )


def _dark_figure() -> plt.Figure:
    figure = plt.figure(figsize=(12, 6.75), dpi=200, facecolor=BACKGROUND)
    return figure


def _terrain_image(context: TerrainContext) -> np.ndarray:
    shade = np.clip(context.hillshade, 0, 1)
    base = TERRAIN_CMAP(shade)[..., :3]
    relief = np.clip(context.lrm / 0.30, -1, 1)
    cool = np.array([0.00, 0.90, 1.00])
    warm = np.array([1.00, 0.82, 0.40])
    negative = np.clip(-relief, 0, 1)[..., None]
    positive = np.clip(relief, 0, 1)[..., None]
    return np.clip(
        base * (1 - 0.28 * negative - 0.16 * positive)
        + cool * 0.22 * negative
        + warm * 0.10 * positive,
        0,
        1,
    )


def _draw_terrain(
    axis: plt.Axes,
    context: TerrainContext,
    show_stable: bool = True,
) -> None:
    axis.imshow(
        _terrain_image(context),
        origin="lower",
        extent=context.extent_m,
        interpolation="bilinear",
    )
    if show_stable and context.stable_mask.any() and not context.stable_mask.all():
        rows, columns = context.stable_mask.shape
        xs = np.linspace(0, context.extent_m[1], columns)
        ys = np.linspace(0, context.extent_m[3], rows)
        axis.contour(
            xs,
            ys,
            context.stable_mask.astype(np.uint8),
            levels=[0.5],
            colors=[CYAN],
            linewidths=0.85,
            alpha=0.88,
        )
    axis.set_xlim(context.extent_m[0], context.extent_m[1])
    axis.set_ylim(context.extent_m[2], context.extent_m[3])
    axis.set_aspect("equal")
    axis.set_axis_off()


def _north_and_scale(axis: plt.Axes, context: TerrainContext) -> None:
    width = context.extent_m[1]
    height = context.extent_m[3]
    axis.plot([7, 27], [7, 7], color=INK, lw=3, solid_capstyle="butt")
    axis.text(17, 9, "20 m", color=INK, ha="center", va="bottom", fontsize=7)
    axis.annotate(
        "N",
        xy=(width - 10, height - 9),
        xytext=(width - 10, height - 25),
        color=INK,
        ha="center",
        va="center",
        weight="bold",
        fontsize=8,
        arrowprops={"arrowstyle": "-|>", "color": INK, "lw": 1.5},
    )


def _candidate_polygon() -> np.ndarray:
    return np.asarray(
        [(36, 22), (94, 22), (94, 58), (66, 74), (36, 60)], dtype=float
    )


def _archive_image(repo_root: Path, evidence: dict, role: str) -> np.ndarray:
    asset = evidence["archival_assets"][role]
    return np.asarray(Image.open(repo_root / asset["path"]).convert("RGB"))


def _wrap(text: str, width: int) -> str:
    return textwrap.fill(text, width=width, break_long_words=False)


def _source_footer(
    figure: plt.Figure,
    evidence: dict,
    text: str,
    color: str = MUTED,
) -> None:
    figure.text(0.025, 0.018, text, color=color, fontsize=6.8, ha="left")
    figure.text(
        0.975,
        0.018,
        evidence["verdict"]["caveat"],
        color=MUTED,
        fontsize=6.8,
        ha="right",
    )


def _record(role: str, output_path: Path, evidence: dict, title: str) -> dict:
    return {
        "role": role,
        "path": str(output_path),
        "title": title,
        "status": evidence["verdict"]["status"],
        "caveat": evidence["verdict"]["caveat"],
    }


def render_evidence_hero(
    context: TerrainContext,
    evidence: dict,
    assets: dict,
    output_path: Path,
) -> dict:
    """Render the close-up public hero with measured ground dominant."""
    repo_root = Path(assets["repo_root"])
    figure = _dark_figure()
    terrain_axis = figure.add_axes([0.0, 0.0, 0.74, 1.0])
    _draw_terrain(terrain_axis, context)
    _north_and_scale(terrain_axis, context)

    candidate_x, candidate_y = context.candidate_local_m
    terrain_axis.scatter(
        [candidate_x], [candidate_y], s=95, facecolors="none", edgecolors=CYAN, lw=2.2
    )
    terrain_axis.annotate(
        "F1 measured center",
        xy=(candidate_x, candidate_y),
        xytext=(candidate_x + 14, candidate_y + 17),
        color=CYAN,
        fontsize=8,
        weight="bold",
        arrowprops={"arrowstyle": "-", "color": CYAN, "lw": 1.2},
    )
    terrain_axis.add_patch(
        Polygon(
            _candidate_polygon(),
            closed=True,
            fill=False,
            edgecolor=AMBER,
            linewidth=1.5,
            linestyle=(0, (5, 4)),
            alpha=0.9,
        )
    )
    terrain_axis.text(
        93,
        63,
        "text-constrained\nfort-scale outline",
        color=AMBER,
        fontsize=7.5,
        ha="right",
    )

    figure.patches.append(
        Rectangle(
            (0, 0.70),
            0.74,
            0.30,
            transform=figure.transFigure,
            color=BACKGROUND,
            alpha=0.80,
            zorder=2,
        )
    )
    figure.text(0.035, 0.925, "OLD BOW FORT", color=INK, fontsize=30, weight="bold")
    figure.text(
        0.037,
        0.875,
        "WHERE THE RECORDS MEET THE GROUND",
        color=CYAN,
        fontsize=11,
        weight="bold",
    )
    figure.text(
        0.037,
        0.785,
        "The reported Nesbitt archaeological coordinate falls 12.66 m from the F1 LiDAR center.\n"
        "That convergence makes F1 the leading candidate; excavation is still required.",
        color=INK,
        fontsize=10.5,
        linespacing=1.5,
    )

    manuscript_axis = figure.add_axes([0.74, 0.40, 0.26, 0.60], facecolor=PANEL)
    manuscript_axis.imshow(_archive_image(repo_root, evidence, "hector_departure"))
    manuscript_axis.set_axis_off()
    figure.text(0.765, 0.935, "HECTOR / 11 AUG 1858", color=AMBER, fontsize=8, weight="bold")
    figure.text(
        0.765,
        0.405,
        '"Start from Bow Fort"',
        color=INK,
        fontsize=9,
        style="italic",
    )

    result_axis = figure.add_axes([0.74, 0.0, 0.26, 0.40], facecolor=INK)
    result_axis.imshow(_archive_image(repo_root, evidence, "palliser_coordinate"))
    result_axis.set_axis_off()
    figure.text(0.765, 0.355, "PALLISER / 15-16 AUG 1858", color=AMBER, fontsize=8, weight="bold")
    _source_footer(
        figure,
        evidence,
        "NRCan Upper Bow River LiDAR (2015) | cyan = measured relief | amber = interpretation",
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, facecolor=BACKGROUND, dpi=200)
    plt.close(figure)
    return _record("hero", output_path, evidence, evidence["artifacts"]["hero"]["title"])


def _dark_topographic(path: Path) -> np.ndarray:
    source = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.0
    red, green, blue = source[..., 0], source[..., 1], source[..., 2]
    luminance = source.mean(axis=2)
    generic = np.clip((1 - luminance) * 1.8, 0, 1)
    hydro = np.clip((blue - red) * 4.0, 0, 1)
    contour = np.clip((red - blue) * 2.0, 0, 1)
    dark = np.empty_like(source)
    dark[:] = np.asarray([13, 17, 23], dtype=np.float32) / 255.0
    dark += generic[..., None] * np.asarray([0.23, 0.25, 0.27])
    dark += hydro[..., None] * np.asarray([0.00, 0.42, 0.55])
    dark += contour[..., None] * np.asarray([0.32, 0.22, 0.12])
    return np.clip(dark, 0, 1)


def render_coordinate_convergence(
    context: TerrainContext,
    evidence: dict,
    output_path: Path,
    repo_root: Path | None = None,
) -> dict:
    """Render official topography and coordinate comparisons at two scales."""
    if repo_root is None:
        repo_root = Path(__file__).resolve().parents[1]
    topo = evidence["topographic_context"]
    bbox = topo["bbox_wgs84"]
    map_extent = [bbox[0], bbox[2], bbox[1], bbox[3]]
    map_image = _dark_topographic(repo_root / topo["path"])
    figure = _dark_figure()
    map_axis = figure.add_axes([0.04, 0.14, 0.92, 0.72], facecolor=BACKGROUND)
    map_axis.imshow(map_image, extent=map_extent, origin="upper", aspect="auto")
    map_axis.set_xlim(bbox[0], bbox[2])
    map_axis.set_ylim(bbox[1], bbox[3])
    map_axis.tick_params(colors=MUTED, labelsize=7)
    for spine in map_axis.spines.values():
        spine.set_color("#30363d")

    coords = evidence["coordinates"]
    f1 = coords["f1_candidate"]["wgs84"]
    nesbitt = coords["nesbitt_reported"]["wgs84"]
    palliser_final = coords["palliser_final"]["wgs84"]
    palliser_individual = coords["palliser_individual"]["wgs84"]
    for point, color, marker, size in (
        (palliser_individual, AMBER, "^", 62),
        (palliser_final, AMBER, "s", 62),
        (f1, CYAN, "o", 80),
    ):
        map_axis.scatter(
            point[1], point[0], c=color, marker=marker, s=size, edgecolors=BACKGROUND, lw=1.1, zorder=5
        )
    map_axis.plot(
        [palliser_individual[1], f1[1]],
        [palliser_individual[0], f1[0]],
        color=AMBER,
        lw=1.2,
        alpha=0.75,
    )
    map_axis.plot(
        [palliser_final[1], f1[1]],
        [palliser_final[0], f1[0]],
        color=AMBER,
        lw=1.2,
        alpha=0.75,
    )
    map_axis.text(
        palliser_individual[1] + 0.002,
        palliser_individual[0] + 0.002,
        "Palliser individual\n9.74 km",
        color=AMBER,
        fontsize=7.5,
    )
    map_axis.text(
        palliser_final[1] + 0.002,
        palliser_final[0] - 0.006,
        "Palliser combined\n5.53 km",
        color=AMBER,
        fontsize=7.5,
    )
    map_axis.text(f1[1] - 0.002, f1[0] + 0.002, "F1", color=CYAN, fontsize=8, weight="bold", ha="right")

    inset = figure.add_axes([0.675, 0.205, 0.255, 0.285], facecolor=PANEL)
    inset.imshow(map_image, extent=map_extent, origin="upper", aspect="auto")
    inset.set_xlim(-115.0005, -114.989)
    inset.set_ylim(51.1385, 51.148)
    inset.scatter(f1[1], f1[0], s=95, facecolors="none", edgecolors=CYAN, lw=2, zorder=6)
    inset.scatter(nesbitt[1], nesbitt[0], s=34, c=INK, marker="x", lw=1.6, zorder=6)
    inset.plot([nesbitt[1], f1[1]], [nesbitt[0], f1[0]], color=CYAN, lw=1.4)
    inset.text(-114.9999, 51.1470, "12.66 m", color=CYAN, fontsize=8, weight="bold")
    inset.text(
        -114.9999,
        51.1392,
        "Nesbitt point is reported\nin the owner's research notes",
        color=INK,
        fontsize=6.5,
    )
    inset.set_xticks([])
    inset.set_yticks([])
    for spine in inset.spines.values():
        spine.set_color(CYAN)
        spine.set_linewidth(1.0)

    figure.text(0.04, 0.94, "THREE COORDINATE RECORDS", color=INK, fontsize=24, weight="bold")
    figure.text(
        0.04,
        0.892,
        "ONE CANDIDATE LANDSCAPE",
        color=CYAN,
        fontsize=11,
        weight="bold",
    )
    figure.text(
        0.96,
        0.905,
        "Palliser's astronomy constrains the valley.\nThe owner-reported archaeological point converges on F1.",
        color=INK,
        fontsize=8.3,
        ha="right",
    )
    _source_footer(
        figure,
        evidence,
        "Official context: NRCan CanVec hydrography + contours (WMS, retrieved 2026-08-08) | distances: WGS84 geodesic",
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, facecolor=BACKGROUND, dpi=200)
    plt.close(figure)
    return _record(
        "coordinates", output_path, evidence, evidence["artifacts"]["coordinates"]["title"]
    )


def render_archaeology_match(
    context: TerrainContext,
    evidence: dict,
    output_path: Path,
) -> dict:
    """Compare Macleod's recorded morphology with the measured relief."""
    figure = _dark_figure()
    terrain_axis = figure.add_axes([0.0, 0.0, 0.67, 1.0])
    _draw_terrain(terrain_axis, context)
    _north_and_scale(terrain_axis, context)
    candidate_x, candidate_y = context.candidate_local_m
    terrain_axis.scatter([candidate_x], [candidate_y], s=90, facecolors="none", edgecolors=CYAN, lw=2)
    polygon = _candidate_polygon()
    terrain_axis.add_patch(
        Polygon(
            polygon,
            closed=True,
            facecolor=(1.0, 0.82, 0.40, 0.07),
            edgecolor=AMBER,
            linewidth=2,
            linestyle=(0, (6, 4)),
        )
    )
    terrain_axis.text(39, 19, "approx. 58 m", color=AMBER, fontsize=7.5)
    terrain_axis.text(97, 43, "approx. 52 m", color=AMBER, fontsize=7.5, rotation=90, va="center")
    terrain_axis.annotate(
        "possible court-scale interior",
        xy=(65, 45),
        xytext=(12, 88),
        color=AMBER,
        fontsize=7.5,
        arrowprops={"arrowstyle": "-", "color": AMBER, "lw": 1.0},
    )

    text_axis = figure.add_axes([0.67, 0.0, 0.33, 1.0], facecolor=PANEL)
    text_axis.set_axis_off()
    text_axis.text(0.10, 0.92, "RECORDED FORM", color=AMBER, fontsize=8.5, weight="bold")
    text_axis.text(0.10, 0.855, "MACLEOD, 1931", color=INK, fontsize=20, weight="bold")
    text_axis.text(
        0.10,
        0.73,
        _wrap(evidence["archival_assets"]["macleod_description"]["transcription"], 37),
        color=INK,
        fontsize=9,
        linespacing=1.45,
    )
    comparisons = [
        ("Five-sided stockade", "compatible outline", AMBER),
        ("Fort-scale extent", "approx. 58 x 52 m", AMBER),
        ("Central court", "interior opening is plausible", AMBER),
        ("Eastern entrance", "not resolved in relief", MUTED),
        ("Southwest bastion", "not resolved in relief", MUTED),
        ("Eleven chimneys", "no eleven-point match asserted", RED),
    ]
    y = 0.62
    for label, result, color in comparisons:
        text_axis.plot([0.10, 0.17], [y, y], color=color, lw=3, transform=text_axis.transAxes)
        text_axis.text(0.21, y + 0.012, label, color=INK, fontsize=8.5, weight="bold", transform=text_axis.transAxes)
        text_axis.text(0.21, y - 0.030, result, color=color, fontsize=7.2, transform=text_axis.transAxes)
        y -= 0.085
    text_axis.text(
        0.10,
        0.075,
        _wrap("The amber geometry is a text-constrained test, not a recovered survey plan.", 40),
        color=MUTED,
        fontsize=7,
        linespacing=1.4,
    )
    figure.text(0.035, 0.94, "RECORDED MORPHOLOGY / MEASURED RELIEF", color=INK, fontsize=20, weight="bold")
    figure.text(0.037, 0.895, "CYAN IS OBSERVATION. AMBER IS INTERPRETATION.", color=CYAN, fontsize=9, weight="bold")
    _source_footer(
        figure,
        evidence,
        f"NRCan ground returns: {context.source_points:,} in crop | Macleod, Canadian Historical Review 12(4), pp. 407-410",
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, facecolor=BACKGROUND, dpi=200)
    plt.close(figure)
    return _record(
        "archaeology", output_path, evidence, evidence["artifacts"]["archaeology"]["title"]
    )


def render_august_chronology(
    evidence: dict,
    assets: dict,
    output_path: Path,
) -> dict:
    """Render the August 1858 evidence sequence with primary-source fragments."""
    repo_root = Path(assets["repo_root"])
    figure = _dark_figure()
    background_axis = figure.add_axes([0, 0, 1, 1], facecolor=BACKGROUND)
    background_axis.set_axis_off()
    background_axis.add_patch(Rectangle((0, 0), 1, 1, color=BACKGROUND))

    arrival_axis = figure.add_axes([0.0, 0.0, 0.27, 1.0])
    arrival_axis.imshow(_archive_image(repo_root, evidence, "hector_arrival"), cmap="gray")
    arrival_axis.set_axis_off()
    arrival_axis.add_patch(Rectangle((0, 0), 1, 1, transform=arrival_axis.transAxes, color=BACKGROUND, alpha=0.35))

    departure_axis = figure.add_axes([0.73, 0.0, 0.27, 1.0])
    departure_axis.imshow(_archive_image(repo_root, evidence, "hector_departure"))
    departure_axis.set_axis_off()
    departure_axis.add_patch(Rectangle((0, 0), 1, 1, transform=departure_axis.transAxes, color=BACKGROUND, alpha=0.38))

    center = figure.add_axes([0.22, 0.0, 0.56, 1.0], facecolor=BACKGROUND)
    center.set_xlim(0, 1)
    center.set_ylim(0, 1)
    center.set_axis_off()
    center.plot([0.20, 0.80], [0.48, 0.48], color="#39414a", lw=2)
    chronology = [
        (0.20, "AUG 7", "ARRIVAL", "Reached Old Bow Fort at sunset", CYAN),
        (0.40, "AUG 8-10", "FIELD CAMP", "Equipment prepared; instruments corrected", INK),
        (0.60, "AUG 11", "DEPARTURES", 'Hector: "Start from Bow Fort"', AMBER),
        (0.80, "AUG 15-16", "OBSERVATIONS", "Palliser's longitude calculations", AMBER),
    ]
    for x, date, label, detail, color in chronology:
        center.scatter([x], [0.48], s=105, facecolor=BACKGROUND, edgecolor=color, lw=2.1, zorder=4)
        center.text(x, 0.57, date, color=color, fontsize=9, weight="bold", ha="center")
        center.text(x, 0.39, label, color=INK, fontsize=7.5, weight="bold", ha="center")
        center.text(x, 0.29, _wrap(detail, 20), color=MUTED, fontsize=6.8, ha="center", linespacing=1.35)
    center.text(0.5, 0.90, "OLD BOW FORT / AUGUST 1858", color=INK, fontsize=23, weight="bold", ha="center")
    center.text(0.5, 0.845, "AN AUGUST PRIMARY-SOURCE SEQUENCE", color=CYAN, fontsize=9.5, weight="bold", ha="center")
    center.text(
        0.5,
        0.72,
        "The records place the expedition at the fort before the mountain parties divided.\n"
        "Palliser's astronomical work followed several days later.",
        color=INK,
        fontsize=8.5,
        ha="center",
        linespacing=1.5,
    )
    center.text(
        0.5,
        0.11,
        "Hector handwriting shown from owner-provided 1858 scans.\nPalliser's printed calculation is attributed separately.",
        color=MUTED,
        fontsize=7.2,
        ha="center",
        linespacing=1.4,
    )
    _source_footer(
        figure,
        evidence,
        "Sources: Hector logbook + itinerary; Palliser calculation sheet; expedition account extract, p. 99",
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, facecolor=BACKGROUND, dpi=200)
    plt.close(figure)
    return _record(
        "chronology", output_path, evidence, evidence["artifacts"]["chronology"]["title"]
    )


def render_f1_control(
    context: TerrainContext,
    evidence: dict,
    output_path: Path,
) -> dict:
    """Render modern campsite overlap as an explicit disturbance control."""
    figure = _dark_figure()
    terrain_axis = figure.add_axes([0.0, 0.0, 0.72, 1.0])
    _draw_terrain(terrain_axis, context)
    _north_and_scale(terrain_axis, context)
    x, y = context.candidate_local_m
    terrain_axis.add_patch(
        Circle((x, y), 15, facecolor=(1.0, 0.82, 0.40, 0.14), edgecolor=AMBER, lw=2, linestyle="--")
    )
    terrain_axis.add_patch(Circle((x, y), 6, facecolor="none", edgecolor=INK, lw=1.4, linestyle=":"))
    terrain_axis.scatter([x], [y], s=110, facecolors=BACKGROUND, edgecolors=CYAN, lw=2.4, zorder=6)
    terrain_axis.text(x + 3, y + 4, "F1 LiDAR center", color=CYAN, fontsize=8, weight="bold")
    terrain_axis.text(x + 12, y - 18, "15 m schematic uncertainty", color=AMBER, fontsize=7.5)
    terrain_axis.text(x - 5, y + 9, "6 m reported separation", color=INK, fontsize=7, ha="right")

    text_axis = figure.add_axes([0.72, 0.0, 0.28, 1.0], facecolor=PANEL)
    text_axis.set_axis_off()
    control = evidence["modern_land_use"]
    text_axis.text(0.10, 0.92, "MODERN CONTROL", color=AMBER, fontsize=9, weight="bold")
    text_axis.text(0.10, 0.84, "F1", color=INK, fontsize=30, weight="bold")
    text_axis.text(0.10, 0.79, "STONEY PARK CAMPGROUNDS", color=INK, fontsize=8.5, weight="bold")
    text_axis.text(
        0.10,
        0.66,
        _wrap(
            "The current campground crosswalk places the estimated F1 pad center about 6 m from the LiDAR target, inside a 15 m schematic uncertainty envelope.",
            36,
        ),
        color=INK,
        fontsize=8.5,
        linespacing=1.5,
    )
    text_axis.text(0.10, 0.50, "WHAT THIS CONTROLS", color=CYAN, fontsize=8, weight="bold")
    text_axis.text(
        0.10,
        0.36,
        _wrap("Modern overlap establishes disturbance risk and a competing formation process. It does not establish the age of the measured relief.", 36),
        color=INK,
        fontsize=8.2,
        linespacing=1.5,
    )
    text_axis.text(0.10, 0.22, "LABEL AUDIT", color=AMBER, fontsize=8, weight="bold")
    text_axis.text(
        0.10,
        0.12,
        _wrap(
            f"Current instruction: {control['current_label']}. Older owner note: {control['older_owner_note_label']}. The schematic-version discrepancy remains unresolved.",
            37,
        ),
        color=MUTED,
        fontsize=7.2,
        linespacing=1.45,
    )
    figure.text(0.035, 0.94, "F1 MODERN-LAND-USE CONTROL", color=INK, fontsize=21, weight="bold")
    figure.text(0.037, 0.895, "OVERLAP IS A TEST, NOT A REJECTION", color=CYAN, fontsize=9, weight="bold")
    _source_footer(
        figure,
        evidence,
        "Campground geometry is schematic; direction of the reported 6 m separation is not recorded",
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, facecolor=BACKGROUND, dpi=200)
    plt.close(figure)
    return _record(
        "modern_control", output_path, evidence, evidence["artifacts"]["modern_control"]["title"]
    )


def build_atlas(repo_root: Path, output_root: Path | None = None) -> list[dict]:
    """Build all five deterministic Old Bow Fort public artifacts."""
    repo_root = Path(repo_root)
    evidence = load_evidence(repo_root / "data" / "old_bow_fort_evidence.json")
    context = build_terrain_context(repo_root / evidence["lidar"]["slice_path"], evidence)
    assets = {"repo_root": str(repo_root)}

    def target(role: str) -> Path:
        declared = Path(evidence["artifacts"][role]["path"])
        if output_root is None:
            return repo_root / declared
        return Path(output_root) / declared.name

    records = [
        render_evidence_hero(context, evidence, assets, target("hero")),
        render_coordinate_convergence(
            context, evidence, target("coordinates"), repo_root=repo_root
        ),
        render_archaeology_match(context, evidence, target("archaeology")),
        render_august_chronology(evidence, assets, target("chronology")),
        render_f1_control(context, evidence, target("modern_control")),
    ]
    return records


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    print(json.dumps(build_atlas(root), indent=2))
