# 02 — Density scan: sample one COPC tile header per LiDAR project via HTTP range
# requests (375 bytes each — no tile downloads) and rank projects by point density.
# Reads the Alberta slice of the tile index once (single pyogrio pass, nogeometry)
# and fans out only the 375-byte HTTP Range header probes across 20 threads.
# Usage: python 02_density_scan.py [west south east north] [--refresh]  (default: Alberta)
import importlib.util, json, os, re, struct, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

import geopandas as gpd
import pyogrio

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("cov", os.path.join(HERE, "01_find_coverage.py"))
cov = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cov)


def las_header_stats(url):
    """LAS 1.4 header via one 375-byte range request: point count, footprint, density."""
    req = urllib.request.Request(url, headers={"Range": "bytes=0-374"})
    b = urllib.request.urlopen(req, timeout=20).read()
    legacy = struct.unpack_from("<I", b, 107)[0]
    mx, mnx, my, mny, mz, mnz = struct.unpack_from("<6d", b, 179)
    n = struct.unpack_from("<Q", b, 247)[0] or legacy
    area = max((mx - mnx) * (my - mny), 1.0)
    return int(n), float(n / area)


def _extract_year(project_name, tile_url):
    for text in (os.path.basename(tile_url or ""), project_name or ""):
        m = re.search(r"(20[0-2]\d|199\d)", text)
        if m:
            return int(m.group(1))
    return None


def scan(bbox=(-120.1, 48.9, -110.0, 60.1), workers=20, refresh=False):
    cov.ensure_indexes(refresh=refresh)
    proj_shp = os.path.join(cov.CACHE, cov.INDEXES[0], f"{cov.INDEXES[0]}.shp")
    tiles_shp = os.path.join(cov.CACHE, cov.INDEXES[1], f"{cov.INDEXES[1]}.shp")

    projects = gpd.read_file(proj_shp, bbox=bbox)
    # Single fast table read of tile attributes inside bbox (no geometry overhead!)
    tiles_df = pyogrio.read_dataframe(tiles_shp, bbox=bbox, columns=["Project", "URL"], read_geometry=False)
    grouped = {}
    for proj_name, grp in tiles_df.groupby("Project"):
        urls = grp["URL"].tolist()
        if urls:
            grouped[proj_name] = (urls[len(urls) // 2], len(urls))

    jobs = []
    for _, row in projects.iterrows():
        c = row.geometry.centroid
        hit = grouped.get(row.Project)
        if not hit:
            b = row.geometry.bounds
            sub = pyogrio.read_dataframe(tiles_shp, bbox=b, columns=["Project", "URL"], read_geometry=False)
            sub = sub[sub["Project"] == row.Project]
            if not len(sub):
                continue
            urls = sub["URL"].tolist()
            hit = (urls[len(urls) // 2], len(urls))
        jobs.append((row.Project, row.Provider, float(c.x), float(c.y), hit[0], hit[1]))

    def probe_one(item):
        proj_name, provider, cx, cy, sample_url, tile_count = item
        try:
            n, d = las_header_stats(sample_url)
            return dict(
                project=proj_name,
                provider=provider,
                density=round(d, 1),
                points_per_tile=n,
                tiles_in_bbox=tile_count,
                year=_extract_year(proj_name, sample_url),
                sample_tile_url=sample_url,
                cx=round(cx, 5),
                cy=round(cy, 5),
            )
        except Exception:
            return None

    with ThreadPoolExecutor(workers) as ex:
        results = [r for r in ex.map(probe_one, jobs) if r]
    results.sort(key=lambda r: -r["density"])
    return results


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--refresh"]
    refresh = "--refresh" in sys.argv[1:]
    bbox = tuple(map(float, args[:4])) if len(args) == 4 else (-120.1, 48.9, -110.0, 60.1)
    res = scan(bbox, refresh=refresh)
    out_path = os.path.join(HERE, "ab_density.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(f"{len(res)} projects sampled — top 12:")
    for r in res[:12]:
        yr = f" [{r['year']}]" if r.get("year") else ""
        print(f"  {r['density']:6.1f} pts/m²  {r['project']} ({r['provider']}){yr}  ({r['tiles_in_bbox']} tiles)")
