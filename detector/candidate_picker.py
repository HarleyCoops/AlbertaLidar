"""
Candidate picker v2 — blob-based shape classifier.

Reads cached LRM + edges + scores from detector.py output.
Finds compact micro-topographic blobs (30-150 m), fits bbox + circle, and
scores each as rectangular (HBC/colonial) or circular (FN/ring).

A real candidate is:
  - compact (area < ~25,000 m^2)
  - has detectable LRM amplitude (|LRM| > 0.10 m)
  - NOT inside the dense modern town grid
  - either highly rectangular (axis ratio + bbox fill > 0.7)
    or highly circular (circularity > 0.7)
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import transform as rio_transform
from scipy.ndimage import gaussian_filter, label, sobel
from skimage import measure, morphology


def load_dem(dtm_path: str, downsample: int = 4):
    with rasterio.open(dtm_path) as ds:
        dem = ds.read(1, out_shape=(ds.height // downsample, ds.width // downsample)).astype(np.float32)
        nd = ds.nodata
        sx = ds.transform.a * downsample
        sy = ds.transform.e * downsample
        from affine import Affine
        T = Affine(sx, ds.transform.b, ds.transform.c, ds.transform.d, sy, ds.transform.f)
        return dem, nd, T, ds.crs


def main(
    dtm_path: str,
    out_dir: str,
    downsample: int = 4,
    lrm_sigma_m: float = 25.0,
    bump_thresh_m: float = 0.25,
    min_area_m2: float = 200.0,
    max_area_m2: float = 25000.0,
):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    dem, nd, T, crs = load_dem(dtm_path, downsample=downsample)
    res = abs(T.a)
    valid = dem != nd if nd is not None else np.ones_like(dem, dtype=bool)
    dem_f = dem.copy()
    if not valid.all():
        dem_f[~valid] = dem[valid].mean()

    print(f"DEM {dem.shape}, res={res} m, valid frac={valid.mean():.3f}", flush=True)

    # Local relief
    blurred = gaussian_filter(dem_f, sigma=lrm_sigma_m / res)
    lrm = dem_f - blurred
    lrm[~valid] = 0

    # Bumps and pits exceeding threshold
    bumps = lrm > bump_thresh_m
    pits = lrm < -bump_thresh_m
    feat = bumps | pits
    # Close small gaps to merge fragments of the same feature
    feat = morphology.binary_closing(feat, morphology.disk(2))
    feat = morphology.remove_small_objects(feat, min_size=int(min_area_m2 / (res * res)))

    # Label connected components
    lbl = measure.label(feat, connectivity=2)
    print(f"Connected features: {lbl.max()}", flush=True)

    props = measure.regionprops(lbl, intensity_image=np.abs(lrm))

    # Identify dense modern grid mask: where bumps are themselves clustered in a
    # large area (the town).  Dilate feature mask, find big connected regions,
    # mask anything inside the biggest one.
    dilated = morphology.binary_dilation(feat, morphology.disk(int(round(15 / res))))
    big_lbl = measure.label(dilated, connectivity=2)
    big_props = measure.regionprops(big_lbl)
    town_mask = np.zeros_like(feat, dtype=bool)
    for p in big_props:
        if p.area * res * res > 250_000:  # > 25 ha contiguous = urban/forest
            town_mask[big_lbl == p.label] = True
    print(f"Town/forest mask coverage: {100*town_mask.mean():.2f}%", flush=True)

    candidates = []
    for p in props:
        area_m2 = p.area * res * res
        if area_m2 < min_area_m2 or area_m2 > max_area_m2:
            continue
        # Skip features inside the town mask
        y, x = map(int, p.centroid)
        if town_mask[y, x]:
            continue
        bbox_area = (p.bbox[2] - p.bbox[0]) * (p.bbox[3] - p.bbox[1]) * res * res
        extent = area_m2 / bbox_area if bbox_area > 0 else 0
        perimeter = p.perimeter * res
        if perimeter <= 0:
            continue
        circularity = (4 * np.pi * area_m2) / (perimeter * perimeter)
        # Axis ratio: how elongated; ~1 = symmetric
        if p.major_axis_length > 0:
            axis_ratio = p.minor_axis_length / p.major_axis_length
        else:
            axis_ratio = 0
        # Rectangularity: high extent (>0.7) + axis_ratio > 0.4 = looks like rect
        rect_score = max(0, extent - 0.55) * 2.0  # 0..1ish
        circ_score = max(0, circularity - 0.55) * 2.0
        # Amplitude
        amp = float(p.mean_intensity)

        x_crs, y_crs = T * (x, y)
        lon, lat = rio_transform(crs, "EPSG:4326", [x_crs], [y_crs])
        candidates.append({
            "label": int(p.label),
            "centroid_pixel": [int(y), int(x)],
            "lat": float(lat[0]), "lon": float(lon[0]),
            "area_m2": float(area_m2),
            "bbox_extent": float(extent),
            "axis_ratio": float(axis_ratio),
            "circularity": float(circularity),
            "rect_score": float(rect_score),
            "circ_score": float(circ_score),
            "amplitude_m": amp,
            "orientation_deg": float(np.rad2deg(p.orientation)),
            "major_m": float(p.major_axis_length * res),
            "minor_m": float(p.minor_axis_length * res),
        })

    # Rank: rectangular candidates by rect_score * sqrt(amplitude)
    for c in candidates:
        c["rect_rank"] = c["rect_score"] * np.sqrt(max(c["amplitude_m"], 0))
        c["circ_rank"] = c["circ_score"] * np.sqrt(max(c["amplitude_m"], 0))

    rect_sorted = sorted(candidates, key=lambda c: -c["rect_rank"])[:30]
    circ_sorted = sorted(candidates, key=lambda c: -c["circ_rank"])[:30]

    result = {
        "source_dtm": str(dtm_path),
        "res_m": res,
        "lrm_sigma_m": lrm_sigma_m,
        "bump_thresh_m": bump_thresh_m,
        "n_features_total": len(candidates),
        "rectangular_top": rect_sorted,
        "circular_top": circ_sorted,
    }
    with open(out / "candidates_v2.json", "w") as f:
        json.dump(result, f, indent=2)
    print(f"Wrote {out / 'candidates_v2.json'}", flush=True)
    np.save(out / "lrm_v2.npy", lrm.astype(np.float32))
    np.save(out / "feat_mask.npy", feat.astype(np.uint8))
    np.save(out / "town_mask.npy", town_mask.astype(np.uint8))
    return result


if __name__ == "__main__":
    import sys
    dtm = sys.argv[1] if len(sys.argv) > 1 else "data/dtm_rmh_2020.tif"
    out = sys.argv[2] if len(sys.argv) > 2 else "data/detector_out"
    main(dtm, out)
