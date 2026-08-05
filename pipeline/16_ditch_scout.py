# 16 — Ditch scout: zoomed local-relief hunt for metre-scale earthworks
# (fortification ditches, drive lanes, ring traces) at an arbitrary center.
# Cuts a window from a COPC tile, grids a fine DTM, and renders a high-gain
# LRM + multishade pair tuned for linear/arcuate negative relief, plus an
# arc-annotated variant when --arc is supplied (E N radius, UTM metres).
# Written for the Cluny Fortified Village (EePf-1) relocation run; generic.
# Usage: python 16_ditch_scout.py <tile> <lat> <lon> [half=350] [out_dir]
import os
import sys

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


def scout(tile, lat, lon, half=350.0, out_dir=None):
    epsg, zone = silo.epsg_for_site_or_tile({"lon": lon, "lat": lat}, tile)
    tr = Transformer.from_crs("EPSG:4617", f"EPSG:{epsg}", always_xy=True)
    ce, cn = tr.transform(lon, lat)
    import laspy
    with laspy.open(tile) as f:
        h = f.header
        te0, te1, tn0, tn1 = h.mins[0], h.maxs[0], h.mins[1], h.maxs[1]
    e0 = min(max(ce - half, te0), max(te1 - 2 * half, te0))
    n0 = min(max(cn - half, tn0), max(tn1 - 2 * half, tn0))
    e1, n1 = min(e0 + 2 * half, te1), min(n0 + 2 * half, tn1)
    print(f"scout window zone {zone} E{e0:.0f}-{e1:.0f} N{n0:.0f}-{n1:.0f}")

    pts, cls, _ = silo.read_box(tile, e0, e1, n0, n1)
    g = cls == 2
    xyz = pts[g] - [e0, n0, 0]
    dens = len(xyz) / ((e1 - e0) * (n1 - n0))
    res = 0.25 if dens >= 8 else 0.5
    dem, _ = viz.make_dem(xyz, res)
    shade = viz.multishade(dem, res, ve=4, alt=35)
    # high-gain fine band-pass: 0.5 m -> 10 m keeps a 2.5 m ditch, kills terraces
    rel = np.clip(viz.lrm(dem, res, 0.5, 10.0), -0.15, 0.15)

    out = out_dir or os.path.join(os.path.dirname(HERE), "sites", "_scout")
    os.makedirs(out, exist_ok=True)
    W, H = e1 - e0, n1 - n0
    for name, img, kw in (
        ("scout_shade.png", shade, dict(cmap="gray")),
        ("scout_lrm.png", rel, dict(cmap="RdBu_r"))):
        fig, ax = plt.subplots(figsize=(14, 14 * H / W), dpi=170)
        fig.patch.set_facecolor("#0d1117")
        ax.imshow(img, origin="lower", extent=[0, W, 0, H], **kw)
        ax.set_xticks([]); ax.set_yticks([])
        plt.tight_layout()
        plt.savefig(os.path.join(out, name), facecolor="#0d1117", bbox_inches="tight")
        plt.close(fig)
    np.savez(os.path.join(out, "scout.npz"),
             dem=dem.astype(np.float32), res=res, origin=[e0, n0], epsg=epsg)
    print(f"wrote scout_shade.png + scout_lrm.png ({res} m grid, {dens:.1f} pts/m² incl. canopy)")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    scout(sys.argv[1], float(sys.argv[2]), float(sys.argv[3]),
          float(sys.argv[4]) if len(sys.argv) > 4 else 350.0,
          sys.argv[5] if len(sys.argv) > 5 else None)
