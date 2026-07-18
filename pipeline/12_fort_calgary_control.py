# 12 - Focused Fort Calgary high-density control artifact.
#
# Reads the already-built per-site slice from sites/fort_calgary_nwmp_1875
# and renders a tighter control crop around the public Fort Calgary coordinate.
# This is a data-quality test, not a new archaeological confirmation.
#
# Usage:
#   python pipeline/12_fort_calgary_control.py
import importlib.util
import json
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import numpy as np
from PIL import Image
from PIL.PngImagePlugin import PngInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SITE_DIR = ROOT / "sites" / "fort_calgary_nwmp_1875"
NPZ = SITE_DIR / "slice.npz"
DETECTIONS = SITE_DIR / "detections.json"
OUT_DIR = ROOT / "docs" / "images"
SUMMARY = ROOT / "data" / "fort_calgary_control.json"

SITE = {
    "name": "Fort Calgary (NWMP 1875)",
    "lat": 51.0453,
    "lon": -114.0431,
    "earth": "https://earth.google.com/web/@51.045300,-114.043100,700a,1120d,35y,0h,0t,0r",
}

# The public coordinate falls near the south edge of the generic 500 m slice.
# This crop keeps the site coordinate, the south-bank terrace, and the visible
# rectilinear interpretive/terrain features in one frame.
FOCUS = {
    "x0": 95.0,
    "x1": 425.0,
    "y0": 0.0,
    "y1": 245.0,
    "label_xy": (168.0, 84.0),
}


def _load(name, file_name):
    spec = importlib.util.spec_from_file_location(name, HERE / file_name)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


viz = _load("stage_visuals", "04_stage_visuals.py")


def stamp(path, title):
    with Image.open(path) as opened:
        im = opened.copy()
    meta = PngInfo()
    for key, value in [
        ("SiteName", SITE["name"]),
        ("Lat", str(SITE["lat"])),
        ("Lon", str(SITE["lon"])),
        ("GoogleEarthURL", SITE["earth"]),
        ("Artifact", title),
        ("Caveat", "high-density public LiDAR control artifact, not a new confirmation"),
    ]:
        meta.add_text(key, value)
    im.save(path, pnginfo=meta)


def crop_data():
    d = np.load(NPZ)
    xyz = d["xyz"].astype(np.float64)
    cls = d["cls"]
    origin = d["origin"].astype(float)
    mask = (
        (cls == 2)
        & (xyz[:, 0] >= FOCUS["x0"])
        & (xyz[:, 0] <= FOCUS["x1"])
        & (xyz[:, 1] >= FOCUS["y0"])
        & (xyz[:, 1] <= FOCUS["y1"])
    )
    pts = xyz[mask].copy()
    pts[:, 0] -= FOCUS["x0"]
    pts[:, 1] -= FOCUS["y0"]
    return pts, origin, xyz, cls


def load_hits():
    if not DETECTIONS.exists():
        return []
    hits = json.loads(DETECTIONS.read_text(encoding="utf-8"))
    kept = []
    for hit in hits:
        x, y = hit["local"]
        if FOCUS["x0"] <= x <= FOCUS["x1"] and FOCUS["y0"] <= y <= FOCUS["y1"]:
            h = dict(hit)
            h["focus_local"] = [round(x - FOCUS["x0"], 1), round(y - FOCUS["y0"], 1)]
            kept.append(h)
    return kept


def render_base(ax, dem, shade, rel, width, height, title, show_rel=True):
    ax.imshow(shade, cmap="gray", origin="lower", extent=[0, width, 0, height])
    if show_rel:
        ax.imshow(rel, cmap="RdBu_r", origin="lower", alpha=0.42, extent=[0, width, 0, height])
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.text(
        0.03,
        0.95,
        title,
        transform=ax.transAxes,
        va="top",
        ha="left",
        color="#f0f6fc",
        fontsize=12,
        fontweight="bold",
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )


def render():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pts, origin, all_xyz, cls = crop_data()
    hits = load_hits()
    res = 0.15
    dem, _ = viz.make_dem(pts, res)
    shade = viz.multishade(dem, res, ve=3, alt=40)
    fine = viz.lrm(dem, res, max(2 * res, 0.45), 6.0)
    rel = np.clip(fine, -0.28, 0.28) / 0.56 + 0.5
    height, width = dem.shape[0] * res, dem.shape[1] * res

    outputs = {}
    closeup = OUT_DIR / "fort_calgary_control_closeup.png"
    fig, ax = plt.subplots(figsize=(13, 13 * height / width), dpi=180)
    fig.patch.set_facecolor("#0d1117")
    render_base(
        ax,
        dem,
        shade,
        rel,
        width,
        height,
        "FORT CALGARY CONTROL - 89.5 pts/m2 slice, focused public-coordinate crop",
    )
    lx, ly = FOCUS["label_xy"][0] - FOCUS["x0"], FOCUS["label_xy"][1] - FOCUS["y0"]
    ax.add_patch(plt.Circle((lx, ly), 38, fill=False, color="#00e5ff", lw=2.0, ls="--"))
    ax.text(
        lx,
        ly + 42,
        "PUBLIC FORT CALGARY COORDINATE",
        color="#00e5ff",
        ha="center",
        va="bottom",
        fontsize=10,
        fontweight="bold",
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )
    plt.tight_layout(pad=0)
    plt.savefig(closeup, facecolor="#0d1117", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    stamp(closeup, "Fort Calgary focused DTM/LRM close-up")
    outputs["closeup"] = str(closeup)

    lrm_path = OUT_DIR / "fort_calgary_control_lrm.png"
    fig, ax = plt.subplots(figsize=(13, 13 * height / width), dpi=180)
    fig.patch.set_facecolor("#0d1117")
    ax.imshow(fine, cmap="RdBu_r", origin="lower", vmin=-0.28, vmax=0.28,
              extent=[0, width, 0, height])
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.text(
        0.03,
        0.95,
        "FORT CALGARY CONTROL - local relief model, coarse 6 m",
        transform=ax.transAxes,
        va="top",
        ha="left",
        color="#f0f6fc",
        fontsize=12,
        fontweight="bold",
        path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")],
    )
    plt.tight_layout(pad=0)
    plt.savefig(lrm_path, facecolor="#0d1117", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    stamp(lrm_path, "Fort Calgary focused LRM")
    outputs["lrm"] = str(lrm_path)

    detect_path = OUT_DIR / "fort_calgary_control_detections.png"
    fig, ax = plt.subplots(figsize=(13, 13 * height / width), dpi=180)
    fig.patch.set_facecolor("#0d1117")
    render_base(
        ax,
        dem,
        shade,
        rel,
        width,
        height,
        "FORT CALGARY CONTROL - pit-scale detections in focused crop",
    )
    for hit in hits:
        x, y = hit["focus_local"]
        ax.add_patch(plt.Circle((x, y), 5.5, fill=False, color="#ffd166", lw=1.4))
    plt.tight_layout(pad=0)
    plt.savefig(detect_path, facecolor="#0d1117", bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    stamp(detect_path, "Fort Calgary focused detection overlay")
    outputs["detections"] = str(detect_path)

    hero = OUT_DIR / "fort_calgary_control_hero.png"
    imgs = [Image.open(closeup).convert("RGB"), Image.open(lrm_path).convert("RGB")]
    thumbs = []
    for im in imgs:
        im.thumbnail((1000, 760), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (1000, 760), "#0d1117")
        canvas.paste(im, ((1000 - im.width) // 2, (760 - im.height) // 2))
        thumbs.append(canvas)
    combined = Image.new("RGB", (2000, 760), "#0d1117")
    combined.paste(thumbs[0], (0, 0))
    combined.paste(thumbs[1], (1000, 0))
    combined.save(hero, quality=94)
    stamp(hero, "Fort Calgary focused control hero")
    outputs["hero"] = str(hero)

    crop_area = (FOCUS["x1"] - FOCUS["x0"]) * (FOCUS["y1"] - FOCUS["y0"])
    total_area = np.ptp(all_xyz[:, 0]) * np.ptp(all_xyz[:, 1])
    payload = {
        "site": SITE["name"],
        "lat": SITE["lat"],
        "lon": SITE["lon"],
        "google_earth_url": SITE["earth"],
        "source_slice": str(NPZ),
        "slice_points": int(len(all_xyz)),
        "slice_density_pts_m2": round(float(len(all_xyz) / total_area), 1),
        "slice_ground_fraction": round(float((cls == 2).mean()), 3),
        "focus_local_box_m": [FOCUS["x0"], FOCUS["x1"], FOCUS["y0"], FOCUS["y1"]],
        "focus_utm_box": [
            round(float(origin[0] + FOCUS["x0"]), 1),
            round(float(origin[0] + FOCUS["x1"]), 1),
            round(float(origin[1] + FOCUS["y0"]), 1),
            round(float(origin[1] + FOCUS["y1"]), 1),
        ],
        "focus_ground_points": int(len(pts)),
        "focus_ground_density_pts_m2": round(float(len(pts) / crop_area), 1),
        "detections_in_focus_crop": len(hits),
        "top_focus_detections": hits[:12],
        "outputs": outputs,
        "caveat": "context/control artifact; not a new archaeological confirmation",
    }
    SUMMARY.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    render()
