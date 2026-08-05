# 18 - Assemble README-facing Cluny artifacts.
#
# Takes the refreshed local Cluny scout outputs in sites/_scout and rebuilds the
# public-facing artifacts under sites/cluny_fortified_village. These are
# deliberately caveated as approximate/context images for a sensitive National
# Historic Site on Siksika Nation land.
#
# Usage:
#   python pipeline/18_cluny_readme_artifacts.py
import math
import shutil
from pathlib import Path

import importlib.util
import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from PIL.PngImagePlugin import PngInfo

ROOT = Path(__file__).resolve().parents[1]
PIPELINE = ROOT / "pipeline"
SCOUT = ROOT / "sites" / "_scout"
OUT = ROOT / "sites" / "cluny_fortified_village"

APPROX_LAT = 50.77425
APPROX_LON = -112.83845
APPROX_E = 370377.0
APPROX_N = 5626332.0


def load_stage_visuals():
    spec = importlib.util.spec_from_file_location("stage_visuals", PIPELINE / "04_stage_visuals.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def earth_url(lat=APPROX_LAT, lon=APPROX_LON, eye_m=800, tilt=35):
    return (f"https://earth.google.com/web/@{lat:.6f},{lon:.6f},"
            f"{eye_m:.0f}a,{eye_m * 1.6:.0f}d,{tilt}y,0h,0t,0r")


def stamp(path, title):
    with Image.open(path) as opened:
        im = opened.copy()
    meta = PngInfo()
    for key, value in [
        ("Artifact", title),
        ("SiteName", "Cluny Fortified Village / Earthlodge Village NHS"),
        ("Lat", f"{APPROX_LAT}"),
        ("Lon", f"{APPROX_LON}"),
        ("GoogleEarthURL", earth_url()),
        ("Caveat", "approximate public terrain-context artifact; not a confirmed feature coordinate"),
        ("DataProduct", "Siksika First Nation 2017 LiDAR-derived bare-earth DEM / LRM"),
    ]:
        meta.add_text(key, value)
    im.save(path, pnginfo=meta)


def copy_refreshed_scout_artifacts():
    OUT.mkdir(parents=True, exist_ok=True)
    mapping = {
        "hypso.png": "terrain_context_hypso.png",
        "cluny_verify.png": "candidate_zone_verify.png",
        "pit_cluster.png": "pit_cluster_verify.png",
        "closeup_lrm_mid.png": "flat_closeup_lrm.png",
    }
    outputs = []
    for src_name, dst_name in mapping.items():
        src = SCOUT / src_name
        dst = OUT / dst_name
        if not src.exists():
            raise FileNotFoundError(src)
        shutil.copy2(src, dst)
        stamp(dst, f"Cluny {dst.stem.replace('_', ' ')}")
        outputs.append(dst)
    return outputs


def render_annotated_closeup():
    viz = load_stage_visuals()
    data = np.load(SCOUT / "closeup.npz")
    dem = data["dem"].astype(np.float64)
    res = float(data["res"])
    e0, n0 = [float(v) for v in data["origin"]]
    h, w = dem.shape
    width_m, height_m = w * res, h * res
    shade = viz.multishade(dem, res, ve=5, alt=30)
    rel = np.clip(viz.lrm(dem, res, 0.8, 15.0), -0.10, 0.10)

    def xy(easting, northing):
        return easting - e0, northing - n0

    fig, ax = plt.subplots(figsize=(13, 13 * height_m / width_m), dpi=170)
    fig.patch.set_facecolor("#0d1117")
    ax.imshow(shade, cmap="gray", origin="lower", extent=[0, width_m, 0, height_m])
    ax.imshow(rel, cmap="RdBu_r", origin="lower", alpha=0.52, extent=[0, width_m, 0, height_m])

    cx, cy = xy(APPROX_E, APPROX_N)
    ax.add_patch(plt.Circle((cx, cy), 78, fill=False, color="#00e5ff", lw=2.1, ls="--"))
    ax.annotate(
        "approximate candidate zone",
        (cx, cy + 88),
        color="#00e5ff",
        fontsize=12,
        ha="center",
        fontweight="bold",
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )
    ax.annotate(
        "old Bow channel",
        xy(370185, 5626295),
        color="#8fd3ff",
        fontsize=11,
        rotation=67,
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )
    ax.annotate(
        "trail-rut fan",
        xy(370435, 5626310),
        color="#ffd166",
        fontsize=11,
        rotation=14,
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )
    ax.annotate(
        "modern dugouts",
        xy(370435, 5626215),
        color="#ff8fab",
        fontsize=11,
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )
    ax.set_xlim(0, width_m)
    ax.set_ylim(0, height_m)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    plt.tight_layout(pad=0.03)
    out = OUT / "dtm_annotated.png"
    plt.savefig(out, facecolor="#0d1117", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    stamp(out, "Cluny annotated candidate-zone DTM/LRM")
    return out


def fit_panel(path, size=(760, 520)):
    im = Image.open(path).convert("RGB")
    im.thumbnail((size[0], size[1] - 52), Image.Resampling.LANCZOS)
    panel = Image.new("RGB", size, "#0d1117")
    panel.paste(im, ((size[0] - im.width) // 2, 8))
    return panel


def font(size, bold=False):
    weight = "bold" if bold else "normal"
    prop = font_manager.FontProperties(family="DejaVu Sans", weight=weight)
    path = font_manager.findfont(prop, fallback_to_default=True)
    return ImageFont.truetype(path, size=size)


def build_hero():
    panels = [
        (OUT / "terrain_context_hypso.png", "context: upland, Bow flat, old channel"),
        (OUT / "dtm_annotated.png", "visible: trail ruts, channel edge, disturbed mound"),
        (OUT / "candidate_zone_verify.png", "verification: shallow pits, scattered ring fit"),
    ]
    panel_size = (760, 540)
    sheet = Image.new("RGB", (panel_size[0] * 3, panel_size[1] + 78), "#0d1117")
    draw = ImageDraw.Draw(sheet)
    title_font = font(24, bold=True)
    body_font = font(15)
    caption_font = font(15, bold=True)
    draw.text((18, 16), "Cluny Fortified Village - rebuilt LiDAR artifacts", fill="#f0f6fc", font=title_font)
    draw.text(
        (18, 42),
        "Approximate public terrain-context artifacts; visible landform signals, not a confirmed coordinate.",
        fill="#ffd166",
        font=body_font,
    )
    for idx, (path, caption) in enumerate(panels):
        panel = fit_panel(path, panel_size)
        x = idx * panel_size[0]
        sheet.paste(panel, (x, 78))
        draw.text((x + 14, panel_size[1] + 52), caption, fill="#f0f6fc", font=caption_font)
    out = OUT / "cluny_artifact_hero.png"
    sheet.save(out, quality=94)
    stamp(out, "Cluny README artifact hero")
    return out


def main():
    copied = copy_refreshed_scout_artifacts()
    annotated = render_annotated_closeup()
    hero = build_hero()
    for path in [*copied, annotated, hero]:
        print(path)


if __name__ == "__main__":
    main()
