"""Crop the native-1m DTM around a candidate lat/lng and render a triptych:
hillshade, LRM, and a contour overlay. Saves PNG."""
from __future__ import annotations
import json, math
from pathlib import Path
import numpy as np
import rasterio
from rasterio.warp import transform as rio_transform
from scipy.ndimage import gaussian_filter, sobel
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def hillshade(dem, az=315.0, alt=35.0, z=1.5):
    az_r = np.deg2rad(360.0 - az + 90.0)
    alt_r = np.deg2rad(alt)
    dx = sobel(dem, axis=1) / 8.0
    dy = sobel(dem, axis=0) / 8.0
    slope = np.arctan(z * np.hypot(dx, dy))
    aspect = np.arctan2(-dx, dy)
    shaded = np.sin(alt_r) * np.cos(slope) + np.cos(alt_r) * np.sin(slope) * np.cos(az_r - aspect)
    return np.clip(shaded, 0, 1)


def crop_and_render(dtm_path: str, lat: float, lon: float, half_size_m: float, out_png: str, label: str = ""):
    with rasterio.open(dtm_path) as ds:
        # Convert lat/lon to dataset CRS coords
        xs, ys = rio_transform("EPSG:4326", ds.crs, [lon], [lat])
        cx, cy = xs[0], ys[0]
        # Pixel coords of center
        inv = ~ds.transform
        px_c, py_c = inv * (cx, cy)
        px_c, py_c = int(round(px_c)), int(round(py_c))
        half_px = int(round(half_size_m / abs(ds.transform.a)))
        x0 = max(0, px_c - half_px); x1 = min(ds.width, px_c + half_px)
        y0 = max(0, py_c - half_px); y1 = min(ds.height, py_c + half_px)
        window = rasterio.windows.Window(x0, y0, x1 - x0, y1 - y0)
        dem = ds.read(1, window=window).astype(np.float32)
        nd = ds.nodata
        T = ds.window_transform(window)
        res = abs(T.a)
        if nd is not None:
            m = dem != nd
            if not m.all():
                dem[~m] = dem[m].mean() if m.any() else 0
        print(f"Crop shape {dem.shape}, res {res} m, extent {dem.shape[1]*res}x{dem.shape[0]*res} m")
        # Multi-azimuth hillshade for archaeology
        hs = np.zeros_like(dem)
        for az in (315, 45, 135, 225):
            hs += hillshade(dem, az=az, alt=25.0, z=2.0)
        hs /= 4
        # LRM
        sigma_px = 15.0 / res
        lrm = dem - gaussian_filter(dem, sigma=sigma_px)
        # Slope
        gx = sobel(dem, axis=1) / (8.0 * res); gy = sobel(dem, axis=0) / (8.0 * res)
        slope = np.rad2deg(np.arctan(np.hypot(gx, gy)))

        fig, axes = plt.subplots(1, 3, figsize=(16, 6))
        extent = [0, dem.shape[1] * res, dem.shape[0] * res, 0]

        axes[0].imshow(hs, cmap="gray", extent=extent)
        axes[0].set_title("Multi-az hillshade (1 m, low sun)")
        axes[0].set_xlabel("metres east"); axes[0].set_ylabel("metres south")

        im = axes[1].imshow(np.clip(lrm, -0.5, 0.5), cmap="RdBu_r", extent=extent)
        axes[1].set_title("Local relief model (sigma=15 m)")
        axes[1].set_xlabel("metres east")
        plt.colorbar(im, ax=axes[1], fraction=0.046, pad=0.04, label="m")

        axes[2].imshow(hs, cmap="gray", extent=extent, alpha=0.6)
        cs = axes[2].contour(np.flipud(dem), levels=15, colors="orange", linewidths=0.5, extent=extent)
        axes[2].set_title("Contour overlay")
        axes[2].set_xlabel("metres east")

        title = f"LiDAR crop @ {lat:.5f}, {lon:.5f}  ({label})"
        fig.suptitle(title, fontsize=13)
        plt.tight_layout()
        plt.savefig(out_png, dpi=140, bbox_inches="tight")
        print(f"Wrote {out_png}")
        # Also save the cropped DTM for Blender
        out_tif = out_png.replace(".png", "_dtm.tif")
        with rasterio.open(out_tif, "w", driver="GTiff", height=dem.shape[0], width=dem.shape[1],
                           count=1, dtype="float32", crs=ds.crs, transform=T, nodata=-32767.0) as dst:
            dst.write(dem.astype(np.float32), 1)
        print(f"Wrote cropped DTM: {out_tif}")
        return {"shape": dem.shape, "res_m": res, "out_png": out_png, "out_tif": out_tif}


if __name__ == "__main__":
    import sys
    dtm = sys.argv[1]
    lat = float(sys.argv[2])
    lon = float(sys.argv[3])
    half = float(sys.argv[4]) if len(sys.argv) > 4 else 150.0
    out = sys.argv[5] if len(sys.argv) > 5 else "data/candidate_crop.png"
    label = sys.argv[6] if len(sys.argv) > 6 else ""
    crop_and_render(dtm, lat, lon, half, out, label)
