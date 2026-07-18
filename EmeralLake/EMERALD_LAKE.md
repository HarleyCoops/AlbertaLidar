# EmeralLake — Emerald Lake Lodge terrain & LiDAR coverage audit

Built 2026-07-18 with the AlbertaLidar pipeline tools + Blender MCP (Blender 4.3).
Site: **Emerald Lake Lodge**, Yoho National Park, BC — 51.439930 N, 116.538544 W
(Apple Maps coordinate), UTM 11N (EPSG:2956/2955 grid), on the traditional
territories of the Ktunaxa and Secwépemc Nations.

## The honest headline: there is no public LiDAR at Emerald Lake Lodge

Exhaustively checked on 2026-07-18 (see `coverage_report.json`):

| Source | Result |
|---|---|
| NRCan CanElevation **point clouds** (pipeline/01) | 0 tiles within ±0.8° (~55 km) |
| NRCan **HRDEM** 1 m LiDAR (STAC `hrdem-lidar`) | Project `BC_East_Kootenay_UTM11_2015` extent overlaps on paper; **real coverage polygons stop short of the park** — window reads at the lodge return 100% nodata |
| LidarBC **1:20k DEM** (FeatureServer layer 6) | Nearest tile `082n018` (2015 Kootenay flight): tile edge 26.7 km S, **nearest valid data 35.6 km S** |
| LidarBC **point clouds** (layer 4) | Nearest index tile 62.8 km away |

So the zoomable surface is built from the best available elevation data, labelled
honestly everywhere: **Copernicus DEM GLO-30 (30 m, radar)** + ESRI World Imagery
drape. The nearest real LiDAR tile is included as a context artifact
(`renders/03_nearest_lidar_context.png`) showing exactly what the basin would
look like if Yoho is ever flown. If LidarBC or NRCan ever releases Yoho coverage,
re-run `prepare_emerald_lake.py coverage` — first coverage here is a headline.

## Folder layout

- `coverage_report.json` — the full audit with distances
- `emerald_summary.json` — grid/scene stats
- `data/emerald_cop30_utm11.tif` — 354×395 @ 30 m, UTM11, z 1218–3118 m
- `data/lidarbc_082n018_context_2m.tif` (+ `_mask.npz`) — nearest real LiDAR, 4 km crop
- `imagery/esri_world_utm11.png/json` — 2048×1834 ortho drape (ESRI World Imagery)
- `renders/` — `00` coverage audit · `01` hillshade · `02` LRM · `03` nearest-LiDAR
  context · `04` hypso · `blender_{postcard,cirque,map}.png` (all PNGs carry
  GoogleEarthURL metadata per repo convention)
- `blender/EmeraldLakeLodge_Surface.blend` — **the zoomable surface** (43 MB)
- `blender/{build_scene.py,push_scene.py,mcp_boot.py}` — reproducible scene build
  over the BlenderMCP socket
- `blender/emerald_surface.ply` — 139,830-pt cloud, repo format (xyz+RGB)
- `prepare_emerald_lake.py`, `export_blender_assets.py` — data pipeline

## The Blender scene

- **Terrain**: 139,830-vert mesh from COP30, ESRI imagery UV-draped, Catmull-Clark
  smooth — the zoomable working surface
- **PointCloud_GN**: the same grid as a Geometry-Nodes point splat cloud
  (`pipeline/05` recipe: MeshToPoints, `Col` attribute material, radius ≥ spacing)
  — toggle the collection for the raw-data look
- **Water**: true-shoreline sheet (0.98 km² polygon extracted from the DEM lake
  level, 1295.7 m), emerald emission material
- **Markers**: cyan beam + label at the lodge; amber pins/labels for Emerald Peak,
  Mount Burgess, Wapta Mountain, Michael Peak, The President
- **Rig**: sun (repo convention: energy 4, low NW light), #0d1117 world, three
  cameras — `Postcard` (shoreline angle), `Cirque` (high SW oblique), `Map`
  (north-up orthographic)
- Units are **kilometres**, origin at AOI centre, **vertical exaggeration 1.5×**
  (repo convention; renders are labelled)

Reopen / re-drive: open the .blend in Blender 4.3, or with the MCP server running
(View3D sidebar → BlenderMCP → "Connect to Claude"), re-run stages via
`python blender/push_scene.py all`.

## Caveats

- 30 m radar DEM: individual buildings, the bridge, and shoreline details smaller
  than ~30 m are not resolved; the lodge peninsula clearing is real, cabin-scale
  features are not.
- ESRI imagery is a snow-season capture — colors are muted; the lake's famous
  July turquoise is approximated by the water material, not the photo.
- Peak coordinates other than Emerald Peak (BCGNIS official) are approximate.
- Respect note: no precise coordinates for any sensitive cultural features;
  Ktunaxa/Secwépemc stewardship acknowledgment applies to public reuse.
