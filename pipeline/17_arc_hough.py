# 17 — Arc Hough: vote for circular-arc earthworks in a DEM window.
# Band-pass the DEM, mask fine negative relief (infilled ditches read as
# shallow linear lows), then run a numpy Hough circle vote over a radius
# sweep. Reports the top-scoring (center E, N, radius, coverage) arcs.
# Built to relocate the Cluny Fortified Village fortification ditch
# (EePf-1, semicircular, ~250 m long => r ~ 40-80 m); fully generic.
# Usage: python 17_arc_hough.py <tile> <e0> <e1> <n0> <n1> [out_dir]
import os
import sys

import importlib.util
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


silo = _load("build_silo", "09_build_silo.py")
viz = _load("stage_visuals", "04_stage_visuals.py")

RES = 1.0                 # working grid (m) — ditch is 2.5 m wide, 1 m is enough
DITCH_DEPTH = 0.04        # min negative relief (m) after band-pass
RADII = np.arange(30, 92, 2.0)   # candidate radii (m)
MIN_COVER = 0.30          # fraction of circumference that must vote


def hough(tile, e0, e1, n0, n1, out_dir=None):
    parts_p, parts_c = [], []
    for t in str(tile).split(","):
        p, c, _ = silo.read_box(t, e0, e1, n0, n1)
        parts_p.append(p); parts_c.append(c)
    pts, cls = np.vstack(parts_p), np.concatenate(parts_c)
    g = cls == 2
    xyz = pts[g] - [e0, n0, 0]
    dem, _ = viz.make_dem(xyz, RES)
    rel = viz.lrm(dem, RES, 0.75, 12.0)
    # slope gate: ignore escarpments/cutbanks where relief is structural
    gy, gx = np.gradient(ndimage.gaussian_filter(dem, 3), RES)
    calm = np.hypot(gx, gy) < 0.18
    mask = (rel < -DITCH_DEPTH) & calm
    mask = ndimage.binary_opening(mask, iterations=1)
    ys, xs = np.nonzero(mask)
    H, W = mask.shape
    print(f"mask: {mask.sum():,} ditch-candidate cells of {H}x{W}")

    theta = np.linspace(0, 2 * np.pi, 96, endpoint=False)
    ct, st = np.cos(theta), np.sin(theta)
    best = []
    for r in RADII:
        acc = np.zeros((H, W), dtype=np.uint16)
        cx = (xs[None, :] + (r / RES) * ct[:, None]).round().astype(int)
        cy = (ys[None, :] + (r / RES) * st[:, None]).round().astype(int)
        ok = (cx >= 0) & (cx < W) & (cy >= 0) & (cy < H)
        np.add.at(acc, (cy[ok], cx[ok]), 1)
        acc_s = ndimage.gaussian_filter(acc.astype(np.float32), 2)
        for _ in range(3):
            iy, ix = np.unravel_index(np.argmax(acc_s), acc_s.shape)
            score = float(acc_s[iy, ix])
            # coverage: fraction of the circle's angular bins with mask support
            ring_x = (ix + (r / RES) * ct).round().astype(int)
            ring_y = (iy + (r / RES) * st).round().astype(int)
            okr = (ring_x >= 0) & (ring_x < W) & (ring_y >= 0) & (ring_y < H)
            near = ndimage.binary_dilation(mask, iterations=3)
            cover = float(near[ring_y[okr], ring_x[okr]].mean()) if okr.any() else 0
            best.append(dict(e=round(e0 + ix * RES, 1), n=round(n0 + iy * RES, 1),
                             r=float(r), score=round(score, 1), cover=round(cover, 2)))
            acc_s[max(0, iy - 40):iy + 40, max(0, ix - 40):ix + 40] = 0
    best = [b for b in best if b["cover"] >= MIN_COVER]
    best.sort(key=lambda b: -(b["score"] * b["cover"]))
    out = out_dir or os.path.join(os.path.dirname(HERE), "sites", "_scout")
    os.makedirs(out, exist_ok=True)
    shade = viz.multishade(dem, RES, ve=4, alt=35)
    fig, ax = plt.subplots(figsize=(15, 15 * H / W), dpi=150)
    fig.patch.set_facecolor("#0d1117")
    ax.imshow(shade, cmap="gray", origin="lower", extent=[0, W * RES, 0, H * RES])
    ax.imshow(np.clip(rel, -0.12, 0.12), cmap="RdBu_r", alpha=0.35,
              origin="lower", extent=[0, W * RES, 0, H * RES])
    for i, b in enumerate(best[:8]):
        c = "#ffd166" if i else "#00e5ff"
        ax.add_patch(plt.Circle((b["e"] - e0, b["n"] - n0), b["r"],
                                fill=False, color=c, lw=1.8, ls="--"))
        ax.annotate(f"{i+1}", (b["e"] - e0, b["n"] - n0), color=c, fontsize=13,
                    ha="center", fontweight="bold")
    ax.set_xticks([]); ax.set_yticks([])
    plt.tight_layout()
    plt.savefig(os.path.join(out, "arc_hough.png"), facecolor="#0d1117",
                bbox_inches="tight")
    plt.close(fig)
    for i, b in enumerate(best[:12], 1):
        print(f"{i:2d}. E{b['e']:.0f} N{b['n']:.0f} r={b['r']:.0f} m "
              f"score={b['score']} cover={b['cover']}")
    return best


if __name__ == "__main__":
    if len(sys.argv) < 6:
        raise SystemExit(__doc__)
    hough(sys.argv[1], *[float(v) for v in sys.argv[2:6]],
          sys.argv[6] if len(sys.argv) > 6 else None)
