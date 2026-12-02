# AGENTS.md — operating manual for AI agents working in this repository

You are working in **AlbertaLidar**: a LiDAR archaeology pipeline that pulls free NRCan
CanElevation point clouds, finds cultural features in the ground, ranks Alberta's documented
sites by data quality, and renders everything for humans (README, GitHub Pages essay, Blender).
This file tells you what exists, what has been *verified to work*, the data schemas, and the
playbooks for finding new patterns. Read this before touching anything.

---

## 1. The one-paragraph mental model

Colonial fur-trade posts left **rectilinear** scars (palisade lines, cellar pits in rows);
Indigenous sites left **curvilinear** ones (tipi rings, drive lanes, medicine wheels). Both
survive as 10–30 cm topographic anomalies. Free COPC LAZ point clouds (16–107 pts/m² in the
best areas) resolve them. The pipeline's proven recipe: *ground returns → fine DTM → local
relief model (band-pass) → multidirectional hillshade → detect/inspect*. Fort George's cellars
were confirmed this way; Buckingham House was **located** this way (pit-cluster detection,
validated against the excavation plan); Old Women's Buffalo Jump shows the curvilinear
counterpart.

---

## 2. Repository map (what to trust)

| Path | What it is | Status |
|------|------------|--------|
| `pipeline/01_find_coverage.py` | lat/lon → every COPC tile URL covering it (NRCan indexes, `--refresh` tracks S3 ETag/Last-Modified) | verified |
| `pipeline/02_density_scan.py` | ranks every LiDAR project by density via 375-byte HTTP range reads | verified, 114 AB projects |
| `pipeline/03_extract_slice.py` | download tile → crop UTM box → `slice.npz` + colored PLY | verified |
| `pipeline/04_stage_visuals.py` | the six-stage renders (splats, DTM, LRM, obliques) | verified |
| `pipeline/05_blender_import.py` | PLY → Geometry Nodes point cloud, lit + framed scene | written for Blender 3.6+/4.x |
| `pipeline/06_disturbance_detector.py` | multi-shape LRM detector: cellar pits (circularity/rectangularity), compounds, and annulus rings | **field-validated at Buckingham House** |
| `pipeline/07_borden_sites.py` | Borden-grid database (density + project/point counts) + per-site density ranking | verified against 4 published Borden numbers |
| `pipeline/08_earth_links.py` | stamps Google Earth URLs into PNG metadata + emits clickable captions | verified |
| `pipeline/20_ab_gov_lidar_index.py` | global point-query: polygon-correct coverage + provider labels + live GeoDiscover Alberta cross-check | verified |
| `pipeline/22_universal_explorer.py` | **universal 3-tier explorer** for ANY lat/lon or GeoJSON AOI: HTTP Range COPC octree streaming → HRDEM 1m COG → MRDEM-30 bare-earth fallback, Cesium globe drapes, Web 3D mesh/points, PLY & GeoTIFF | verified |
| `pipeline/23_ghost_application_audit.py` | Ghost Application (`148.45 km²` envelope) LiDAR gap audit (nearest COPC 3.94 km E) + 4-silo multi-scale terrain/LiDAR suite | verified 2026-11-28 |
| `server/` (`app.py`, `core.py`, `mcp_server.py`) | FastAPI v2.0 + MCP v2 server (`/v1/audit`, `/v1/explore`, `/v1/geocode`, `/v1/projects-geojson`, `/v1/presets`, `/v1/silos`) | verified |
| `pipeline/ab_density.json` | density sample per project (project, provider, density, vintage, tile count, centroid) | data (114 projects) |
| `pipeline/ab_projects.geojson` | project footprints intersecting Alberta (synced with full index, feeds 07) | data |
| `pipeline/ab_all_projects_full.geojson` | all 114 projects touching Alberta (incl. `Jasper_2024`/`Jasper_2025`), live-queried | data |
| `data/sites_ranked.json` | 29 documented sites with Borden code, density, covering tile URL | data |
| `data/borden_alberta.geojson` | 3,960 Borden minor blocks over AB, density & count-joined (1,270 covered) | data |
| `data/*.ply`, `data/slice_metadata.npz` | Blender-ready clouds for the forts slice | data |
| `docs/images/` | every visual in the README; located PNGs carry GoogleEarthURL metadata | outputs |
| `detector/` | earlier raster-DTM detector (run #1, Rocky Mountain House) — honest negative | legacy, keep |
| `docs/` (jsx, index.html) | GitHub Pages field essay (React+Babel, no build step) | live site |
| `index.html` (root) | dev landing page: findings gallery, sortable top-20, Cesium explorer mount | verified |
| `EmeralLake/` | Emerald Lake Lodge (Yoho, BC): LiDAR coverage audit (gap — nearest valid LiDAR 35.6 km), COP30+ESRI zoomable Blender surface via BlenderMCP socket | verified 2026-07-18 |
| `App.tsx`, `components/`, `services/` | full interactive 3D CesiumJS LiDAR Explorer & Renderer (any lat/lon or GeoJSON AOI, 114-project footprints, live LRM globe drapes, inline 3D point/surface orbit) | verified |

**Do not** re-derive any of this from scratch — extend it.

## 3. Environment facts (hard-won, believe them)

- Python deps: `laspy[lazrs] geopandas pyogrio shapely scipy matplotlib pillow pyproj`,
  plus `rasterio scikit-image requests` for `detector/` and pipeline scripts 10, 13, 14, 15.
  (pip needs `--break-system-packages` in some sandboxes).
- The NRCan tile index shapefile is ~730 MB unzipped; **always read with a `bbox=` filter**.
- Tile URLs follow `.../pointclouds_nuagespoints/{PROVIDER}/{Project}/{Tile}.copc.laz`;
  1-km tiles are 20–150 MB. A 375-byte range request gets the full LAS 1.4 header:
  point count `<Q` at offset 247 (fallback `<I` at 107), bbox `<6d` at offset 179.
- CRS: NAD83(CSRS) UTM (EPSG:2956 for zone 12N), heights CGVD2013. Geographic lookups:
  EPSG:4617. Site geocoding: `https://geogratis.gc.ca/services/geoname/en/geonames.json?q=...&province=48`.
- Classification in AB flights: 1=unclassified/veg, 2=ground, 7/18=noise (drop them).
  Ground fraction is typically 40–80%.
- Windows gotcha: a file named `nul` in the repo once destroyed git pulls (reserved device
  name). It is gitignored. Never create files named `nul`, `con`, `aux`, `prn`.
- Long shell calls time out at ~45 s: download big tiles with `curl -C -` resume loops;
  render heavy visuals in separate calls.

## 4. Data schemas

`slice.npz` (from 03): `xyz` float32 N×3 **local metres** (origin subtracted), `cls` uint8,
`inten` float32, `origin` = [easting0, northing0] (EPSG:2956), so UTM = xyz + origin.

`sites_ranked.json` entry:
```json
{"site": "...", "borden": "EcPl-1", "kind": "...", "lat": 50.4792, "lon": -113.8925,
 "approx": false, "project": "Highwood_UTM12_2015", "density": 5.1, "tile_url": "https://..."}
```

`borden_alberta.geojson`: one polygon per 10′×10′ minor block; properties `borden`,
`density` (max sampled pts/m² of intersecting projects, null if uncovered), `projects`.

Borden math (verified DkPj-1, EdPc-1, EePf-1, FjPi-29): majors 2° lat × 4° lon from
(42°N, 52°W); minors 10′×10′; letters A.. north / west. Use `borden()` / `borden_bounds()`
from `07_borden_sites.py` — don't re-implement.

## 5. The proven method (use these parameters first)

1. **DTM**: ground-only points, grid at 0.15 m (dense data ≥15 pts/m²) or 0.5–1 m (sparse),
   z-max per cell, nearest-fill gaps (`distance_transform_edt`), then light gaussian.
2. **LRM** (the workhorse): `gaussian(dem, fine) - gaussian(dem, coarse)` with coarse ≈ 6–20 m.
   Cellars/palisades pop at coarse=6–8 m; valley slope vanishes. Clip display to ±0.2–0.4 m.
3. **Hillshade**: multidirectional (mean of az 225/270/315/360), alt 40–45°, VE 2–3.
4. **Pit detection** (06): threshold LRM < −0.12 m, keep 0.8–40 m² blobs, aspect < 6,
   cluster survivors; a *row* of pits inside a 30–60 m box is the fur-trade signature.
5. **Point splatting** (04): depth-sorted painter's algorithm; **splat kernel must exceed
   point spacing / pixel size** or the render goes dark — pad=1 at pres≈0.1 m for 20 pts/m².
6. **Color rule that works**: per-point color = colormap(LRM at point) × hillshade at point.
   Absolute elevation ramps hide archaeology on slopes.

## 6. Pattern-finding playbooks

### A. "Scan a known site" (repeat of runs 1–3)
`01` with the site lat/lon → pick newest/densest project tile → `03` with a 500–700 m UTM box
→ `04` → eyeball stage-4; then `06` for pits. Compare against historical plans (Elk Point
Historical Society, HERMIS, Parks Canada DFHD) *after* detection, to keep yourself honest.

### B. "Hunt new candidates in the best data"
The top of `data/sites_ranked.json` tells you where signal is cheapest:
Calgary West 2020 covers Paskapoo Slopes (106.6 pts/m²), Fort Calgary (100.5), Fish Creek
(61.9), Nose Hill (60.9). At 100 pts/m², a 30 cm cobble of a tipi ring subtends ~9 returns —
ring detection becomes feasible. Extend `06` with a circularity scorer (Hough or
annulus-correlation on the LRM) before scanning; pits alone under-detect rings.

### C. "Rank a new region"
`02` with a bbox → `07` after adding sites to `SITES` → the Borden GeoJSON gives you the
join surface for *any* per-block statistic (add columns rather than new files).

### D. "Temporal diff"
Some blocks have 2 vintages (e.g. Rocky_Mountain_House_2017 + RockyMountainHouse_UTM11_2020).
Extract the same UTM box from both, difference the DTMs — erosion, disturbance, and
excavation backfill show as coherent signed patches. Nobody has done this yet in this repo.

### E. "Gap watch"
Zero-coverage anchors (Head-Smashed-In, Writing-on-Stone, Suffield rings, Victoria
Settlement, Lac La Biche, Bodo, Frog Lake NHS, Fort Assiniboine): re-run `01` on them when
NRCan refreshes the index — first coverage of DkPj-1 is a headline the moment it lands.

## 7. Presentation contracts

- Every located PNG gets a Google Earth URL: run `08` after adding images to its REGISTRY.
  URL pattern: `https://earth.google.com/web/@{lat},{lon},{eye}a,{1.6*eye}d,35y,0h,0t,0r`.
- README images live in `docs/images/`, dark-theme (#0d1117 background), annotated in
  cyan (#00e5ff) for sites and amber (#ffd166) for interpretation. Keep that language.
- Findings go in three places, same facts: `README.md` (verbose), root `index.html`
  (gallery + table), `docs/` essay (only if asked — it's the owner's voice).
- Always caption with the caveat level: *confirmed* (Fort George), *candidate* (Buckingham),
  *context* (OWBJ terrain). Never promote a candidate to confirmed without a documented plan
  or excavation record to compare against.
- Respect note: no precise coordinates for unpublished stone features; Treaty 6/7/8
  stewardship acknowledgment stays in every public-facing document.

## 8. App conventions (the TypeScript half)

Vite + React ES modules, 2-space indent, semicolons, `PascalCase` components /
`camelCase` functions. Service logic in `services/`, UI in `components/`. Root `index.html`
must keep `<div id="root">` + `<script type="module" src="/index.tsx">` or the Cesium finder
dies. Secrets in `.env.local` (`CESIUM_ION_TOKEN`, `GEMINI_API_KEY` legacy). No JS tests;
Python tests live in `tests/` (`python -m unittest discover -s tests -t .`). `npm run dev` on :3001. Conventional commits (`feat:`, `fix:`, `docs:`).

## 9. Known open threads (good first moves for a fresh agent)

1. Circularity/rectangularity scoring in `06` (shapes, not just pits) → then Paskapoo/Nose Hill scan.
2. 2017 vs 2020 Rocky Mountain House temporal diff (playbook D).
3. Wire `data/forts_slice_4M.ply` into the `Blender/` flythrough rig (camera path exists,
   placeholder plane doesn't).
4. NAPL 1940s air-photo overlay to filter modern provenance on any new candidate.
5. Add per-block point *counts* (not just density) to the Borden GeoJSON so block-level
   completeness can be quantified.
6. Yoho gap watch: Emerald Lake Lodge has zero public LiDAR (CanElevation, HRDEM real
   coverage, LidarBC DEM + point clouds all confirmed 2026-07-18). LidarBC discovery is
   the ArcGIS `LiDAR_BC_S3_Public` FeatureServer (layer 6 = DEM 1:20k, 4 = point clouds);
   HRDEM discovery is the datacube STAC (`hrdem-lidar`). Re-check on index refreshes.

## Imported Claude Cowork project instructions
