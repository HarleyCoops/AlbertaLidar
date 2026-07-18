# Hypsometric render of the wide Cluny context window: elevation-colored DEM
# + contours + anchors. Separates water / floodplain / terraces / upland
# unambiguously so the "grassy flat on the north bank" can be pinned.
import os

import importlib.util
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pyproj import Transformer

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


silo = _load("build_silo", "09_build_silo.py")
viz = _load("stage_visuals", "04_stage_visuals.py")

TDIR = os.path.join(os.path.dirname(HERE), "sites", "_tiles")
TILES = ["pc_082I15SW13SE_20171217.copc.laz", "pc_082I15SW13NE_20171028.copc.laz",
         "pc_082I15SW14SW_20171028.copc.laz", "pc_082I15SW14NW_20171028.copc.laz",
         "pc_082I15SW03NW_20171217.copc.laz", "pc_082I15SW04NE_20171217.copc.laz"]
E0, E1, N0, N1 = 369500, 370900, 5625900, 5627400
OUT = os.path.join(os.path.dirname(HERE), "sites", "_scout")

parts = []
for t in TILES:
    p = os.path.join(TDIR, t)
    if os.path.exists(p):
        pts, cls, _ = silo.read_box(p, E0, E1, N0, N1)
        parts.append(pts[cls == 2])
xyz = np.vstack(parts) - [E0, N0, 0]
dem, _ = viz.make_dem(xyz, 1.0)
shade = viz.multishade(dem, 1.0, ve=2, alt=45)
lo, hi = np.percentile(dem, 1), np.percentile(dem, 99)
print(f"elevation range {lo:.1f}-{hi:.1f} m")

fig, ax = plt.subplots(figsize=(15, 15 * dem.shape[0] / dem.shape[1]), dpi=150)
fig.patch.set_facecolor("#0d1117")
ax.imshow(shade, cmap="gray", origin="lower", extent=[0, E1 - E0, 0, N1 - N0])
im = ax.imshow(np.clip(dem, lo, hi), cmap="turbo", origin="lower", alpha=0.55,
               extent=[0, E1 - E0, 0, N1 - N0])
cs = ax.contour(np.linspace(0, E1 - E0, dem.shape[1]),
                np.linspace(0, N1 - N0, dem.shape[0]),
                dem, levels=np.arange(np.floor(lo), np.ceil(hi), 2.0),
                colors="k", linewidths=0.35, alpha=0.6)
ax.clabel(cs, inline=True, fontsize=6, fmt="%d")
tr = Transformer.from_crs("EPSG:4326", "EPSG:2956", always_xy=True)
for label, lon, lat, c in (("CENTRE", -112.8457, 50.7830, "#ff1744"),
                           ("842 BRIDGE", -112.8462, 50.7715, "#ffd166")):
    x, y = tr.transform(lon, lat)
    ax.plot(x - E0, y - N0, "o", color=c, ms=11, mew=2.5, mfc="none")
    ax.annotate(label, (x - E0, y - N0 + 18), color=c, fontsize=12,
                ha="center", fontweight="bold")
fig.colorbar(im, ax=ax, shrink=0.5, label="elevation (m CGVD2013)")
ax.set_xticks([]); ax.set_yticks([])
plt.tight_layout()
plt.savefig(os.path.join(OUT, "hypso.png"), facecolor="#0d1117",
            bbox_inches="tight")
print("wrote hypso.png")
