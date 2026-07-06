# 06 — Soil-disturbance detector: find cellar-scale depressions in a slice.
# The method that located the Buckingham House candidate compound:
#   fine DTM -> local relief model (band-pass) -> threshold pits -> filter by
#   cellar-scale area/aspect -> report clusters in UTM.
# Usage: python 06_disturbance_detector.py [slice.npz] [x0 x1 y0 y1  local metres]
import sys
import numpy as np
from scipy import ndimage

RES = 0.15            # DTM grid (m)
PIT_DEPTH = 0.12      # min depth below local surface (m)
AREA = (0.8, 40.0)    # cellar-scale footprint (m²)
MAX_ASPECT = 6        # drop linear erosion channels


def detect(npz="../data/slice.npz", box=None):
    d = np.load(npz)
    xyz, cls = d["xyz"].astype(np.float64), d["cls"]
    e0, n0 = d["origin"] if "origin" in d else (0, 0)
    g = cls == 2
    if box:
        x0, x1, y0, y1 = box
        g &= (xyz[:, 0] > x0) & (xyz[:, 0] < x1) & (xyz[:, 1] > y0) & (xyz[:, 1] < y1)
    else:
        x0, y0 = 0, 0
    p = xyz[g]

    W = int((p[:, 0].max() - x0) / RES) + 1
    H = int((p[:, 1].max() - y0) / RES) + 1
    ix = np.clip(((p[:, 0] - x0) / RES).astype(int), 0, W - 1)
    iy = np.clip(((p[:, 1] - y0) / RES).astype(int), 0, H - 1)
    dem = np.full((H, W), -1e9)
    np.maximum.at(dem, (iy, ix), p[:, 2])
    dem[dem < -1e8] = np.nan
    ind = ndimage.distance_transform_edt(np.isnan(dem), return_distances=False, return_indices=True)
    dem = dem[tuple(ind)]

    lrm = ndimage.gaussian_filter(dem, 0.5 / RES) - ndimage.gaussian_filter(dem, 6 / RES)
    lab, _ = ndimage.label(lrm < -PIT_DEPTH)
    hits = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        m = lab[sl] == i
        area = m.sum() * RES * RES
        if not (AREA[0] <= area <= AREA[1]):
            continue
        h = (sl[0].stop - sl[0].start) * RES
        w = (sl[1].stop - sl[1].start) * RES
        if max(h, w) / max(min(h, w), 0.1) > MAX_ASPECT:
            continue
        cy = (sl[0].start + sl[0].stop) / 2 * RES + y0
        cx = (sl[1].start + sl[1].stop) / 2 * RES + x0
        hits.append(dict(local=(round(cx, 1), round(cy, 1)),
                         utm=(round(e0 + cx), round(n0 + cy)),
                         area_m2=round(area, 1),
                         depth_m=round(float(-lrm[sl][m].min()), 2)))
    hits.sort(key=lambda h: -h["depth_m"])
    return hits


if __name__ == "__main__":
    npz = sys.argv[1] if len(sys.argv) > 1 else "../data/slice.npz"
    box = tuple(map(float, sys.argv[2:6])) if len(sys.argv) == 6 else None
    for h in detect(npz, box)[:25]:
        print(f"UTM E{h['utm'][0]} N{h['utm'][1]}  {h['area_m2']:5.1f} m²  depth {h['depth_m']:.2f} m")
