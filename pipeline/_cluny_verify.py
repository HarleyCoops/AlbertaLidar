# Verification pass on the Cluny candidate enclosure at E370376 N5626332:
# detect pit-scale depressions at >=10 cm inside the candidate zone, fit a
# circle to their centers, measure the ring diameter, and render an annotated
# figure (shade + fine LRM + detected pits + fitted ring + old channel note).
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from scipy import ndimage

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "sites", "_scout")
d = np.load(os.path.join(OUT, "closeup.npz"))
dem, res = d["dem"].astype(np.float64), float(d["res"])
e0, n0 = d["origin"]  # window E370080-370580 N5626120-5626520

rel = (ndimage.gaussian_filter(dem, 0.75 / res) -
       ndimage.gaussian_filter(dem, 18.0 / res))
gy, gx = np.gradient(ndimage.gaussian_filter(dem, 4.0 / res), res)
calm = np.hypot(gx, gy) < 0.25

# candidate zone: 240 x 240 m box on the enclosure
ZE0, ZE1, ZN0, ZN1 = 370256, 370496, 5626212, 5626452
zi = (slice(int((ZN0 - n0) / res), int((ZN1 - n0) / res)),
      slice(int((ZE0 - e0) / res), int((ZE1 - e0) / res)))
mask = np.zeros_like(rel, dtype=bool)
mask[zi] = True

lab, _ = ndimage.label((rel < -0.10) & calm & mask)
pits = []
for i, sl in enumerate(ndimage.find_objects(lab), 1):
    m = lab[sl] == i
    area = m.sum() * res * res
    if not (5.0 <= area <= 70.0):
        continue
    h = (sl[0].stop - sl[0].start) * res
    w = (sl[1].stop - sl[1].start) * res
    if max(h, w) / max(min(h, w), 0.1) > 3.0:
        continue
    cy = (sl[0].start + sl[0].stop) / 2 * res
    cx = (sl[1].start + sl[1].stop) / 2 * res
    pits.append(dict(e=e0 + cx, n=n0 + cy, area=round(area, 1),
                     depth=round(float(-rel[sl][m].min()), 2)))
print(f"{len(pits)} pits >=10 cm in candidate zone")

# circle fit (Kasa) to pit centers
if len(pits) >= 5:
    P = np.array([[p["e"], p["n"]] for p in pits])
    A = np.column_stack([2 * P[:, 0], 2 * P[:, 1], np.ones(len(P))])
    b = (P ** 2).sum(1)
    (ce, cn, c), *_ = np.linalg.lstsq(A, b, rcond=None)
    r = np.sqrt(c + ce ** 2 + cn ** 2)
    resid = np.abs(np.hypot(P[:, 0] - ce, P[:, 1] - cn) - r)
    print(f"ring fit: center E{ce:.0f} N{cn:.0f} r={r:.1f} m "
          f"(diam {2*r:.0f} m), rms {resid.std():.1f} m")
    for p in sorted(pits, key=lambda x: -x["depth"]):
        print(f"  E{p['e']:.0f} N{p['n']:.0f} depth {p['depth']} area {p['area']}")

from importlib import util as _u
spec = _u.spec_from_file_location(
    "viz", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "04_stage_visuals.py"))
viz = _u.module_from_spec(spec); spec.loader.exec_module(viz)
shade = viz.multishade(dem, res, ve=5, alt=30)
H, W = dem.shape
fig, ax = plt.subplots(figsize=(14, 14 * H / W), dpi=170)
fig.patch.set_facecolor("#0d1117")
ax.imshow(shade, cmap="gray", origin="lower", extent=[0, W * res, 0, H * res])
ax.imshow(np.clip(rel, -0.12, 0.12), cmap="RdBu_r", alpha=0.4, origin="lower",
          extent=[0, W * res, 0, H * res])
for p in pits:
    ax.add_patch(plt.Circle((p["e"] - e0, p["n"] - n0), 4.5, fill=False,
                            color="#ffd166", lw=1.8))
if len(pits) >= 5:
    ax.add_patch(plt.Circle((ce - e0, cn - n0), r, fill=False, ls="--",
                            color="#00e5ff", lw=2.2))
    ax.annotate(f"pit ring fit  Ø{2*r:.0f} m", (ce - e0, cn - n0 + r + 8),
                color="#00e5ff", fontsize=13, ha="center", fontweight="bold",
                path_effects=[pe.withStroke(linewidth=3, foreground="#0d1117")])
ax.annotate("old Bow channel", (65, 165), color="#8fd3ff", fontsize=12,
            rotation=68, path_effects=[pe.withStroke(linewidth=3,
                                                     foreground="#0d1117")])
ax.set_xticks([]); ax.set_yticks([])
plt.tight_layout()
plt.savefig(os.path.join(OUT, "cluny_verify.png"), facecolor="#0d1117",
            bbox_inches="tight")
print("wrote cluny_verify.png")
