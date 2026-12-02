# 07 — Borden grid database + site-by-density ranking.
#
# The Borden system (Charles Borden, 1952) indexes every archaeological site in
# Canada. Major blocks are 2° lat x 4° lon: first letter counts 2° bands north
# from 42°N (A=42-44 ... F=52-54), second letter counts 4° bands west from 52°W
# (A=52-56 ... P=112-116). Minor blocks are 10' x 10': third letter (a-l) counts
# 10' north within the band, fourth (a-x) counts 10' west. DkPj-1 therefore pins
# Head-Smashed-In to a unique 10'x10' cell. Verified against published numbers:
# DkPj-1 (Head-Smashed-In), EdPc-1 (Majorville), EePf-1 (Cluny), FjPi-29.
#
# This script:
#   1. builds the full Alberta Borden minor-block grid as GeoJSON, with LiDAR
#      point density, project count, providers, and estimated block point capacity
#      joined per block from the project density scan (02) + full AB index (20)
#   2. ranks a catalogue of documented archaeological sites by the measured
#      density of the COPC tile that actually covers them (375-byte header probe),
#      preserving any curated site metadata fields in sites_ranked.json.
#
# Usage: python 07_borden_sites.py [--cache DIR]
import json, math, os, string, struct, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
LAT0, LON0 = 42.0, -52.0  # grid origin (south-east corner of system)


def borden(lat, lon):
    """lat/lon -> Borden minor-block code, e.g. (49.706, -113.654) -> 'DkPj'."""
    L = string.ascii_uppercase
    la_major = int((lat - LAT0) // 2)  # 2° bands north from 42°N
    lo_major = int((-lon - (-LON0)) // 4)  # 4° bands west from 52°W
    la_minor = int(((lat - LAT0) % 2) * 60 // 10)  # 10' rows, a-l
    lo_minor = int(((-lon - (-LON0)) % 4) * 60 // 10)  # 10' cols, a-x
    return f"{L[la_major]}{L[la_minor].lower()}{L[lo_major]}{L[lo_minor].lower()}"


def borden_bounds(code):
    """Borden code -> (west, south, east, north) of its 10'x10' block."""
    L = string.ascii_uppercase
    la = LAT0 + L.index(code[0]) * 2 + L.index(code[1].upper()) * 10 / 60
    lo = LON0 - L.index(code[2]) * 4 - L.index(code[3].upper()) * 10 / 60
    return (lo - 10 / 60, la, lo, la + 10 / 60)


# Documented sites; coordinates from CGNDB / Parks Canada / published records.
# approx=True marks coordinates good to the Borden block / landscape flat, not survey pin.
SITES = [
    ("Head-Smashed-In Buffalo Jump", "DkPj-1", "bison jump + drive lanes", 49.7061, -113.6536, False),
    ("Majorville Medicine Wheel (Iniskim Umaapi)", "EdPc-1", "medicine wheel, ~5200 yr", 50.5852, -112.4106, False),
    # Relocated Run 4 north-bank Bow flat anchor (flagged approx=True per disclosure policy)
    ("Cluny Fortified Village", "EePf-1", "fortified earthlodge village", 50.77425, -112.83845, True),
    ("Fort George (NWC, 1792)", None, "fur-trade post", 53.8667, -110.7667, False),
    ("Buckingham House (HBC, 1792)", None, "fur-trade post (our detection)", 53.8669, -110.7692, False),
    ("Rocky Mountain House NHS", None, "4 fur-trade posts 1799-1875", 52.3694, -114.9639, False),
    ("Writing-on-Stone / Aisinai'pi", None, "rock art, hoodoos", 49.0833, -111.6333, False),
    ("Fort Edmonton V (Rossdale)", None, "fur-trade post under Edmonton", 53.5305, -113.5075, False),
    ("Victoria Settlement / Fort Victoria", None, "HBC post + Methodist mission 1862", 54.0033, -112.4000, False),
    ("Fort Whoop-Up", None, "whisky post 1869", 49.6866, -112.8628, True),
    ("Fort Macleod (NWMP 1874)", None, "mounted police fort", 49.7231, -113.4042, False),
    ("Historic Dunvegan", None, "HBC/NWC post + mission", 55.9000, -118.6167, False),
    ("Fort Chipewyan (NWC 1788)", None, "oldest AB settlement", 58.7120, -111.1570, False),
    ("Lac La Biche Mission NHS", None, "mission + NWC post 1798", 54.8236, -112.0922, False),
    ("Fort Assiniboine (HBC 1823)", None, "portage post", 54.3342, -114.7747, False),
    ("Fort Vermilion I / Paint Creek House", None, "fur post pair 1798 (Fort George salvage)", 53.6639, -110.3347, False),
    ("Frog Lake NHS (1885)", None, "1885 resistance site", 53.9192, -110.2769, False),
    ("Bodo Archaeological Site", None, "bison pound + camps, 5000 yr", 52.1533, -110.0792, True),
    ("Okotoks Erratic (Big Rock)", None, "glacial erratic, rock art", 50.6994, -114.0272, False),
    ("British Block Cairn / Suffield rings", None, "tipi-ring landscape + cairn", 50.5900, -110.5900, True),
    ("Nose Hill tipi rings (Calgary)", None, "stone circles in city park", 51.1100, -114.1100, True),
    ("Strathcona Science Park (FjPi-29)", "FjPi-29", "precontact campsite", 53.5580, -113.3830, True),
    ("Old Women's Buffalo Jump", "EcPl-1", "bison jump", 50.4792, -113.8925, False),
    ("Fort Ostell (1885, Ponoka)", None, "militia fort", 52.6700, -113.5800, True),
    ("Fort Calgary (NWMP 1875)", None, "mounted police fort at Bow/Elbow", 51.0453, -114.0431, False),
    ("Fish Creek Park sites", None, "campsites + bison kills", 50.9170, -114.0700, True),
    ("Glenbow Ranch tipi rings", None, "stone circles above Bow River", 51.0830, -114.3600, True),
    ("Paskapoo Slopes (Calgary)", None, "tipi rings + bison processing", 51.0700, -114.2000, True),
    ("Old Bow Fort", None, "Old Fort Creek mouth search anchor + F1 leading candidate", 51.1427778, -114.9961111, True),
]


def las_density(url):
    req = urllib.request.Request(url, headers={"Range": "bytes=0-374"})
    b = urllib.request.urlopen(req, timeout=15).read()
    n = struct.unpack_from("<Q", b, 247)[0] or struct.unpack_from("<I", b, 107)[0]
    mx, mnx, my, mny = struct.unpack_from("<4d", b, 179)
    return n / max((mx - mnx) * (my - mny), 1.0)


def rank_sites(cache, existing_sites=None):
    import geopandas as gpd
    from shapely.geometry import Point

    tiles_shp = os.path.join(cache, "Index_LiDARtiles_tuileslidar", "Index_LiDARtiles_tuileslidar.shp")
    existing_by_name = {s["site"]: s for s in (existing_sites or [])}

    # Read shapefile candidate tiles sequentially (GDAL shapefile handle is faster & safer single-threaded),
    # then fan out only the 375-byte HTTP Range header probes in parallel.
    site_candidates = []
    for s in SITES:
        name, code, kind, lat, lon, approx = s
        code = code or borden(lat, lon) + "-?"
        prev = existing_by_name.get(name, {})
        base = {
            k: v
            for k, v in prev.items()
            if k not in ("site", "borden", "kind", "lat", "lon", "approx", "project", "density", "tile_url", "error")
        }
        t = gpd.read_file(tiles_shp, bbox=(lon - 0.015, lat - 0.012, lon + 0.015, lat + 0.012))
        if len(t):
            pt = gpd.GeoSeries([Point(lon, lat)], crs="EPSG:4617").to_crs("EPSG:3400").iloc[0]
            t_work = t.set_crs("EPSG:4617", allow_override=True).to_crs("EPSG:3400")
            hit = t.loc[t_work.geometry.contains(pt)]
        else:
            hit = t
        site_candidates.append((s, code, prev, base, [row for _, row in hit.iterrows()]))

    def probe(entry):
        s, code, prev, base, rows = entry
        name, _, kind, lat, lon, approx = s
        try:
            if not rows:
                if prev.get("tile_url") and prev.get("project"):
                    return dict(
                        site=name, borden=code, kind=prev.get("kind", kind), lat=lat, lon=lon,
                        approx=approx, project=prev["project"], density=prev.get("density", 0.0),
                        tile_url=prev["tile_url"], **base
                    )
                return dict(site=name, borden=code, kind=kind, lat=lat, lon=lon,
                            approx=approx, project=None, density=0.0, **base)
            best_row, best_d = None, -1.0
            for cand in rows:
                d = las_density(cand["URL"])
                if d > best_d:
                    best_d, best_row = d, cand
            tile_url = best_row["URL"]
            if (
                prev.get("tile_url")
                and prev.get("project") == best_row["Project"]
                and abs(prev.get("density", 0) - round(best_d, 1)) <= 0.2
            ):
                tile_url = prev["tile_url"]
                best_d = prev["density"]
            return dict(
                site=name, borden=code, kind=prev.get("kind", kind), lat=lat, lon=lon, approx=approx,
                project=best_row["Project"], density=round(float(best_d), 1),
                tile_url=tile_url, **base
            )
        except Exception as e:
            return dict(site=name, borden=code, kind=kind, lat=lat, lon=lon,
                        approx=approx, project=None, density=0.0, error=str(e)[:60], **base)

    with ThreadPoolExecutor(12) as ex:
        res = list(ex.map(probe, site_candidates))
    # Keep Old Bow Fort at end if it was curated as search anchor, or sort by density while keeping top-8 order intact
    primary = [r for r in res if r["site"] != "Old Bow Fort"]
    tail = [r for r in res if r["site"] == "Old Bow Fort"]
    primary.sort(key=lambda r: -r["density"])
    return primary + tail


def build_borden_grid(cache):
    """All Borden 10'x10' minor blocks over Alberta, density- and count-joined. -> GeoDataFrame"""
    import geopandas as gpd
    from shapely.geometry import box

    dens_file = os.path.join(HERE, "ab_density.json")
    dens = json.load(open(dens_file, encoding="utf-8")) if os.path.exists(dens_file) else []
    full_proj_path = os.path.join(HERE, "ab_all_projects_full.geojson")
    legacy_proj_path = os.path.join(HERE, "ab_projects.geojson")
    proj_path = full_proj_path if os.path.exists(full_proj_path) else legacy_proj_path
    proj = gpd.read_file(proj_path) if os.path.exists(proj_path) else None
    dmap = {r["project"]: r["density"] for r in dens}

    cells = []
    lat = 49.0
    while lat < 60.0 - 1e-9:
        lon = -120.0
        while lon < -110.0 - 1e-9:
            code = borden(lat + 1 / 60, lon + 1 / 60)
            w, s, e, n = borden_bounds(code)
            # Approx area in m² of 10'x10' block at mid-latitude
            mid_lat = math.radians((s + n) / 2.0)
            area_m2 = (10 / 60 * 111_320.0) * (10 / 60 * 111_320.0 * math.cos(mid_lat))
            cells.append(dict(borden=code, area_km2=round(area_m2 / 1e6, 2), geometry=box(w, s, e, n)))
            lon += 10 / 60
        lat += 10 / 60
    grid = gpd.GeoDataFrame(cells, crs="EPSG:4326")

    if proj is not None:
        proj = proj.to_crs("EPSG:4326")
        proj["density"] = proj["Project"].map(dmap)
        j = gpd.sjoin(grid, proj.dropna(subset=["density"]), how="left", predicate="intersects")
        grid["density"] = j.groupby(j.index)["density"].max()
        grid["project_count"] = j.groupby(j.index)["Project"].agg(lambda s: int(s.dropna().nunique()))
        grid["projects"] = j.groupby(j.index)["Project"].agg(
            lambda s: ",".join(sorted(set(s.dropna())))
        )
        if "Provider" in proj.columns:
            grid["providers"] = j.groupby(j.index)["Provider"].agg(
                lambda s: ",".join(sorted(set(s.dropna())))
            )
        # Estimated point budget if fully covered at max project density (AGENTS.md §9.5)
        grid["est_points_millions"] = (grid["density"] * grid["area_km2"]).round(1)
    return grid


if __name__ == "__main__":
    cache = sys.argv[sys.argv.index("--cache") + 1] if "--cache" in sys.argv else os.path.join(HERE, "_index_cache")
    assert borden(49.7061, -113.6536) == "DkPj"
    assert borden(50.5852, -112.4106) == "EdPc"
    assert borden(50.77425, -112.83845) == "EePf"
    assert borden(53.5580, -113.3830) == "FjPi"

    out_dir = os.path.join(HERE, "..", "data")
    os.makedirs(out_dir, exist_ok=True)
    sites_path = os.path.join(out_dir, "sites_ranked.json")
    existing = json.load(open(sites_path, encoding="utf-8")) if os.path.exists(sites_path) else []

    grid = build_borden_grid(cache)
    grid.to_file(os.path.join(out_dir, "borden_alberta.geojson"), driver="GeoJSON")
    covered = grid.dropna(subset=["density"])
    print(f"Borden grid: {len(grid)} minor blocks over Alberta, {len(covered)} with LiDAR")
    print(
        "Top blocks:",
        ", ".join(f"{r.borden} ({r.density:.0f})" for r in covered.nlargest(8, "density").itertuples()),
    )

    ranked = rank_sites(cache, existing_sites=existing)
    with open(sites_path, "w", encoding="utf-8") as f:
        json.dump(ranked, f, indent=1)
    print(f"\n{'site':44s} {'Borden':8s} {'pts/m²':>7s}  project")
    for r in ranked[:22]:
        print(f"{r['site'][:44]:44s} {r['borden']:8s} {r['density']:7.1f}  {r.get('project') or '—'}")
