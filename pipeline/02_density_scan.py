# 02 — Density scan: sample one COPC tile header per LiDAR project via HTTP range
# requests (375 bytes each — no tile downloads) and rank projects by point density.
# This is how we know where the highest-density data in Alberta is.
# Usage: python 02_density_scan.py [west south east north]  (default: Alberta)
import json, struct, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

import geopandas as gpd

import importlib.util, os
spec = importlib.util.spec_from_file_location("cov", os.path.join(os.path.dirname(__file__), "01_find_coverage.py"))
cov = importlib.util.module_from_spec(spec); spec.loader.exec_module(cov)


def las_header_stats(url):
    """LAS 1.4 header via one range request: point count, footprint, density."""
    req = urllib.request.Request(url, headers={"Range": "bytes=0-374"})
    b = urllib.request.urlopen(req, timeout=15).read()
    legacy = struct.unpack_from("<I", b, 107)[0]
    mx, mnx, my, mny, mz, mnz = struct.unpack_from("<6d", b, 179)
    n = struct.unpack_from("<Q", b, 247)[0] or legacy
    return n, n / ((mx - mnx) * (my - mny))


def scan(bbox=(-120, 49, -110, 60), workers=20):
    cov.ensure_indexes()
    projects = gpd.read_file(os.path.join(cov.CACHE, cov.INDEXES[0], f"{cov.INDEXES[0]}.shp")).cx[
        bbox[0]:bbox[2], bbox[1]:bbox[3]]
    tiles_shp = os.path.join(cov.CACHE, cov.INDEXES[1], f"{cov.INDEXES[1]}.shp")

    def sample(row):
        c = row.geometry.centroid
        try:
            t = gpd.read_file(tiles_shp, bbox=(c.x - .05, c.y - .05, c.x + .05, c.y + .05))
            t = t[t.Project == row.Project]
            if not len(t):
                return None
            n, d = las_header_stats(t.iloc[len(t) // 2]["URL"])
            return dict(project=row.Project, provider=row.Provider,
                        density=round(d, 1), points_per_tile=n, cx=c.x, cy=c.y)
        except Exception:
            return None

    with ThreadPoolExecutor(workers) as ex:
        results = [r for r in ex.map(sample, [r for _, r in projects.iterrows()]) if r]
    results.sort(key=lambda r: -r["density"])
    return results


if __name__ == "__main__":
    bbox = tuple(map(float, sys.argv[1:5])) if len(sys.argv) == 5 else (-120, 49, -110, 60)
    res = scan(bbox)
    json.dump(res, open(os.path.join(os.path.dirname(__file__), "ab_density.json"), "w"), indent=1)
    print(f"{len(res)} projects sampled — top 10:")
    for r in res[:10]:
        print(f"  {r['density']:6.1f} pts/m²  {r['project']} ({r['provider']})")
