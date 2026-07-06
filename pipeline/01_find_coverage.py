# 01 — Find CanElevation LiDAR point-cloud tiles for any lat/lon in Canada.
# Downloads NRCan's official tile/project indexes once, then answers AOI queries locally.
# Usage: python 01_find_coverage.py <lat> <lon> [radius_deg=0.02]
import os, sys, zipfile, urllib.request
import geopandas as gpd

S3 = "https://canelevation-lidar-point-clouds.s3.ca-central-1.amazonaws.com/pointclouds_nuagespoints"
INDEXES = ("Index_LiDARprojects_projetslidar", "Index_LiDARtiles_tuileslidar")
CACHE = os.path.join(os.path.dirname(__file__), "_index_cache")


def ensure_indexes():
    os.makedirs(CACHE, exist_ok=True)
    for name in INDEXES:
        shp = os.path.join(CACHE, name, f"{name}.shp")
        if os.path.exists(shp):
            continue
        z = os.path.join(CACHE, f"{name}.zip")
        print(f"downloading {name} …")
        urllib.request.urlretrieve(f"{S3}/{name}.zip", z)
        with zipfile.ZipFile(z) as zf:
            zf.extractall(os.path.join(CACHE, name))


def query(lat, lon, r=0.02):
    ensure_indexes()
    bbox = (lon - r, lat - r, lon + r, lat + r)
    tiles = gpd.read_file(os.path.join(CACHE, INDEXES[1], f"{INDEXES[1]}.shp"), bbox=bbox)
    projects = gpd.read_file(os.path.join(CACHE, INDEXES[0], f"{INDEXES[0]}.shp"), bbox=bbox)
    return projects, tiles


if __name__ == "__main__":
    lat, lon = float(sys.argv[1]), float(sys.argv[2])
    r = float(sys.argv[3]) if len(sys.argv) > 3 else 0.02
    projects, tiles = query(lat, lon, r)
    print(f"\n{len(projects)} projects / {len(tiles)} tiles within ±{r}° of ({lat}, {lon})\n")
    for _, row in tiles.iterrows():
        print(f"  {row['Project']:40s} {row['URL']}")
