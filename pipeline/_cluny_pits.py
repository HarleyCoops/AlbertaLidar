# Pit-scale detection on the Cluny close-up DEM: the documented signature is
# TEN oval pits 5-6.5 m wide and ~1 m deep inside a ~90 m semicircular
# enclosure whose south side is an old Bow channel. Look for exactly that.
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import ndimage

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "sites", "_scout")
d = np.load(os.path.join(OUT, "closeup.npz"))
dem, res = d["dem"].astype(np.float64), float(d["res"])
e0, n0 = d["origin"]

# band-pass tuned to 5-6.5 m pits: keep 1-20 m structure
rel = (ndimage.gaussian_filter(dem, 1.0 / res) -
       ndimage.gaussian_filter(dem, 20.0 / res))
gy, gx = np.gradient(ndimage.gaussian_filter(dem, 4.0 / res), res)
calm = np.hypot(gx, gy) < 0.20   # stay off escarpment + cutbanks

lab, _ = ndimage.label((rel < -0.18) & calm)
hits = []
for i, sl in enumerate(ndimage.find_objects(lab), 1):
    m = lab[sl] == i
    area = m.sum() * res * res
    if not (8.0 <= area <= 80.0):
        continue
    h = (sl[0].stop - sl[0].start) * res
    w = (sl[1].stop - sl[1].start) * res
    if max(h, w) / max(min(h, w), 0.1) > 3.0:
        continue
    cy = (sl[0].start + sl[0].stop) / 2 * res
    cx = (sl[1].start + sl[1].stop) / 2 * res
    hits.append(dict(e=e0 + cx, n=n0 + cy, area=round(area, 1),
                     depth=round(float(-rel[sl][m].min()), 2),
                     wid=round(min(h, w), 1), len=round(max(h, w), 1)))
hits.sort(key=lambda x: -x["depth"])
print(f"{len(hits)} pit-scale depressions (5-9 m class, >=18 cm)")

# cluster: greedy — find the densest group within a 60 m radius window
best_grp, best_ctr = [], None
for h in hits:
    grp = [g for g in hits
           if (g["e"] - h["e"]) ** 2 + (g["n"] - h["n"]) ** 2 < 60 ** 2]
    if len(grp) > len(best_grp):
        best_grp, best_ctr = grp, h
print(f"densest 120 m cluster: {len(best_grp)} pits around "
      f"E{best_ctr['e']:.0f} N{best_ctr['n']:.0f}" if best_ctr else "none")
for g in sorted(best_grp, key=lambda x: -x["depth"]):
    print(f"  E{g['e']:.0f} N{g['n']:.0f} {g['wid']}x{g['len']} m "
          f"depth {g['depth']} m area {g['area']} m²")

H, W = dem.shape
from importlib import util as _u
spec = _u.spec_from_file_location(
    "viz", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "04_stage_visuals.py"))
viz = _u.module_from_spec(spec); spec.loader.exec_module(viz)
shade = viz.multishade(dem, res, ve=5, alt=30)
fig, ax = plt.subplots(figsize=(13, 13 * H / W), dpi=170)
fig.patch.set_facecolor("#0d1117")
ax.imshow(shade, cmap="gray", origin="lower",
          extent=[0, W * res, 0, H * res])
for h2 in hits:
    inc = h2 in best_grp
    ax.add_patch(plt.Circle((h2["e"] - e0, h2["n"] - n0), 5,
                            fill=False, lw=1.6 if inc else 0.8,
                            color="#00e5ff" if inc else "#ffd166",
                            alpha=1.0 if inc else 0.55))
ax.set_xticks([]); ax.set_yticks([])
plt.tight_layout()
plt.savefig(os.path.join(OUT, "pit_cluster.png"), facecolor="#0d1117",
            bbox_inches="tight")
print("wrote pit_cluster.png")
