# 20 — Global search for Alberta LiDAR.
#
# Two real sources, cross-checked:
#   1. NRCan CanElevation tile/project index, scoped to Alberta — the
#      authoritative source for raw, downloadable point-cloud tiles (same
#      index 01_find_coverage.py reads, here indexed province-wide and
#      queried with correct polygon containment instead of loose bbox).
#   2. GeoDiscover Alberta's own catalog (geodiscover.alberta.ca/geoportal),
#      queried live via its OpenSearch API — the province's metadata record
#      of LiDAR-derived and LiDAR-adjacent datasets (habitat models, DEMs,
#      wet-areas mapping). Not a tile index — treat hits as catalog records
#      to open, not download URLs.
#
# A note on "Provider" — read this before filtering on it. The CanElevation
# index tags each project AB, NRCAN, or BC by who *submitted* it to the
# federal program, not who commissioned or paid for the survey. Checked
# against this repo's own README: Calgary_West_utm11_2020 — the flight
# behind the best-documented archaeology in the province, Fort Calgary and
# Paskapoo Slopes at 100+ pts/m² — is tagged Provider=NRCAN. Only 45 of the
# 112 projects touching Alberta (40%) carry Provider=AB; filtering to AB
# alone would silently drop the majority of real Alberta coverage,
# including the best of it. So: this tool searches every provider whose
# footprint touches Alberta by default, and labels each hit's provider
# rather than filtering on it. Provider=AB remains available as an
# explicit, separately-reported slice for anyone who specifically wants
# "flights the Alberta government itself was the submitting party for."
#
# `--build` writes the full Alberta-touching project index (all providers)
# to ab_all_projects_full.geojson — 112 projects, live-queried against the
# current NRCan index each run. Complements (does not replace) the
# repo's existing ab_projects.geojson, a hand-curated 110-project snapshot
# that 07_borden_sites.py depends on — that file mixes providers too, just
# without a `provider` column making the split visible or re-queryable.
#
# A point query does polygon containment (not bbox overlap) in EPSG:3400
# (NAD83 / Alberta 10-TM Forest — low-distortion across the whole province,
# avoiding the UTM 11N/12N zone-boundary bugs a per-point UTM pick would
# hit near -114°W). Bbox-only lookups can lie: a project's bounding box can
# span a real gap in its own tile mosaic — see logistics/campsite-check
# notes on Old Bow Fort in the epic-summer-2026 repo for the case that
# found this the hard way (a loose-radius query said "covered"; the
# nearest actual tile was 854 m from the site).
#
# Usage:
#   python 20_ab_gov_lidar_index.py --build                   # refresh the full AB-touching index
#   python 20_ab_gov_lidar_index.py <lat> <lon> [radius_deg]   # query a point (default 0.05)
#   python 20_ab_gov_lidar_index.py <lat> <lon> [radius_deg] --provider AB   # AB-submitted only
import importlib.util
import os
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from math import cos, radians

import geopandas as gpd
from shapely.geometry import Point

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("cov", os.path.join(HERE, "01_find_coverage.py"))
cov = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cov)

WORK_CRS = "EPSG:3400"    # NAD83 / Alberta 10-TM (Forest) — whole-province, low-distortion
SOURCE_CRS = "EPSG:4617"  # NAD83(CSRS) geographic — what the CanElevation index ships in
ALBERTA_BBOX = (-120.1, 48.9, -110.0, 60.1)  # generous — Alberta plus a little of every neighbour
FULL_INDEX_PATH = os.path.join(HERE, "ab_all_projects_full.geojson")
GEODISCOVER_OPENSEARCH = "https://geodiscover.alberta.ca/geoportal/opensearch"

# crude signal for "this catalog record is probably a raw point cloud / elevation
# surface, not a derived analysis product" — used only to label results, never to drop them
RAW_HINTS = ("lidar", "point cloud", "las ", ".las", ".laz", "dem", "dsm", "dtm",
             "digital elevation", "digital surface", "airborne laser")
DERIVED_HINTS = ("habitat model", "ecosite", "wet area", "land cover", "stratigraphic",
                 "surficial geology", "vegetation inventory")


def _to_work_crs(gdf):
    return gdf.set_crs(SOURCE_CRS, allow_override=True).to_crs(WORK_CRS)


def build_full_index(refresh=False):
    """Every project (any provider) whose footprint touches Alberta."""
    if os.path.exists(FULL_INDEX_PATH) and not refresh:
        return gpd.read_file(FULL_INDEX_PATH)

    cov.ensure_indexes()
    shp = os.path.join(cov.CACHE, cov.INDEXES[0], f"{cov.INDEXES[0]}.shp")
    projects = gpd.read_file(shp, bbox=ALBERTA_BBOX)
    projects = projects.set_crs(SOURCE_CRS, allow_override=True)
    projects.to_file(FULL_INDEX_PATH, driver="GeoJSON")
    return projects


def _opensearch_page(q, bbox=None, count=25, start_index=1):
    params = {"q": q, "count": str(count), "startIndex": str(start_index)}
    if bbox:
        params["bbox"] = ",".join(f"{v:.6f}" for v in bbox)
    url = f"{GEODISCOVER_OPENSEARCH}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=20) as r:
        return ET.fromstring(r.read())


def geodiscover_search(bbox=None, q='lidar OR "point cloud" OR DEM OR DSM', max_results=25):
    """Live cross-check against Alberta's own catalog. Returns catalog records, not tiles."""
    ns = {
        "atom": "http://www.w3.org/2005/Atom",
        "os": "http://a9.com/-/spec/opensearch/1.1/",
        "georss": "http://www.georss.org/georss",
    }
    out, start, total = [], 1, None
    while len(out) < max_results:
        root = _opensearch_page(q, bbox=bbox, count=25, start_index=start)
        if total is None:
            tr = root.find("os:totalResults", ns)
            total = int(tr.text) if tr is not None else 0
        entries = root.findall("atom:entry", ns)
        if not entries:
            break
        for e in entries:
            title_el = e.find("atom:title", ns)
            link_el = e.find("atom:link", ns)
            box_el = e.find("georss:box", ns)
            summary_el = e.find("atom:summary", ns)
            title = (title_el.text or "").strip() if title_el is not None else ""
            summary = (summary_el.text or "") if summary_el is not None else ""
            blob = (title + " " + summary).lower()
            kind = "raw/elevation" if any(h in blob for h in RAW_HINTS) else (
                   "derived" if any(h in blob for h in DERIVED_HINTS) else "unclassified")
            out.append({"title": title, "link": link_el.get("href") if link_el is not None else None,
                        "box": box_el.text if box_el is not None else None, "kind": kind})
        start += len(entries)
        if start > total:
            break
    return out, total


def query_point(lat, lon, r=0.05, provider=None):
    """Polygon-correct coverage check for one point, both sources.

    provider=None searches every provider touching Alberta (the honest default —
    see module docstring for why an AB-only filter undercounts real coverage).
    Pass provider="AB" to restrict to Alberta-government-submitted flights only.
    """
    lon_pad = r / max(0.15, cos(radians(lat)))
    bbox = (lon - lon_pad, lat - r, lon + lon_pad, lat + r)

    cov.ensure_indexes()
    tiles = gpd.read_file(os.path.join(cov.CACHE, cov.INDEXES[1], f"{cov.INDEXES[1]}.shp"), bbox=bbox)
    if provider:
        tiles = tiles[tiles.Provider == provider].copy()

    pt_wgs = gpd.GeoSeries([Point(lon, lat)], crs=SOURCE_CRS)
    pt_work = pt_wgs.to_crs(WORK_CRS).iloc[0]

    result = {
        "point": {"lat": lat, "lon": lon},
        "provider_filter": provider,
        "canelevation": {"tiles_in_radius": int(len(tiles)), "exact_hit": None,
                          "nearest": None, "nearest_dist_m": None, "projects_by_provider": {}},
        "geodiscover": [],
        "verdict": "NO COVERAGE",
    }

    if len(tiles):
        result["canelevation"]["projects_by_provider"] = (
            tiles.groupby("Provider")["Project"].unique().apply(sorted).apply(list).to_dict())
        work = _to_work_crs(tiles)
        hit = work[work.geometry.contains(pt_work)]
        if len(hit):
            idx = hit.index[0]
            row = tiles.loc[idx]
            result["canelevation"]["exact_hit"] = {"tile": row.Tile_name, "project": row.Project,
                                                     "provider": row.Provider, "url": row.URL}
            result["verdict"] = "COVERED"
        else:
            work["_dist"] = work.geometry.distance(pt_work)
            nearest_idx = work["_dist"].idxmin()
            row = tiles.loc[nearest_idx]
            dist_m = float(work.loc[nearest_idx, "_dist"])
            result["canelevation"]["nearest"] = {"tile": row.Tile_name, "project": row.Project,
                                                   "provider": row.Provider, "url": row.URL}
            result["canelevation"]["nearest_dist_m"] = round(dist_m, 1)
            result["verdict"] = "NEARBY" if dist_m <= 1000 else "NO COVERAGE"

    try:
        hits, total = geodiscover_search(bbox=bbox, max_results=25)
        result["geodiscover"] = hits
        result["geodiscover_total"] = total
    except Exception as e:
        result["geodiscover_error"] = str(e)

    return result


def _print_report(res):
    p = res["point"]
    pf = f" (provider={res['provider_filter']} only)" if res["provider_filter"] else " (all providers)"
    print(f"\nAlberta LiDAR search — ({p['lat']}, {p['lon']}){pf}\n")
    ce = res["canelevation"]
    print(f"CanElevation tiles in radius: {ce['tiles_in_radius']}")
    if ce["exact_hit"]:
        h = ce["exact_hit"]
        print(f"  COVERED — tile {h['tile']}  [{h['project']}, submitted by {h['provider']}]")
        print(f"  {h['url']}")
    elif ce["nearest"]:
        n = ce["nearest"]
        print(f"  no exact tile — nearest is {n['tile']} [{n['project']}, {n['provider']}], "
              f"{ce['nearest_dist_m']:.0f} m away")
        print(f"  {n['url']}")
    else:
        print("  no tiles within the search radius at all")
    for prov, projs in ce.get("projects_by_provider", {}).items():
        print(f"  {prov}: {', '.join(projs)}")

    print(f"\nGeoDiscover Alberta catalog: {res.get('geodiscover_total', '?')} total matches in area")
    for h in res.get("geodiscover", [])[:10]:
        print(f"  [{h['kind']:12s}] {h['title']}")
        if h["link"]:
            print(f"               {h['link']}")

    print(f"\nVerdict: {res['verdict']}\n")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--build":
        gdf = build_full_index(refresh=True)
        print(f"{len(gdf)} projects touching Alberta, by provider:")
        print(gdf.Provider.value_counts().to_string())
        print(f"\nwritten to {FULL_INDEX_PATH}")
    else:
        lat, lon = float(sys.argv[1]), float(sys.argv[2])
        rest = sys.argv[3:]
        provider = None
        if "--provider" in rest:
            i = rest.index("--provider")
            provider = rest[i + 1]
            del rest[i:i + 2]
        r = float(rest[0]) if rest else 0.05
        _print_report(query_point(lat, lon, r, provider=provider))
