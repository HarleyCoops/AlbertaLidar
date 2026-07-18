# Export Blender-consumable assets from the prepared COP30 grid + ESRI imagery:
#   - emerald_surface.ply   : point cloud (repo pipeline format: xyz + RGB vertex colors)
#   - dem_grid.npy          : float32 z grid, km, VE-baked (for the solid mesh)
#   - scene_meta.json       : grid geometry + local-km coordinates of lake/lodge/peaks
#
# Local frame: origin at AOI centre, x/y in km (UTM EPSG:2955 / 1000), z in km
# with vertical exaggeration baked in (repo convention VE = 1.5).
import json
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from pyproj import Transformer

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "blender"
OUT.mkdir(parents=True, exist_ok=True)

VE = 1.5
EPSG = 2955

summary = json.loads((ROOT / "emerald_summary.json").read_text())
LODGE = summary["site"]
PEAKS = summary["peaks"]
LAKE = {"name": "Emerald Lake", "lat": 51.4440, "lon": -116.5310}

to_utm = Transformer.from_crs(4326, EPSG, always_xy=True)

with rasterio.open(DATA / "emerald_cop30_utm11.tif") as src:
    dem = src.read(1).astype(np.float32)
    transform = src.transform

img = np.asarray(Image.open(ROOT / "imagery" / "esri_world_utm11.png").convert("RGB"),
                 dtype=np.uint8)
meta_img = json.loads((ROOT / "imagery" / "esri_world_utm11.json").read_text())
minx, miny, maxx, maxy = meta_img["bbox_utm"]

rows, cols = dem.shape
cx = transform.c + cols * transform.a / 2
cy = transform.f - rows * abs(transform.e) / 2
zmin = float(dem.min())

# per-cell centre coords (local km)
col_idx, row_idx = np.meshgrid(np.arange(cols), np.arange(rows))
x = (transform.c + (col_idx + 0.5) * transform.a - cx) / 1000.0
y = (transform.f - (row_idx + 0.5) * abs(transform.e) - cy) / 1000.0
z = ((dem - zmin) * VE) / 1000.0

# sample imagery at cell centres
u = (transform.c + (col_idx + 0.5) * transform.a - minx) / (maxx - minx)
v = (maxy - (transform.f - (row_idx + 0.5) * abs(transform.e))) / (maxy - miny)
iu = np.clip((u * (img.shape[1] - 1)).astype(int), 0, img.shape[1] - 1)
iv = np.clip((v * (img.shape[0] - 1)).astype(int), 0, img.shape[0] - 1)
rgb = img[iv, iu]

# --- PLY point cloud (repo format) ---
ply_path = OUT / "emerald_surface.ply"
n = rows * cols
with open(ply_path, "w") as f:
    f.write("ply\nformat ascii 1.0\n")
    f.write(f"element vertex {n}\n")
    f.write("property float x\nproperty float y\nproperty float z\n")
    f.write("property uchar red\nproperty uchar green\nproperty uchar blue\n")
    f.write("end_header\n")
    xs, ys, zs = x.ravel(), y.ravel(), z.ravel()
    r, g, b = rgb[..., 0].ravel(), rgb[..., 1].ravel(), rgb[..., 2].ravel()
    for i in range(n):
        f.write(f"{xs[i]:.4f} {ys[i]:.4f} {zs[i]:.4f} {r[i]} {g[i]} {b[i]}\n")
print("wrote", ply_path, n, "points")

# --- grid for solid mesh ---
np.save(OUT / "dem_grid.npy", z.astype(np.float32))

def local(lat, lon):
    ux, uy = to_utm.transform(lon, lat)
    return [round((ux - cx) / 1000.0, 4), round((uy - cy) / 1000.0, 4)]

def height_at(lat, lon):
    ux, uy = to_utm.transform(lon, lat)
    c = int(np.clip((ux - transform.c) / transform.a, 0, cols - 1))
    rr = int(np.clip((transform.f - uy) / abs(transform.e), 0, rows - 1))
    return float(((dem[rr, c] - zmin) * VE) / 1000.0)

# lake level: median of lowest 5% inside a 700 m radius of lake centre
lux, luy = to_utm.transform(LAKE["lon"], LAKE["lat"])
d2 = ((np.hypot(x - (lux - cx) / 1000.0, y - (luy - cy) / 1000.0)) * 1000.0) ** 2
lake_cells = dem[d2 < 700 ** 2]
lake_z_true = float(np.percentile(lake_cells, 5))
lake_z = ((lake_z_true - zmin) * VE) / 1000.0

meta = {
    "shape": [rows, cols],
    "res_m": float(transform.a),
    "extent_km": [float(x.min()), float(x.max()), float(y.min()), float(y.max())],
    "z_range_km": [0.0, float(z.max())],
    "ve": VE,
    "z_min_true_m": zmin,
    "lake": {"name": LAKE["name"], "local": local(LAKE["lat"], LAKE["lon"]),
             "z_km": round(lake_z, 4), "z_true_m": round(lake_z_true, 1)},
    "lodge": {"name": LODGE["name"], "local": local(LODGE["lat"], LODGE["lon"]),
              "z_km": round(height_at(LODGE["lat"], LODGE["lon"]), 4)},
    "peaks": [{"name": p["name"], "local": local(p["lat"], p["lon"]),
               "z_km": round(height_at(p["lat"], p["lon"]), 4)} for p in PEAKS],
    "imagery_png": str((ROOT / "imagery" / "esri_world_utm11.png").resolve()),
    "ply": str(ply_path.resolve()),
    "grid_npy": str((OUT / "dem_grid.npy").resolve()),
    "source": "Copernicus DEM GLO-30 + ESRI World Imagery - no public LiDAR at site",
}
(OUT / "scene_meta.json").write_text(json.dumps(meta, indent=2))
print(json.dumps({k: meta[k] for k in ("shape", "extent_km", "z_range_km", "lake", "lodge")}, indent=2))
