# 04 — Render the pipeline stage visuals from the extracted slice (no Blender needed).
# Produces: raw-cloud splat, classification splat, ground-only splat,
# annotated DTM (hillshade + local relief model), oblique scene, fort closeup.
# Usage: python 04_stage_visuals.py [slice.npz] [out_dir]
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from PIL import Image
from scipy import ndimage


def splat(u, v, depth, colors, pres, pad=1):
    """Depth-sorted point splatting: far points first, near points overwrite."""
    o = np.argsort(-depth)
    u, v, colors = u[o], v[o], colors[o]
    W, H = int(u.max() / pres) + 3, int(v.max() / pres) + 3
    ui, vi = (u / pres).astype(int), (v / pres).astype(int)
    img = np.zeros((H, W, 3))
    for dx in range(-pad, pad + 1):
        for dy in range(-pad, pad + 1):
            img[np.clip(vi + dy, 0, H - 1), np.clip(ui + dx, 0, W - 1)] = colors
    return Image.fromarray((img[::-1] * 255).astype(np.uint8))


def make_dem(pts, res):
    x0, y0 = pts[:, 0].min(), pts[:, 1].min()
    W = int((pts[:, 0].max() - x0) / res) + 1
    H = int((pts[:, 1].max() - y0) / res) + 1
    ix = np.clip(((pts[:, 0] - x0) / res).astype(int), 0, W - 1)
    iy = np.clip(((pts[:, 1] - y0) / res).astype(int), 0, H - 1)
    dem = np.full((H, W), -1e9)
    np.maximum.at(dem, (iy, ix), pts[:, 2])
    dem[dem < -1e8] = np.nan
    ind = ndimage.distance_transform_edt(np.isnan(dem), return_distances=False, return_indices=True)
    return dem[tuple(ind)], (ix, iy)


def hillshade(z, res, az=315, alt=45, ve=2.5, smooth=1.2):
    az, alt = np.radians(az), np.radians(alt)
    gy, gx = np.gradient(ndimage.gaussian_filter(z, smooth) * ve, res)
    slope = np.pi / 2 - np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    return np.clip(np.sin(alt) * np.sin(slope)
                   + np.cos(alt) * np.cos(slope) * np.cos((az - np.pi / 2) - aspect), 0, 1)


def multishade(z, res, azimuths=(225, 270, 315, 360), **kw):
    return np.mean([hillshade(z, res, az=a, **kw) for a in azimuths], axis=0)


def lrm(z, res, fine=1.0, coarse=15.0):
    """Local relief model — the archaeologist's x-ray."""
    return ndimage.gaussian_filter(z, fine / res) - ndimage.gaussian_filter(z, coarse / res)


def main(npz="../data/slice.npz", out="../docs/images"):
    os.makedirs(out, exist_ok=True)
    d = np.load(npz)
    xyz, cls, inten = d["xyz"].astype(np.float64), d["cls"], d["inten"].astype(np.float64)
    zn = (xyz[:, 2] - xyz[:, 2].min()) / np.ptp(xyz[:, 2])
    iw = np.clip(inten / np.percentile(inten, 98), 0.25, 1.0)[:, None]
    g = cls == 2

    # Stage 1 — raw cloud, top-down, elevation ramp x intensity
    c = matplotlib.colormaps["magma"](zn)[:, :3] * (0.55 + 0.45 * iw)
    splat(xyz[:, 0], xyz[:, 1], -xyz[:, 2], c, 0.25).save(f"{out}/stage1_raw_cloud.png")

    # Stage 2 — classification: copper ground / teal-green canopy
    c2 = np.zeros((len(xyz), 3))
    c2[g] = np.array([0.85, 0.55, 0.25]) * (0.5 + 0.5 * zn[g, None])
    c2[~g] = np.array([0.20, 0.75, 0.55]) * (0.35 + 0.65 * zn[~g, None])
    splat(xyz[:, 0], xyz[:, 1], -xyz[:, 2], c2 * (0.6 + 0.4 * iw), 0.25).save(f"{out}/stage2_classified.png")

    # Stage 3 — ground returns only: the forest disappears
    splat(xyz[g, 0], xyz[g, 1], -xyz[g, 2],
          matplotlib.colormaps["cividis"](zn[g])[:, :3] * (0.6 + 0.4 * iw[g]), 0.25
          ).save(f"{out}/stage3_ground_only.png")

    # Stage 4 — annotated DTM: multidirectional hillshade + LRM overlay
    res = 0.4
    dem, _ = make_dem(xyz[g], res)
    shade = multishade(dem, res, ve=3, alt=40)
    rel = np.clip(lrm(dem, res, 2 * res, 20 * res * 2.5), -0.4, 0.4) / 0.8 + 0.5
    fig, ax = plt.subplots(figsize=(15, 12.5), dpi=180)
    fig.patch.set_facecolor("#0d1117")
    ax.imshow(shade, cmap="gray", origin="lower", extent=[0, 600, 0, 500])
    ax.imshow(rel, cmap="RdBu_r", origin="lower", alpha=0.35, extent=[0, 600, 0, 500])
    for (x, y, name) in [(382, 233, "FORT GEORGE (NWC, 1792)"), (80, 320, "BUCKINGHAM HOUSE (HBC, 1792)")]:
        ax.add_patch(plt.Circle((x, y), 46, fill=False, color="#00e5ff", lw=2.2, ls="--"))
        ax.annotate(name, (x, y + 48), xytext=(x, y + 100), color="#00e5ff", fontsize=15,
                    fontweight="bold", ha="center",
                    path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")])
    ax.set_xticks([]); ax.set_yticks([])
    plt.tight_layout()
    plt.savefig(f"{out}/stage4_dtm_annotated.png", facecolor="#0d1117", bbox_inches="tight")

    # Stage 5 — oblique scene splat (the "Blender viewport" stage, CPU-only)
    p = xyz.copy(); p[:, 2] *= 1.6
    t = np.radians(58)
    c5 = np.zeros((len(xyz), 3))
    c5[g] = matplotlib.colormaps["copper"](zn[g])[:, :3]
    c5[~g] = np.array([0.16, 0.62, 0.45]) * (0.3 + 0.7 * zn[~g, None])
    splat(p[:, 0], p[:, 1] * np.cos(t) + p[:, 2] * np.sin(t), p[:, 1],
          c5 * (0.55 + 0.45 * iw), 0.2).save(f"{out}/stage5_oblique_scene.png")

    # Stage 6 — Fort George closeup: LRM-colored, hillshade-lit oblique
    m = g & (xyz[:, 0] > 290) & (xyz[:, 0] < 480) & (xyz[:, 1] > 150) & (xyz[:, 1] < 320)
    p = xyz[m].copy()
    res = 0.15
    dem, (ix, iy) = make_dem(p, res)
    shade = multishade(dem, res, azimuths=(225, 315, 270), ve=2, smooth=3)
    shade = (shade - shade.min()) / (np.ptp(shade) + 1e-9)
    rel = np.clip(lrm(dem, res, 3 * res, 8), -0.35, 0.35) / 0.7 + 0.5
    colors = matplotlib.colormaps["YlOrBr_r"](rel[iy, ix])[:, :3] * (0.35 + 0.65 * shade[iy, ix][:, None])
    pz = (p[:, 2] - p[:, 2].min()) * 2.5
    t = np.radians(55)
    splat(p[:, 0] - p[:, 0].min(), (p[:, 1] - p[:, 1].min()) * np.cos(t) + pz * np.sin(t),
          p[:, 1], colors, 0.1).save(f"{out}/stage6_fortgeorge_closeup.png")
    print("stage visuals written to", out)


if __name__ == "__main__":
    main(*(sys.argv[1:] or []))
