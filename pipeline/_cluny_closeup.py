# Close-up render of the north-bank flat below the Blackfoot Crossing
# interpretive centre — the published setting of the Cluny Fortified Village
# (EePf-1). 0.25 m DTM, multishade + two LRM band-passes, high gain.
import os

import importlib.util
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


silo = _load("build_silo", "09_build_silo.py")
viz = _load("stage_visuals", "04_stage_visuals.py")

TDIR = os.path.join(os.path.dirname(HERE), "sites", "_tiles")
TILES = ["pc_082I15SW13SE_20171217.copc.laz", "pc_082I15SW14SW_20171028.copc.laz",
         "pc_082I15SW03NW_20171217.copc.laz", "pc_082I15SW04NE_20171217.copc.laz",
         "pc_082I15SW13NE_20171028.copc.laz", "pc_082I15SW14NW_20171028.copc.laz"]
E0, E1, N0, N1 = 370080, 370580, 5626120, 5626520
OUT = os.path.join(os.path.dirname(HERE), "sites", "_scout")

parts = []
for t in TILES:
    p = os.path.join(TDIR, t)
    if os.path.exists(p):
        pts, cls, _ = silo.read_box(p, E0, E1, N0, N1)
        parts.append(pts[cls == 2])
xyz = np.vstack(parts) - [E0, N0, 0]
print(f"{len(xyz):,} ground pts, {len(xyz)/((E1-E0)*(N1-N0)):.1f} /m²")
dem, _ = viz.make_dem(xyz, 0.25)
shade = viz.multishade(dem, 0.25, ve=5, alt=30)
W, H = E1 - E0, N1 - N0
for name, img, cmap, alpha in (
        ("closeup_shade.png", shade, "gray", None),
        ("closeup_lrm_fine.png", np.clip(viz.lrm(dem, 0.25, 0.4, 6.0), -0.06, 0.06),
         "RdBu_r", None),
        ("closeup_lrm_mid.png", np.clip(viz.lrm(dem, 0.25, 0.8, 15.0), -0.10, 0.10),
         "RdBu_r", None)):
    fig, ax = plt.subplots(figsize=(11, 11 * H / W), dpi=170)
    fig.patch.set_facecolor("#0d1117")
    if cmap != "gray":
        ax.imshow(shade, cmap="gray", origin="lower", extent=[0, W, 0, H])
        ax.imshow(img, cmap=cmap, origin="lower", alpha=0.55, extent=[0, W, 0, H])
    else:
        ax.imshow(img, cmap=cmap, origin="lower", extent=[0, W, 0, H])
    ax.set_xticks([]); ax.set_yticks([])
    plt.tight_layout()
    plt.savefig(os.path.join(OUT, name), facecolor="#0d1117", bbox_inches="tight")
    plt.close(fig)
    print("wrote", name)
np.savez(os.path.join(OUT, "closeup.npz"), dem=dem.astype(np.float32),
         res=0.25, origin=[E0, N0], epsg=2956)
