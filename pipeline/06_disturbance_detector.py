# 06 — Soil-disturbance & cultural-geometry detector: pits, rings, and enclosures.
# Extends the field-validated Buckingham House pit detector with:
#   * per-pit circularity & rectangularity shape scoring (AGENTS.md §9.1)
#   * annulus matched-filter ring detection for positive cobble rings / tipi rings
#   * rectilinear berm/ditch orientation scoring for fur-trade enclosures
#   * direct DEM input (`detect_from_dem`) so both COPC slices and HRDEM rasters work.
# Usage: python 06_disturbance_detector.py [slice.npz] [x0 x1 y0 y1  local metres]
import math
import sys
import numpy as np
from scipy import ndimage

RES = 0.15            # DTM grid (m) for dense point clouds
PIT_DEPTH = 0.12      # min depth below local surface (m)
AREA = (0.8, 40.0)    # cellar-scale footprint (m²)
MAX_ASPECT = 6        # drop linear erosion channels


def _grid_ground_dem(xyz, cls, box=None, res=None):
    res = float(res or RES)
    g = cls == 2
    if not g.any():
        g = np.ones(len(xyz), dtype=bool)
    if box:
        x0, x1, y0, y1 = box
        g &= (xyz[:, 0] > x0) & (xyz[:, 0] < x1) & (xyz[:, 1] > y0) & (xyz[:, 1] < y1)
    else:
        x0, y0 = float(xyz[g, 0].min()), float(xyz[g, 1].min())
    p = xyz[g]
    W = max(int((p[:, 0].max() - x0) / res) + 1, 4)
    H = max(int((p[:, 1].max() - y0) / res) + 1, 4)
    ix = np.clip(((p[:, 0] - x0) / res).astype(int), 0, W - 1)
    iy = np.clip(((p[:, 1] - y0) / res).astype(int), 0, H - 1)
    dem = np.full((H, W), -1e9, dtype=np.float64)
    np.maximum.at(dem, (iy, ix), p[:, 2])
    dem[dem < -1e8] = np.nan
    bad = np.isnan(dem)
    if bad.any() and not bad.all():
        ind = ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True)
        dem = dem[tuple(ind)]
    return dem, x0, y0, res


def _shape_metrics(mask):
    """Compute circularity (4*pi*A/P^2) and minimum-area-box rectangularity for a boolean blob."""
    area_px = float(mask.sum())
    if area_px < 4:
        return 0.5, 0.5, 1.0
    padded = np.pad(mask, 1, constant_values=False)
    eroded = ndimage.binary_erosion(padded)
    perim_px = max(float((padded ^ eroded).sum()), 1.0)
    circularity = float(np.clip(4.0 * math.pi * area_px / (perim_px * perim_px), 0.0, 1.0))

    ys, xs = np.nonzero(mask)
    pts = np.column_stack([xs.astype(np.float64), ys.astype(np.float64)])
    pts_c = pts - pts.mean(axis=0)
    cov = np.cov(pts_c.T) if len(pts_c) > 2 else np.eye(2)
    eigvals, eigvecs = np.linalg.eigh(cov)
    rot = pts_c @ eigvecs
    span_x = float(rot[:, 0].max() - rot[:, 0].min() + 1.0)
    span_y = float(rot[:, 1].max() - rot[:, 1].min() + 1.0)
    obb_area = max(span_x * span_y, 1.0)
    rectangularity = float(np.clip(area_px / obb_area, 0.0, 1.0))
    aspect = float(max(span_x, span_y) / max(min(span_x, span_y), 0.5))
    return round(circularity, 3), round(rectangularity, 3), round(aspect, 2)


def detect_from_dem(dem, res, origin=(0.0, 0.0), local_offset=(0.0, 0.0),
                    pit_depth=None, area_range=None, max_aspect=None):
    pit_depth = float(PIT_DEPTH if pit_depth is None else pit_depth)
    area_lo, area_hi = AREA if area_range is None else area_range
    max_aspect = float(MAX_ASPECT if max_aspect is None else max_aspect)
    e0, n0 = float(origin[0]), float(origin[1])
    x0, y0 = float(local_offset[0]), float(local_offset[1])

    fine_s = max(0.5 / res, 0.75)
    coarse_s = max(6.0 / res, 3.0)
    lrm = ndimage.gaussian_filter(dem, fine_s) - ndimage.gaussian_filter(dem, coarse_s)
    lab, _ = ndimage.label(lrm < -pit_depth)
    hits = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        if sl is None:
            continue
        m = lab[sl] == i
        area = float(m.sum() * res * res)
        if not (area_lo <= area <= area_hi):
            continue
        h = (sl[0].stop - sl[0].start) * res
        w = (sl[1].stop - sl[1].start) * res
        if max(h, w) / max(min(h, w), 0.1) > max_aspect:
            continue
        circ, rect, obb_aspect = _shape_metrics(m)
        if rect >= 0.72 and obb_aspect <= 3.2:
            shape_class = "rectilinear_cellar"
        elif circ >= 0.68 and obb_aspect <= 1.8:
            shape_class = "circular_pit"
        else:
            shape_class = "irregular_pit"
        cy = (sl[0].start + sl[0].stop) / 2.0 * res + y0
        cx = (sl[1].start + sl[1].stop) / 2.0 * res + x0
        hits.append(dict(
            local=(round(cx, 1), round(cy, 1)),
            utm=(round(e0 + cx), round(n0 + cy)),
            area_m2=round(area, 1),
            depth_m=round(float(-lrm[sl][m].min()), 2),
            circularity=circ,
            rectangularity=rect,
            aspect_ratio=obb_aspect,
            shape_class=shape_class,
        ))
    hits.sort(key=lambda h: -h["depth_m"])
    return hits


def detect_rings(dem, res, origin=(0.0, 0.0), local_offset=(0.0, 0.0),
                 radii_m=(2.5, 3.2, 4.0, 5.0, 6.5), min_relief_m=0.035, max_candidates=20):
    """Annulus correlation detector for curvilinear stone rings / circular earthworks."""
    if res > 1.5 or min(dem.shape) < 24:
        return []
    e0, n0 = float(origin[0]), float(origin[1])
    x0, y0 = float(local_offset[0]), float(local_offset[1])
    lrm = ndimage.gaussian_filter(dem, max(0.35 / res, 0.6)) - ndimage.gaussian_filter(dem, max(8.0 / res, 4.0))
    gy, gx = np.gradient(ndimage.gaussian_filter(dem, max(2.0 / res, 1.0)), res)
    calm = np.hypot(gx, gy) < 0.20  # suppress steep bluff/channel edges

    candidates = []
    H, W = dem.shape
    theta = np.linspace(0, 2 * np.pi, 36, endpoint=False)
    ct, st = np.cos(theta), np.sin(theta)
    step = 2 if max(H, W) > 600 else 1
    work = lrm[::step, ::step]
    calm_w = calm[::step, ::step]
    wres = res * step

    for r_m in radii_m:
        r_px = r_m / wres
        if r_px < 2.2 or r_px * 2.5 >= min(work.shape):
            continue
        krad = int(math.ceil(r_px + max(1.0, 0.6 / wres)))
        yy, xx = np.mgrid[-krad:krad + 1, -krad:krad + 1]
        rr = np.hypot(xx, yy)
        band = np.abs(rr - r_px) <= max(0.65 / wres, 0.85)
        inner = rr < max(r_px - max(0.9 / wres, 1.1), 0.8)
        if not band.any() or not inner.any():
            continue
        ring_mean = ndimage.uniform_filter(work, size=1)  # base
        # Fast radial sampling across 36 azimuths
        ring_vals = []
        for c_t, s_t in zip(ct, st):
            sx = np.clip(np.round(np.arange(work.shape[1])[None, :] + r_px * c_t).astype(int), 0, work.shape[1] - 1)
            sy = np.clip(np.round(np.arange(work.shape[0])[:, None] + r_px * s_t).astype(int), 0, work.shape[0] - 1)
            ring_vals.append(work[sy, sx])
        stack = np.stack(ring_vals, axis=0)  # (36, Hw, Ww)
        center_blur = ndimage.gaussian_filter(work, max(r_px * 0.45, 1.0))
        contrast = np.median(stack, axis=0) - center_blur
        completeness = (stack > min_relief_m * 0.65).mean(axis=0)
        score = contrast * completeness * calm_w

        thresh = max(min_relief_m * 0.55, float(np.percentile(score[calm_w], 99.5)) if calm_w.any() else min_relief_m)
        max_filt = ndimage.maximum_filter(score, size=max(int(r_px * 1.6), 5))
        peaks = (score == max_filt) & (score >= thresh) & (completeness >= 0.55) & calm_w
        pys, pxs = np.nonzero(peaks)
        for py, px in zip(pys, pxs):
            cx = px * wres + x0
            cy = py * wres + y0
            candidates.append(dict(
                kind="curvilinear_ring",
                local=(round(float(cx), 1), round(float(cy), 1)),
                utm=(round(e0 + cx), round(n0 + cy)),
                radius_m=round(float(r_m), 1),
                diameter_m=round(float(2.0 * r_m), 1),
                relief_m=round(float(contrast[py, px]), 3),
                completeness=round(float(completeness[py, px]), 2),
                score=round(float(score[py, px]) * 100.0, 2),
            ))

    # Non-maximum suppression across radii
    candidates.sort(key=lambda c: -c["score"])
    kept = []
    for c in candidates:
        if any(math.hypot(c["local"][0] - k["local"][0], c["local"][1] - k["local"][1]) < max(c["radius_m"], k["radius_m"]) * 1.2 for k in kept):
            continue
        kept.append(c)
        if len(kept) >= max_candidates:
            break
    return kept


def cluster_rectilinear_compounds(pits, box_m=45.0, min_pits=3):
    """Identify tight clusters of cellar-scale pits (the Buckingham House compound signature)."""
    if len(pits) < min_pits:
        return []
    pts = np.array([p["local"] for p in pits], dtype=np.float64)
    compounds = []
    used = set()
    for i in range(len(pits)):
        if i in used:
            continue
        d = np.hypot(pts[:, 0] - pts[i, 0], pts[:, 1] - pts[i, 1])
        nbrs = np.where(d <= box_m)[0]
        if len(nbrs) < min_pits:
            continue
        sub = pts[nbrs]
        w = float(sub[:, 0].max() - sub[:, 0].min())
        h = float(sub[:, 1].max() - sub[:, 1].min())
        if max(w, h) > box_m * 1.35:
            continue
        # Linearity / orthogonality score via PCA
        sub_c = sub - sub.mean(axis=0)
        eigvals = np.linalg.eigvalsh(np.cov(sub_c.T)) if len(sub_c) >= 3 else np.array([1.0, 1.0])
        linearity = float(1.0 - min(eigvals) / max(max(eigvals), 1e-6))
        cx, cy = float(sub[:, 0].mean()), float(sub[:, 1].mean())
        utm_x = round(pits[i]["utm"][0] - pits[i]["local"][0] + cx)
        utm_y = round(pits[i]["utm"][1] - pits[i]["local"][1] + cy)
        for n_idx in nbrs:
            used.add(int(n_idx))
        compounds.append(dict(
            kind="pit_compound_cluster",
            local=(round(cx, 1), round(cy, 1)),
            utm=(utm_x, utm_y),
            pit_count=int(len(nbrs)),
            span_m=[round(w, 1), round(h, 1)],
            row_alignment=round(linearity, 2),
            max_depth_m=round(max(pits[j]["depth_m"] for j in nbrs), 2),
        ))
    compounds.sort(key=lambda c: (-c["pit_count"], -c["max_depth_m"]))
    return compounds


def detect(npz="../data/slice.npz", box=None):
    d = np.load(npz)
    xyz, cls = d["xyz"].astype(np.float64), d["cls"]
    e0, n0 = d["origin"] if "origin" in d else (0, 0)
    dem, x0, y0, res = _grid_ground_dem(xyz, cls, box=box, res=RES)
    return detect_from_dem(dem, res, origin=(e0, n0), local_offset=(x0, y0),
                           pit_depth=PIT_DEPTH, area_range=AREA, max_aspect=MAX_ASPECT)


if __name__ == "__main__":
    npz = sys.argv[1] if len(sys.argv) > 1 else "../data/slice.npz"
    box = tuple(map(float, sys.argv[2:6])) if len(sys.argv) == 6 else None
    hits = detect(npz, box)
    for h in hits[:25]:
        print(
            f"UTM E{h['utm'][0]} N{h['utm'][1]}  {h['area_m2']:5.1f} m²  "
            f"depth {h['depth_m']:.2f} m  [{h['shape_class']} circ={h['circularity']:.2f} rect={h['rectangularity']:.2f}]"
        )
