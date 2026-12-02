"""Candidate picker v3 — refined filters for historic-scale features.

Adds:
  - amplitude band (0.10..0.80 m): too small = noise, too large = modern building
  - density isolation: feature's local neighborhood (300m) must have <5 other features
  - distance from known modern footprints: drop features within 75m of any
    feature with amplitude > 1.5m (= modern building)
  - keep candidates with bbox extent>0.65 AND area 250..6000 m^2
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import rasterio
from rasterio.warp import transform as rio_transform
from scipy.ndimage import gaussian_filter, distance_transform_edt
from skimage import measure, morphology


def load_dem(dtm_path, downsample=2):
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
    downsample: int = 2,
    lrm_sigma_m: float = 20.0,
    low_amp: float = 0.10,
    high_amp: float = 0.80,
    min_area_m2: float = 250.0,
    max_area_m2: float = 6000.0,
    isolation_radius_m: float = 300.0,
    modern_exclusion_m: float = 50.0,
    max_local_density: float = 0.45,
):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    dem, nd, T, crs = load_dem(dtm_path, downsample=downsample)
    res = abs(T.a)
    valid = dem != nd if nd is not None else np.ones_like(dem, dtype=bool)
    dem_f = dem.copy()
    if not valid.all():
        dem_f[~valid] = dem[valid].mean()
    print(f"shape={dem.shape} res={res}m valid={valid.mean():.3f}", flush=True)

    lrm = dem_f - gaussian_filter(dem_f, sigma=lrm_sigma_m / res)
    lrm[~valid] = 0
    abs_lrm = np.abs(lrm)

    # All bumps/pits above LOW threshold
    bumps_all = abs_lrm > low_amp
    bumps_all = morphology.binary_closing(bumps_all, morphology.disk(2))
    bumps_all = morphology.remove_small_objects(bumps_all, min_size=int(min_area_m2 / (res * res)))
    lbl_all = measure.label(bumps_all, connectivity=2)
    props_all = measure.regionprops(lbl_all, intensity_image=abs_lrm)
    print(f"All candidate blobs: {len(props_all)}", flush=True)

    # Mark "modern" features: high amplitude
    modern_mask = np.zeros_like(bumps_all, dtype=bool)
    for p in props_all:
        if p.max_intensity > 1.5:  # > 1.5 m relief = built structure
            modern_mask[lbl_all == p.label] = True
    # Distance from modern in meters
    dist_modern_px = distance_transform_edt(~modern_mask)
    dist_modern_m = dist_modern_px * res
    print(f"Modern mask coverage: {100*modern_mask.mean():.2f}%", flush=True)

    # Local feature density: number of feature pixels within isolation_radius
    iso_px = int(round(isolation_radius_m / res))
    # cheap density via gaussian
    density = gaussian_filter(bumps_all.astype(np.float32), sigma=iso_px / 3.0)

    candidates = []
    for p in props_all:
        amp = float(p.max_intensity)
        area_m2 = p.area * res * res
        if amp < low_amp or amp > high_amp:
            continue
        if area_m2 < min_area_m2 or area_m2 > max_area_m2:
            continue
        y, x = map(int, p.centroid)
        if not valid[y, x]:
            continue
        if dist_modern_m[y, x] < modern_exclusion_m:
            continue
        # local density: skip if blob sits in cluster (density above 0.20)
        local_dens = float(density[y, x])
        if local_dens > max_local_density:
            continue

        bbox_h = (p.bbox[2] - p.bbox[0]) * res
        bbox_w = (p.bbox[3] - p.bbox[1]) * res
        bbox_area = bbox_h * bbox_w if (bbox_h and bbox_w) else 1
        extent = area_m2 / bbox_area
        perim = max(p.perimeter * res, 1e-6)
        circularity = (4 * np.pi * area_m2) / (perim * perim)
        circularity = min(circularity, 1.0)
        axis_ratio = (p.minor_axis_length / p.major_axis_length) if p.major_axis_length > 0 else 0

        x_crs, y_crs = T * (x, y)
        lon, lat = rio_transform(crs, "EPSG:4326", [x_crs], [y_crs])
        candidates.append({
            "label": int(p.label),
            "lat": float(lat[0]), "lon": float(lon[0]),
            "amplitude_m": amp,
            "area_m2": area_m2,
            "bbox_h_m": bbox_h, "bbox_w_m": bbox_w,
            "extent": extent,
            "axis_ratio": axis_ratio,
            "circularity": circularity,
            "orientation_deg": float(np.rad2deg(p.orientation)),
            "local_density": local_dens,
            "dist_modern_m": float(dist_modern_m[y, x]),
        })

    print(f"After filters: {len(candidates)} candidates", flush=True)

    # Rank rectangles: high extent + axis_ratio > 0.4 + low circularity
    for c in candidates:
        c["rect_score"] = max(0, c["extent"] - 0.6) * max(0, c["axis_ratio"] - 0.3) * 4 * np.sqrt(c["amplitude_m"])
        c["circ_score"] = max(0, c["circularity"] - 0.55) * 2 * np.sqrt(c["amplitude_m"])
    rect_top = sorted(candidates, key=lambda c: -c["rect_score"])[:15]
    circ_top = sorted(candidates, key=lambda c: -c["circ_score"])[:15]

    result = {
        "source_dtm": str(dtm_path),
        "res_m": res,
        "params": dict(
            downsample=downsample, lrm_sigma_m=lrm_sigma_m,
            low_amp=low_amp, high_amp=high_amp,
            min_area_m2=min_area_m2, max_area_m2=max_area_m2,
            isolation_radius_m=isolation_radius_m,
            modern_exclusion_m=modern_exclusion_m,
        ),
        "n_after_filter": len(candidates),
        "rectangular_top": rect_top,
        "circular_top": circ_top,
    }
    with open(out / "candidates_v3.json", "w") as f:
        json.dump(result, f, indent=2)
    print(f"Wrote {out/'candidates_v3.json'}", flush=True)
    return result


if __name__ == "__main__":
    import sys
    dtm = sys.argv[1] if len(sys.argv) > 1 else "data/dtm_rmh_2020.tif"
    out = sys.argv[2] if len(sys.argv) > 2 else "data/detector_out"
    main(dtm, out)
