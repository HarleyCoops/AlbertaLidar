"""
Cultural signature detector for high-resolution bare-earth LiDAR DTMs.

Distinguishes rectilinear (HBC / colonial / modern grid) from curvilinear
(adaptive / Indigenous / natural) micro-topographic features by computing,
per spatial window:

  rectilinearity  = concentration of edge orientations at 0/90 degrees
  curvilinearity  = edge density with broad orientation spread (anti-grid)

Pipeline:
  1) Load DTM
  2) Local Relief Model: original - gaussian_blur(sigma=large)  -> micro-topo
  3) Sobel gradients on LRM
  4) Edge mask = |grad| > threshold
  5) For each window (default 100m x 100m at 1m px):
       - histogram of edge orientations mod 90 deg, 18 bins
       - rectilinearity = max(bin) / mean(bin)  (peaky at 0/90)
       - curvilinearity = edge_density * (1 - rectilinearity_norm)
  6) Subtract a "modern grid" mask (long continuous straight runs > N meters,
     aligned to cardinal) to bias toward non-modern rectilinear features.

Outputs:
  - hillshade.png       (visual)
  - lrm.png             (micro-topography)
  - rect_score.npy      (per-window rectilinearity)
  - curv_score.npy      (per-window curvilinearity)
  - candidates.json     (top-K windows with lat/lng)
  - heatmap_rect.png
  - heatmap_curv.png
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import transform as rio_transform
from scipy.ndimage import gaussian_filter, sobel, uniform_filter
from skimage import morphology


def hillshade(dem: np.ndarray, az_deg: float = 315.0, alt_deg: float = 35.0, z: float = 1.0) -> np.ndarray:
    az = np.deg2rad(360.0 - az_deg + 90.0)
    alt = np.deg2rad(alt_deg)
    dx = sobel(dem, axis=1) / 8.0
    dy = sobel(dem, axis=0) / 8.0
    slope = np.arctan(z * np.hypot(dx, dy))
    aspect = np.arctan2(-dx, dy)
    shaded = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    return np.clip(shaded, 0, 1)


def local_relief(dem: np.ndarray, sigma_m: float = 25.0) -> np.ndarray:
    """Subtract broad topography to expose features < sigma_m in scale."""
    blurred = gaussian_filter(dem, sigma=sigma_m)
    return dem - blurred


def window_scores(
    edges: np.ndarray,
    orient: np.ndarray,
    window_px: int = 100,
    stride_px: int = 50,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Vectorized per-window scores. Builds per-bin edge masks, sums them in
    each window via integral images, then computes rectilinearity / entropy /
    density at strided centers."""
    H, W = edges.shape
    n_bins = 18  # 10-deg bins over 0..180
    edges_b = edges.astype(bool)
    # Orientations in [0,180)
    ang = np.mod(np.rad2deg(orient), 180.0)
    bin_idx = np.clip((ang / (180.0 / n_bins)).astype(np.int32), 0, n_bins - 1)

    # Integral image of edge mask
    integ_edge = _integral(edges_b.astype(np.int32))

    # Integral image per orientation bin
    integ_bins = np.empty((n_bins,) + integ_edge.shape, dtype=np.int32)
    for b in range(n_bins):
        m = edges_b & (bin_idx == b)
        integ_bins[b] = _integral(m.astype(np.int32))

    n_rows = (H - window_px) // stride_px + 1
    n_cols = (W - window_px) // stride_px + 1

    # Window corner coordinates
    y0 = np.arange(n_rows) * stride_px
    x0 = np.arange(n_cols) * stride_px
    y1 = y0 + window_px
    x1 = x0 + window_px

    def sum_int(integ, y0, y1, x0, x1):
        # integ is (H+1, W+1)
        Y0, X0 = np.meshgrid(y0, x0, indexing="ij")
        Y1, X1 = np.meshgrid(y1, x1, indexing="ij")
        return integ[Y1, X1] - integ[Y0, X1] - integ[Y1, X0] + integ[Y0, X0]

    edge_count = sum_int(integ_edge, y0, y1, x0, x1).astype(np.float32)
    win_area = float(window_px * window_px)
    dens = edge_count / win_area

    bin_counts = np.empty((n_bins, n_rows, n_cols), dtype=np.float32)
    for b in range(n_bins):
        bin_counts[b] = sum_int(integ_bins[b], y0, y1, x0, x1)

    # Normalize to per-window prob
    total = bin_counts.sum(axis=0)
    total_safe = np.where(total > 0, total, 1.0)
    probs = bin_counts / total_safe[None]

    # rectilinearity: weight in cardinal-aligned bins (within 15deg of 0 or 90)
    # bin centers: 5,15,...; bins 0,1 cover 0-20deg (and 17 covers 170-180 ~ 0)
    cardinal_bins = [0, 1, n_bins - 1, 8, 9, 10]
    cardinal_w = probs[cardinal_bins].sum(axis=0)

    # entropy
    safe = np.clip(probs, 1e-9, 1.0)
    entropy = -(probs * np.log(safe)).sum(axis=0)
    entropy_norm = entropy / np.log(n_bins)

    rect = np.where(total > 30, cardinal_w, 0).astype(np.float32)
    curv = (dens * entropy_norm * (1.0 - cardinal_w)).astype(np.float32)
    curv = np.where(total > 30, curv, 0)
    return rect, curv, dens.astype(np.float32)


def _integral(a: np.ndarray) -> np.ndarray:
    """Summed-area table padded with a zero row/col."""
    H, W = a.shape
    integ = np.zeros((H + 1, W + 1), dtype=np.int64)
    integ[1:, 1:] = a.cumsum(axis=0).cumsum(axis=1)
    return integ


def main(
    dtm_path: str,
    out_dir: str,
    sigma_m: float = 25.0,
    edge_thresh: float = 0.06,
    window_m: float = 100.0,
    stride_m: float = 50.0,
    top_k: int = 25,
    downsample: int = 2,
):
    """downsample=2 means process at 2m px (5000x5000 for a 10k tile). Drops
    runtime ~4x. Candidate coordinates are still georeferenced correctly."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    print(f"Loading {dtm_path} (downsample={downsample}) ...", flush=True)
    with rasterio.open(dtm_path) as ds:
        dem_full = ds.read(1, out_shape=(ds.height // downsample, ds.width // downsample)).astype(np.float32)
        nodata = ds.nodata
        # Recompute transform for downsampled grid
        sx = ds.transform.a * downsample
        sy = ds.transform.e * downsample
        from affine import Affine
        transform = Affine(sx, ds.transform.b, ds.transform.c,
                           ds.transform.d, sy, ds.transform.f)
        crs = ds.crs
        native_res = ds.transform.a

    dem = dem_full
    res_m = abs(transform.a)  # meters per pixel
    print(f"DEM shape: {dem.shape}, res: {res_m}m", flush=True)

    window_px = max(4, int(round(window_m / res_m)))
    stride_px = max(2, int(round(stride_m / res_m)))
    sigma_px = sigma_m / res_m
    print(f"window_px={window_px}, stride_px={stride_px}, sigma_px={sigma_px}", flush=True)

    if nodata is not None:
        mask_valid = dem != nodata
        if not mask_valid.all():
            dem_fill = dem.copy()
            dem_fill[~mask_valid] = dem[mask_valid].mean()
            dem = dem_fill

    print("Computing hillshade...", flush=True)
    hs = hillshade(dem)
    np.save(out / "hillshade.npy", hs.astype(np.float32))

    print(f"Local relief model (sigma={sigma_m}m = {sigma_px:.1f}px)...", flush=True)
    lrm = local_relief(dem, sigma_m=sigma_px)
    np.save(out / "lrm.npy", lrm)

    print("Sobel gradients on LRM...", flush=True)
    gx = sobel(lrm, axis=1)
    gy = sobel(lrm, axis=0)
    mag = np.hypot(gx, gy)
    orient = np.arctan2(gy, gx)  # radians, -pi..pi

    # Normalize magnitudes
    mag_p95 = np.percentile(mag, 95)
    mag_n = np.clip(mag / max(mag_p95, 1e-6), 0, 1)
    edges = (mag_n > edge_thresh).astype(np.uint8)
    # Clean speckle
    edges = morphology.remove_small_objects(edges.astype(bool), min_size=8).astype(np.uint8)
    print(f"Edge pixels: {int(edges.sum())} ({100*edges.mean():.2f}%)", flush=True)

    print(f"Window scoring ({window_px}px windows, stride {stride_px}px)...", flush=True)
    rect, curv, dens = window_scores(edges, orient, window_px=window_px, stride_px=stride_px)
    np.save(out / "rect_score.npy", rect)
    np.save(out / "curv_score.npy", curv)
    np.save(out / "dens_score.npy", dens)

    # Convert window indices to centroid pixel coords
    def win_to_pix(ri, ci):
        return (ri * stride_px + window_px // 2, ci * stride_px + window_px // 2)

    def pix_to_lonlat(py, px):
        # rasterio transform: x,y in CRS units
        x, y = transform * (px, py)
        lon, lat = rio_transform(crs, "EPSG:4326", [x], [y])
        return float(lon[0]), float(lat[0])

    # ----- candidate selection -----
    # Rectilinear candidates: high rect score but FILTER out tiles whose edges
    # are part of long modern grid runs (i.e. >>window length straight lines).
    # Quick approximation: mask any pixel that participates in a horizontal or
    # vertical edge run longer than 250m by morphological opening with a long
    # SE, then recompute rectilinear density on a residual edge map.
    long_len_px = max(20, int(round(250.0 / res_m)))
    long_horiz = morphology.binary_opening(edges.astype(bool), morphology.rectangle(1, long_len_px))
    long_vert = morphology.binary_opening(edges.astype(bool), morphology.rectangle(long_len_px, 1))
    long_grid = long_horiz | long_vert
    edges_residual = edges.astype(bool) & ~long_grid
    edges_residual = morphology.remove_small_objects(edges_residual, min_size=8).astype(np.uint8)
    print(f"Residual edges after road/section-line removal: {int(edges_residual.sum())}", flush=True)

    rect_r, curv_r, dens_r = window_scores(
        edges_residual, orient, window_px=window_px, stride_px=stride_px
    )
    np.save(out / "rect_score_residual.npy", rect_r)
    np.save(out / "curv_score_residual.npy", curv_r)

    # Final rectilinear candidate score: high cardinal-edge concentration WITH
    # nonzero residual density (so not pure section line).
    final_rect = rect_r * np.sqrt(dens_r)
    final_curv = curv_r

    def topk(score: np.ndarray, k: int):
        flat = score.flatten()
        idx = np.argpartition(flat, -k)[-k:]
        idx = idx[np.argsort(-flat[idx])]
        rows, cols = np.unravel_index(idx, score.shape)
        out = []
        for r, c in zip(rows, cols):
            py, px = win_to_pix(r, c)
            lon, lat = pix_to_lonlat(py, px)
            out.append({
                "win_row": int(r), "win_col": int(c),
                "pixel_row": int(py), "pixel_col": int(px),
                "lat": lat, "lon": lon,
                "score": float(score[r, c]),
                "rect_residual": float(rect_r[r, c]),
                "curv": float(curv_r[r, c]),
                "edge_density": float(dens_r[r, c]),
            })
        return out

    rect_top = topk(final_rect, top_k)
    curv_top = topk(final_curv, top_k)

    candidates = {
        "source_dtm": str(dtm_path),
        "crs": str(crs),
        "resolution_m": float(transform.a),
        "window_m": float(window_px * transform.a),
        "stride_m": float(stride_px * transform.a),
        "sigma_lrm_m": float(sigma_m),
        "edge_threshold_norm": float(edge_thresh),
        "rectilinear_candidates": rect_top,
        "curvilinear_candidates": curv_top,
    }
    with open(out / "candidates.json", "w") as f:
        json.dump(candidates, f, indent=2)
    print(f"Wrote {out / 'candidates.json'}", flush=True)
    return candidates


if __name__ == "__main__":
    import sys
    dtm = sys.argv[1] if len(sys.argv) > 1 else "data/dtm_rmh_2020.tif"
    out = sys.argv[2] if len(sys.argv) > 2 else "data/detector_out"
    main(dtm, out)
