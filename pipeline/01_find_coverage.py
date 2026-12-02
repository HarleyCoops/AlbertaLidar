# 01 — Find CanElevation LiDAR point-cloud tiles for any lat/lon in Canada.
# Downloads NRCan's official tile/project indexes once (or refreshes with --refresh),
# records S3 Last-Modified/ETag metadata, and answers AOI queries locally.
# Usage:
#   python 01_find_coverage.py <lat> <lon> [radius_deg=0.02] [--refresh]
#   python 01_find_coverage.py --refresh
import json, os, shutil, sys, time, zipfile, urllib.request
import geopandas as gpd

S3 = "https://canelevation-lidar-point-clouds.s3.ca-central-1.amazonaws.com/pointclouds_nuagespoints"
INDEXES = ("Index_LiDARprojects_projetslidar", "Index_LiDARtiles_tuileslidar")
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_index_cache")
META_PATH = os.path.join(CACHE, "index_meta.json")


def remote_index_info():
    """HEAD NRCan S3 index zips to check Last-Modified, ETag, and Content-Length."""
    info = {}
    for name in INDEXES:
        url = f"{S3}/{name}.zip"
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=20) as r:
            h = r.headers
            info[name] = {
                "url": url,
                "last_modified": h.get("Last-Modified"),
                "etag": (h.get("ETag") or "").strip('"'),
                "bytes": int(h.get("Content-Length") or 0),
            }
    return info


def local_index_info():
    if os.path.exists(META_PATH):
        try:
            with open(META_PATH, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def ensure_indexes(refresh=False):
    os.makedirs(CACHE, exist_ok=True)
    meta = local_index_info()
    remote = remote_index_info() if refresh else {}
    changed = False
    for name in INDEXES:
        shp_dir = os.path.join(CACHE, name)
        shp = os.path.join(shp_dir, f"{name}.shp")
        need = (
            (not os.path.exists(shp))
            or (refresh and meta.get(name, {}).get("etag") != remote.get(name, {}).get("etag"))
            or (refresh and not meta.get(name))
        )
        if not need:
            continue
        z = os.path.join(CACHE, f"{name}.zip")
        url = f"{S3}/{name}.zip"
        print(f"downloading {name}.zip from NRCan S3 …", flush=True)
        with urllib.request.urlopen(url, timeout=300) as r, open(z, "wb") as out:
            h = r.headers
            shutil.copyfileobj(r, out, length=1024 * 1024)
            meta[name] = {
                "url": url,
                "last_modified": h.get("Last-Modified"),
                "etag": (h.get("ETag") or "").strip('"'),
                "bytes": int(h.get("Content-Length") or os.path.getsize(z)),
                "downloaded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
        tmp_dir = shp_dir + "_tmp"
        if os.path.exists(tmp_dir):
            shutil.rmtree(tmp_dir)
        with zipfile.ZipFile(z) as zf:
            zf.extractall(tmp_dir)
        if os.path.exists(shp_dir):
            shutil.rmtree(shp_dir)
        os.rename(tmp_dir, shp_dir)
        changed = True
    if changed or (refresh and remote):
        for name, rinfo in remote.items():
            meta.setdefault(name, {}).update(rinfo)
        with open(META_PATH, "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)
    return meta


def query(lat, lon, r=0.02, refresh=False):
    ensure_indexes(refresh=refresh)
    bbox = (lon - r, lat - r, lon + r, lat + r)
    tiles = gpd.read_file(os.path.join(CACHE, INDEXES[1], f"{INDEXES[1]}.shp"), bbox=bbox)
    projects = gpd.read_file(os.path.join(CACHE, INDEXES[0], f"{INDEXES[0]}.shp"), bbox=bbox)
    return projects, tiles


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--refresh"]
    refresh = "--refresh" in sys.argv[1:]
    if not args:
        meta = ensure_indexes(refresh=True)
        print(json.dumps(meta, indent=2))
        sys.exit(0)
    lat, lon = float(args[0]), float(args[1])
    r = float(args[2]) if len(args) > 2 else 0.02
    projects, tiles = query(lat, lon, r, refresh=refresh)
    print(f"\n{len(projects)} projects / {len(tiles)} tiles within ±{r}° of ({lat}, {lon})\n")
    for _, row in tiles.iterrows():
        print(f"  {row['Project']:40s} {row['URL']}")
