# AlbertaLidar — Reading Culture in the Ground

> A worldview leaves a footprint. This project tries to see it from the air.

**🌐 Live essay:** [harleycoops.github.io/AlbertaLidar](https://harleycoops.github.io/AlbertaLidar/) — scrollable field essay with the thesis, the anchor sites, the pipeline diagram, and the first-run findings rendered against real NRCan LiDAR.

<div align="center">
<a href="https://earth.google.com/web/@53.866700,-110.766700,600a,960d,35y,0h,0t,0r">
<img src="docs/images/stage6_fortgeorge_closeup.png" alt="Fort George cellar depressions resolved in raw LiDAR points" width="920"/>
</a>

*Fort George (North West Company, 1792–1800) resolved in 334,197 raw ground returns from the
October 2024 Frog Lake flight. The dark pits are cellar depressions of the excavated fur-trade
post. Not a photograph, not a raster — the point cloud itself, lit and colored by local relief.
[🌍 Open this location in Google Earth](https://earth.google.com/web/@53.866700,-110.766700,600a,960d,35y,0h,0t,0r)*
</div>

---

## The thesis

Two ways of being in the land sat side-by-side on the Alberta plains for more than two centuries, and they left two different kinds of marks.

The Hudson's Bay Company arrived with a worldview built on enclosure. Forts were squares. Palisades met at right angles. Bastions pointed to the cardinal directions. A clerk in London could read a fur post's footprint the same way he read a ledger. That geometry was the company's culture made physical — and once you cut a square corner into the prairie, the ground remembers. Centuries later, after the timber rotted and the cellars caved in, the rectangle is still there, a faint scar a few centimetres deep.

Niitsitapi (Blackfoot), Nehiyawak (Cree), Tsuut'ina, and Stoney peoples were building too, but to a different rule. Tipi rings followed wind and drainage, not a grid. Bison drive lanes curved across kilometres of coulee to deliver a herd to the one cliff edge that would do the work. Medicine wheels radiated. The geometry was circular, adaptive, conversational with the landform — and it also remembers, in the form of low cobble rings, cairn lines, and worn paths that a contour map misses but a LiDAR hillshade catches.

This repository is a tool for testing that idea. Pull free, sub-metre Canadian LiDAR. Look at a known site. Ask whether the cultural signature really is legible in the dirt. Then render it so anyone — not just an archaeologist — can see what the ground is saying.

---

## Field result: two fur-trade forts, read from the air

In 1792 the North West Company built **Fort George** on the north bank of the North
Saskatchewan near present-day Elk Point; the Hudson's Bay Company answered within weeks with
**Buckingham House** a few hundred yards upstream. *"A gully and a few hundred yards separated
them."* Peter Fidler wintered here. David Thompson found Fort George dilapidated by 1799. Both
were gone by 1800.

The October 2024 Frog Lake acquisition — among the newest and densest flights in the NRCan
CanElevation catalogue — passed directly over the Provincial Historic Site. The forts were
excavated in the 1960s–70s, so their footprints are documented: a test with a known answer.
The thesis says the enclosure geometry should still be legible. It is.

### The six stages, raw points to fort

**Stage 1 — the raw cloud.** 6.77 million returns over a 600 × 500 m slice, 22.6 pts/m²,
colored by elevation × intensity. The river bluff falls away 68 m; interpretive trails thread
the aspen parkland.

<img src="docs/images/stage1_raw_cloud.png" alt="Raw point cloud, top-down" width="920"/>

**Stage 2 — classification.** Copper = ground returns (44%), green = canopy. The flight ships
pre-classified; noise classes are dropped at extraction.

<img src="docs/images/stage2_classified.png" alt="Classified cloud" width="920"/>

**Stage 3 — the forest disappears.** Ground returns only — 2.97 million points. LiDAR pulses
slip between leaves, and suddenly you are looking at bare 1792 earth.

<img src="docs/images/stage3_ground_only.png" alt="Ground returns only" width="920"/>

**Stage 4 — the forts appear.** A 0.4 m bare-earth DTM lit from four compass directions,
fused with a **local relief model** (the DEM minus its own 20 m blur — a topographic band-pass
that erases the valley slope and keeps human-scale bumps). Both fort footprints, the dividing
ravine of the historical record, and Fort George's cellar depressions are unmistakable.

<img src="docs/images/stage4_dtm_annotated.png" alt="Annotated DTM with fort footprints" width="920"/>

**Stage 5 — the scene, staged.** The full slice as an oblique point splat — the exact scene
`pipeline/05_blender_import.py` builds inside Blender for interactive orbiting.

<img src="docs/images/stage5_oblique_scene.png" alt="Oblique staged scene" width="920"/>

**Stage 6 — Fort George, point by point.** The image at the top of this README: 190 × 170 m of
raw ground returns, colored by local relief, lit by multidirectional hillshade, 2.5× vertical
exaggeration. Palisade platform, cellar pits, interpretive trail — resolved from an airplane.

### Finding Buckingham House by soil disturbance alone

Fort George announces itself. Buckingham House we had to *hunt* — with the disturbance
detector (`pipeline/06_disturbance_detector.py`): fine DTM → local relief model → threshold
depressions ≥ 12 cm → keep cellar-scale, non-linear pits → cluster. Sixty-four candidate pits
on the west terrace; the six deepest cluster in a single 30 × 25 m box at
**UTM 12N E515434–460 N5968470–498** — west of the gully, 280 m from Fort George, exactly the
bearing and distance of the historical record.

<img src="docs/images/buckingham_detection.png" alt="Buckingham House disturbance detection" width="920"/>

The Elk Point Historical Society's excavation plan gives the ground truth: a ~35 m main
compound with the Big House and provision shed along its north range — matching the detected
pit row. The oblique point splat even resolves two *dashed* parallel lines: individual post
markers of the site's modern palisade ground-marking.

<a href="https://earth.google.com/web/@53.866900,-110.769200,600a,960d,35y,0h,0t,0r">
<img src="docs/images/buckingham_plan_vs_lidar.png" alt="Excavation plan vs LiDAR" width="920"/>
</a>

<img src="docs/images/buckingham_closeup.png" alt="Buckingham House oblique point cloud" width="920"/>

*[🌍 Open Buckingham House in Google Earth](https://earth.google.com/web/@53.866900,-110.769200,600a,960d,35y,0h,0t,0r)*

*Honest caveat: Fort George is unambiguous; Buckingham House is a strong candidate fix, not a
survey-grade georeference — the pit cluster sits near a drainage head and some detections may
be erosional. The case rests on the pattern: compound scale + bearing + pit row + marker lines.*

### Run 3 — Old Women's Buffalo Jump: the curvilinear signature

The thesis needs both geometries. Old Women's Buffalo Jump (EcPl-1, near Cayley) is the
counterpoint to the forts: a kill site used for millennia, where the "architecture" is the
landform itself. The Highwood 2015 flight covers it at 5.1 pts/m² — coarse next to Frog Lake,
but drive-lane and coulee-scale features are landscape-sized. Two 1-km tiles, merged, 10.2M
points, 60 m of relief:

<a href="https://earth.google.com/web/@50.479200,-113.892500,1500a,2400d,35y,0h,0t,0r">
<img src="docs/images/owbj_dtm_annotated.png" alt="Old Women's Buffalo Jump annotated DTM" width="920"/>
</a>

*The scalloped south rim of Squaw Coulee, the kill/processing terrace at its base, the spring
creek, and the open gathering prairie above — no right angles anywhere.
[🌍 Open in Google Earth](https://earth.google.com/web/@50.479200,-113.892500,1500a,2400d,35y,0h,0t,0r)*

<img src="docs/images/owbj_oblique.png" alt="Old Women's Buffalo Jump oblique point cloud" width="920"/>

*The coulee as a point cloud — 1.9M returns, ground colored by local relief. The escarpment the
herds came over, read from the air.*

> Every located image above is clickable — it flies to the exact spot in Google Earth. The same
> URL is embedded in each PNG's metadata by `pipeline/08_earth_links.py`, so the files carry
> their own georeference wherever they travel.

---

## Franklin expedition search silo: King William Island

The same coverage-first method also works as a negative result. I added a Franklin / King
William Island silo for public search anchors along the west and south coasts of King William
Island: Victory Point, Erebus Bay, Terror Bay, Wilmot and Crampton Bay, Cape Felix, and Cape
John Herschel. The live NRCan CanElevation point-cloud service returns **zero public airborne
LiDAR COPC tiles** at those public coordinates.

What *is* public is HRDEM's 2 m ArcticDEM DSM coverage. That is not LiDAR and it is not a
bare-earth DTM, so the images below are treated as **search artifacts**, not detections or
archaeological confirmations. The point is to build the evidence silo honestly: where the
public LiDAR ends, which public elevation product can still support terrain context, and which
coordinates are only coarse public place anchors.

<a href="https://earth.google.com/web/@69.666667,-98.300000,9000a,14400d,35y,0h,0t,0r">
<img src="docs/images/franklin_kwi_hero.png" alt="Franklin expedition King William Island search artifacts from public elevation coverage" width="920"/>
</a>

*Franklin / King William Island artifact hero: Victory Point rendered from HRDEM ArcticDEM DSM
where live raster access succeeded, plus coverage/coordinate artifacts for Erebus Bay, Terror
Bay, and Wilmot and Crampton Bay where the federal service advertises DSM tiles but the direct
GeoTIFF request returned HTTP 403 during this build. All six public lead points have zero
CanElevation point-cloud tiles in the live query.*

<img src="docs/images/franklin_kwi_coverage_map.png" alt="King William Island Franklin lead coverage map" width="760"/>

The machine-readable silo lives in [`data/franklin_kwi_sites.json`](data/franklin_kwi_sites.json).
It records the public coordinate source, caveat level, Google Earth URL, CanElevation
point-cloud query result, and HRDEM ArcticDEM DSM tile/project returned for each lead. The
repeatable builder is [`pipeline/10_franklin_kwi_silo.py`](pipeline/10_franklin_kwi_silo.py):

```bash
python pipeline/10_franklin_kwi_silo.py
python pipeline/10_franklin_kwi_silo.py --reuse-manifest
```

| Lead | Public coordinate basis | CanElevation LiDAR | Public elevation fallback |
|------|--------------------------|-------------------:|---------------------------|
| Victory Point / Victory Point Note area | CGNDB cape coordinate; public note-location narrative | 0 tiles | HRDEM ArcticDEM DSM 27_23 |
| Erebus Bay boat-place landscape | CGNDB bay coordinate; individual site coordinates withheld | 0 tiles | HRDEM ArcticDEM DSM 27_22 |
| Terror Bay / HMS Terror protected area | CGNDB bay coordinate; protected wreck-area context | 0 tiles | HRDEM ArcticDEM DSM 27_22 |
| Wilmot and Crampton Bay / HMS Erebus protected area | CGNDB bay coordinate; protected wreck-area context | 0 tiles | HRDEM ArcticDEM DSM 26_21 |
| Cape Felix northern search coast | CGNDB cape coordinate | 0 tiles | HRDEM ArcticDEM DSM 27_23 |
| Cape John Herschel southern route coast | CGNDB cape coordinate | 0 tiles | HRDEM ArcticDEM DSM 26_22 |

Close-up artifacts:
[Victory Point](docs/images/franklin_victory_point_closeup.png),
[Erebus Bay](docs/images/franklin_erebus_bay_closeup.png),
[Terror Bay](docs/images/franklin_terror_bay_closeup.png),
[Wilmot and Crampton Bay](docs/images/franklin_wilmot_crampton_bay_closeup.png),
[Cape Felix](docs/images/franklin_cape_felix_closeup.png), and
[Cape John Herschel](docs/images/franklin_cape_john_herschel_closeup.png).

The next useful move is not a detector run. It is a coverage watch and source upgrade: rerun
`10_franklin_kwi_silo.py` when CanElevation refreshes, and replace the coarse public place
anchors only with published, citable Franklin archaeological coordinates where disclosure is
appropriate.

---

## Where the data is best

Before choosing targets, the pipeline answers a prior question: *where does Alberta actually
have dense point clouds?* `pipeline/02_density_scan.py` reads one 375-byte LAS header per
LiDAR project via HTTP range requests — no tile downloads — and computes density as point
count over tile footprint. 104 projects sampled:

<div align="center">
<img src="docs/images/alberta_density_map.png" alt="Alberta LiDAR density map" width="720"/>
</div>

| Rank | Project | Density | Vintage |
|------|---------|---------|---------|
| 1 | **Calgary West** | **80–107 pts/m²** | 2020 |
| 2 | Athabasca | 48.7 pts/m² | 2018 |
| 3 | North Fort McMurray | 37.1 pts/m² | 2022 |
| 4 | South Fort McMurray | 32.6 pts/m² | 2022 |
| 5 | Lethbridge | 30.7 pts/m² | 2019 |
| … | Frog Lake *(the forts)* | 16–23 pts/m² | **Oct 2024** |

Full ranking lives in [`pipeline/ab_density.json`](pipeline/ab_density.json); rerun any time —
coverage grows every year.

---

## The Borden grid database

Every archaeological site in Canada carries a **Borden number** (Charles Borden, 1952) —
`DkPj-1` is Head-Smashed-In. The code *is* a coordinate: major blocks of 2° latitude × 4°
longitude (first letter counts north from 42°N, second west from 52°W), minor blocks of
10′ × 10′ inside them. Four letters pin any site to one cell of a national grid.

`pipeline/07_borden_sites.py` builds that grid as a database: **4,020 minor blocks over
Alberta, 1,175 of them carrying LiDAR**, each joined to the projects that cover it and the
best sampled density ([`data/borden_alberta.geojson`](data/borden_alberta.geojson)). The
encoder is verified against published designations — DkPj-1 (Head-Smashed-In), EdPc-1
(Majorville), EePf-1 (Cluny), FjPi-29 (Strathcona) all reproduce.

<div align="center">
<img src="docs/images/borden_grid_map.png" alt="Borden grid over Alberta with density and top-20 sites" width="720"/>
</div>

### Twenty documented sites, ranked by the data that covers them

The same script probes the COPC tile that actually contains each documented site — measured
density at the site itself, not a project average ([`data/sites_ranked.json`](data/sites_ranked.json)):

| # | Site | Borden | pts/m² | Project (vintage) |
|---|------|--------|-------:|-------------------|
| 1 | Paskapoo Slopes tipi rings, Calgary | EgPn | **106.6** | Calgary West (2020) |
| 2 | Fort Calgary (NWMP 1875) | EgPm | **100.5** | Calgary West (2020) |
| 3 | Fish Creek Park campsites & kills | EfPm | 61.9 | Calgary West (2020) |
| 4 | Nose Hill tipi rings | EgPm | 60.9 | Calgary West (2020) |
| 5 | Fort Whoop-Up (1869) | DkPf | 30.5 | Lethbridge (2019) |
| 6 | Fort Macleod (NWMP 1874) | DkPi | 22.8 | Fort MacLeod (2018) |
| 7 | **Fort George (NWC 1792)** | FlOq | 21.2 | Frog Lake (2024) |
| 8 | **Buckingham House (HBC 1792)** | FlOq | 21.2 | Frog Lake (2024) |
| 9 | Glenbow Ranch tipi rings | EgPo | 17.4 | Calgary West (2020) |
| 10 | Fort Ostell (1885) | FePj | 15.9 | Ponoka (2023) |
| 11 | Fort Vermilion I / Paint Creek House (1798) | FjOo | 13.7 | Lloydminster (2021) |
| 12 | Rocky Mountain House NHS | FcPr | 13.1 | RMH dedicated flight (2020) |
| 13 | Fort Edmonton V (Rossdale) | FjPj | 12.8 | Edmonton (2018) |
| 14 | Cluny Fortified Village | EePf-1 | 11.8 | Siksika First Nation (2017) |
| 15 | Strathcona Science Park | FjPi-29 | 10.4 | Edmonton (2018) |
| 16 | Majorville Medicine Wheel (Iniskim Umaapi) | EdPc-1 | 8.4 | Siksika First Nation (2017) |
| 17 | Historic Dunvegan | GlQp | 6.0 | Blueberry (2015) |
| 18 | Old Women's Buffalo Jump | EcPl-1 | 5.1 | Highwood (2015) |
| 19 | Okotoks Erratic (Big Rock) | EePm | 4.7 | Elbow River (2015) |
| 20 | Fort Chipewyan (NWC 1788) | IeOs | 1.4 | Fort Chipewyan (2020) |

Two headlines fall out of this table. First, **the best-instrumented archaeology in Alberta is
inside Calgary** — Paskapoo Slopes and Fort Calgary sit under 100+ pts/m² urban lidar, five
times the density that resolved Fort George's cellars. Second, the **gap list**: Head-Smashed-In,
Writing-on-Stone, Victoria Settlement, Lac La Biche Mission, Frog Lake NHS, Bodo, the Suffield
tipi-ring landscape, and Fort Assiniboine currently have **no CanElevation point cloud at all** —
the thesis's key Indigenous-geometry anchors are exactly where the open data runs out. That
asymmetry is itself a finding.

---

## What the repo does today

Three legs: a browser app for *finding* LiDAR, a Python pipeline for *processing* point
clouds, and a Blender stack for *rendering*.

```mermaid
graph LR
    A[Click the 3D globe] --> B[NRCan REST: HRDEM tiles]
    A2[lat/lon] --> C[01: COPC tile URLs]
    C --> D[02: density scan] --> E[03: slice + PLY]
    E --> F[04: stage visuals]
    E --> G[06: disturbance detector]
    C --> H[07: Borden database + site ranking]
    E --> I[05: Blender scene -> orbit/flythrough]
```

### The finder (Vite + React + Cesium)

Open the app, click a point on the 3D globe. It queries NRCan's ESRI REST coverage layers
(even and odd UTM zones in parallel, deduped) and returns every high-resolution tile with
direct download links — DTM, DSM, hillshade, slope, aspect.

- `App.tsx` — layout + state orchestration
- `services/lidarService.ts` — NRCan ESRI REST queries (the only data source needed; no AI)
- `components/CesiumMap.tsx` — CesiumJS globe, click capture, markers
- `components/ResultsPanel.tsx` — tile cards with download buttons

### The point-cloud pipeline (Python)

```bash
pip install laspy[lazrs] geopandas pyogrio shapely scipy matplotlib pillow pyproj

cd pipeline
python 01_find_coverage.py 53.8667 -110.7667   # every COPC tile covering a lat/lon
python 02_density_scan.py                      # rank all 104 AB projects by density
python 03_extract_slice.py                     # download tile -> crop slice -> NPZ + PLY
python 04_stage_visuals.py                     # regenerate the six stage images
python 06_disturbance_detector.py              # ranked pit list in UTM, any slice
python 07_borden_sites.py                      # Borden grid DB + top-20 site ranking
python 08_earth_links.py                       # stamp Google Earth URLs into the PNGs
```

Every script is small, dependency-light, and parameterized — feed `01` any coordinates in
Canada, hand its tile URL and a UTM box to `03`, and the rest of the chain follows.

### The renderer (Blender)

```bash
blender --python pipeline/05_blender_import.py
```

imports `data/forts_slice_4M.ply` (4M points, vertex-colored), converts vertices to true
render points via Geometry Nodes, adds low-angle archaeological lighting and a framed camera.
Orbit the viewport; F12 when you want frames. `data/fort_george_ground.ply` (5 MB) is the
quick-test cloud. The original DTM-flythrough rig lives in `Blender/`
(`rotating_spot_demo.py` + `mcp_entrypoint.py`, FFMPEG turntable output):

```bash
blender --background --python Blender/mcp_entrypoint.py -- \
  --lat 52.3793 --lon -114.9183 --label "Rocky Mountain House" \
  --radius 120 --frames 180 --output ./Blender/output
```

### Quick start (finder app)

```bash
git clone https://github.com/HarleyCoops/AlbertaLidar.git
cd AlbertaLidar
npm install
npm run dev    # http://localhost:3001
```

`.env.local` (never commit): `CESIUM_ION_TOKEN` required; `GEMINI_API_KEY` optional legacy
fallback; `REACT_APP_GOOGLE_MAPS_API_KEY` only if using `Map.tsx`.

---

## Anchor sites

The pipeline is being tuned against sites that bracket the argument.

**Fort George & Buckingham House — 53.8667° N, -110.7667° W (FlOq).** The proof-of-method pair
documented above: enclosure geometry recovered from 2024 point clouds, one fort confirmed, one
candidate-located by soil disturbance alone.

**Rocky Mountain House — 52.3793° N, -114.9183° W (FcPr).** Four overlapping fur-trade posts on the North Saskatchewan, 1799–1875. NWC and HBC built and rebuilt rectilinear palisaded enclosures on Niitsitapi land. Two stone chimneys still stand. Companion archive: David Thompson's manuscript map of the Oregon Territory in [Library and Archives Canada](https://recherche-collection-search.bac-lac.gc.ca/eng/home/record?app=fonandcol&IdNumber=4125149) (pre-1923, public domain). Ground photos: [Wikimedia Commons category](https://commons.wikimedia.org/wiki/Category:Rocky_Mountain_House). Parks Canada record: [DFHD #41](https://www.pc.gc.ca/apps/dfhd/page_nhs_eng.aspx?id=41). Has its own dedicated 2020 flight.

**Head-Smashed-In Buffalo Jump — 49.7053° N, -113.6534° W (DkPj-1).** A 10-metre sandstone cliff used by Niitsitapi for nearly 6,000 years. The "structure" is the landscape itself — kilometres of curvilinear cairn drive lanes funnel bison across topography read like a tool. No right angles, no imposed grid. UNESCO World Heritage Site 158. Visuals: [UNESCO maps gallery](https://whc.unesco.org/en/list/158/maps/), [Wikimedia Commons category](https://commons.wikimedia.org/wiki/Category:Head-Smashed-In_Buffalo_Jump), [UCalgary digital preservation page](https://alberta.preserve.ucalgary.ca/sites/head-smashed-in-buffalo-jump/). **Currently no CanElevation point cloud** — the most important gap in the open data.

**Majorville Medicine Wheel (Iniskim Umaapi) — 50.5852° N, -112.4106° W (EdPc-1).** A 27-metre cobble circle with 28 radiating spokes around a 9-metre central cairn. Continuously used for ~5,200 years — older than Stonehenge. The geometry is radial and cosmological, oriented to sky and to the iniskim ("buffalo-calling stones") eroding out of the bedrock below. References: [Wikipedia entry](https://en.wikipedia.org/wiki/Majorville_Cairn_and_Medicine_Wheel_site), [Alberta Register of Historic Places 4665-0042](https://hermis.alberta.ca/ARHP/Details.aspx?DeptID=1&ObjectID=4665-0042), aerial precedent in [CSEG RECORDER, Feb 2015](https://csegrecorder.com/columns/view/science-break-201502). Covered at 8.4 pts/m² by the Siksika First Nation flight.

**Tipi-ring landscape — Suffield NHS, ~50.59° N, -110.59° W.** Alberta has more than 8,000 recorded stone-circle sites. A lone ring is a single lodge. A cluster of 200+ rings is an alliance camp. Placement tracks wind, drainage, and sightline, not cardinal grid. Reference: [Parks Canada DFHD #11171](https://www.pc.gc.ca/apps/dfhd/page_nhs_eng.aspx?id=11171); ["Tipis, Bison and Dogs"](https://albertashistoricplaces.com/2024/03/13/tipis-bison-and-dogs-visualizing-an-archaeological-feature-in-southern-alberta/). No point-cloud coverage yet — but the Calgary-area ring sites (#1, #3, #4, #9 in the table) are the same signature under 60–107 pts/m².

The visual argument this README builds toward: the square scar of the trading post beside the circular signature of the ring and the wheel — same continent, same centuries, two worldviews, both still written in the ground and now both measurably within reach of free data.

---

## The "Blender-like movie" idea, plainly

Most archaeological LiDAR ends life as a flat hillshade PNG in a journal figure. That's a waste of a dataset that contains millions of 3D points per square kilometre. What this repo is building toward is the cinematic version: take the same DTM, mesh it with a small vertical exaggeration to bring sub-metre features above the noise, light it with a low-angle sun to throw the cultural geometry into shadow, and orbit a camera around it. Twelve seconds of footage tells the story a static figure can't — that the square corner of a 19th-century fort and the radial cobble pattern of a 5,000-year-old wheel are both *still right there*, in the surface of the prairie, visible from above, waiting.

---

## First live detector run

The `detector/` folder contains the first end-to-end pass: pull a real 63 MB 1 m DTM tile from NRCan, compute a Local Relief Model, scan for compact rectilinear (HBC/colonial signature) and circular (Indigenous/ring signature) features, filter out modern grid and high-amplitude built structures, and crop the top candidates at native resolution.

![Master tile annotated](detector/outputs/master_tile.png)

What we learned in run #1, on the Rocky Mountain House 2020 tile:

The detector resolves the known fort area at the National Historic Site as a cluster of rectilinear signatures — confirmation that the math is right. It also lights up the modern town and a large industrial pad north of the river. After amplitude and density filtering, the three highest-scoring candidates outside those known footprints all turned out to be (a) cultivation row pattern, (b) treed terrain with bare-earth-filter artefacts, and (c) a forest cutline. No unrecorded archaeological footprint was confirmed on this single tile. That outcome is informative: the pipeline works, the search area is just unusually noisy with modern overprint. See [`detector/README.md`](detector/README.md) for the full honest write-up, the picker parameters, and how to run it. The findings are also rendered as an interactive panel on the [live site](https://harleycoops.github.io/AlbertaLidar/#findings-head).

Run #2 — the Fort George / Buckingham House slice above — was the point-cloud answer to run #1's
raster noise problem: work from the LAZ returns directly, and the 12-centimetre archaeology
comes back out of the ground.

## Published site (GitHub Pages)

The `docs/` folder is a self-contained React + Babel field essay (no build step on GitHub's side). Each section lives in its own JSX file:

```
docs/
  index.html         shell: fonts + React/Babel CDN + script tags
  styles.css         palette, typography, layout tokens
  components.jsx     TopoBg, Placeholder, Reveal, Coord, SectionHead
  hero.jsx           sticky ChapterNav + Hero
  thesis.jsx         two-worldviews + synthetic Signature module
  sites-map.jsx      interactive Alberta map + site detail panel
  viewer.jsx         point-cloud viewer + Pipeline + Roadmap + Respect + Footer
  findings.jsx       first live run — master tile + candidate crops
  app.jsx            App composition + chapter list
  assets/            real LiDAR PNGs from detector/outputs/
  images/            pipeline stage visuals, density + Borden maps (this README)
  bundled.html       single-file fallback (~2.8 MB, base64-embedded)
```

To publish: in **Settings → Pages**, set Source = **Deploy from a branch**, Branch = **main**, folder = **/docs**. The site appears at `https://<owner>.github.io/AlbertaLidar/` within ~30 seconds. To preview locally, `cd docs && python3 -m http.server 8765` and open `http://localhost:8765`.

## Roadmap (honest about status)

What works now: the finder app; the NRCan REST queries with even/odd UTM dedupe; the Blender orbit-render demo; the v3 raster detector + candidate picker; **native LAZ point-cloud processing end-to-end** (coverage → density → slice → stage visuals → Blender scene); **the soil-disturbance detector, field-validated at Buckingham House**; **the Borden grid database with per-site density ranking**.

The next pass is not "more pits." It is a shape-aware search. Calgary West is the obvious
stress test: Paskapoo Slopes and Nose Hill sit under the densest open point clouds in the
table, where ring-scale stone features should have enough returns to score as geometry rather
than noise. Any hit still stays a candidate until it survives historical imagery, baseline
statistics, and the public-coordinate caveats above.

```mermaid
flowchart LR
    A["Calgary West tiles<br/>Paskapoo Slopes + Nose Hill"] --> B["Shape detector<br/>rings, rows, rectangles"]
    B --> C["Candidate checks<br/>NAPL aerials + multi-tile baseline"]
    C --> D["Human render<br/>real PLY in Blender flythrough"]
    D --> E["Coverage watch<br/>Head-Smashed-In + Suffield"]
```

| Track | Next move | Output |
|------|-----------|--------|
| High-density target run | Pull the Calgary West COPC tiles over Paskapoo Slopes and Nose Hill, then run `06` at ring scale instead of cellar-pit scale. | A first candidate set from 60-107 pts/m² data, tuned for low cobble rings and drive-lane traces. |
| Shape scoring | Extend `pipeline/06_disturbance_detector.py` with rectangularity and circularity scores so palisade lines, cellar rows, stone circles, and annular traces are detected as forms. | Ranked shapes, not just clustered depression blobs. |
| Blender flythrough | Replace the placeholder plane in the `Blender/` flythrough rig with the real PLY point-cloud scene already proven for the forts. | A cinematic orbit through the same evidence used by the detector. |
| Provenance filter | Overlay 1940s NAPL aerial imagery wherever a new candidate appears. | Modern tracks, grading, roads, cutlines, and agricultural scars get ruled in or out before any archaeological claim. |
| Anomaly baseline | Build multi-tile background statistics so each candidate is compared against nearby terrain, vegetation, slope, and acquisition noise. | An anomalousness score with context, not just an internal detector rank. |
| Gap watch | Recheck the CanElevation index for new flights over the no-coverage anchors, especially Head-Smashed-In and Suffield. | A repeatable alert path for the moment key Indigenous-geometry landscapes enter the open-data record. |

---

## References

- **Natural Resources Canada — LiDAR Point Clouds, CanElevation Series.** COPC LAZ on AWS Open Data (`canelevation-lidar-point-clouds`), NAD83(CSRS)/CGVD2013, [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). *"Contains information licensed under the Open Government Licence – Canada."*
- **Natural Resources Canada — HRDEM Open Data** (raster tiles used by the finder app and `detector/`).
- **Borden System of Canada** — national archaeological coordinate registry maintained under the [Canadian Archaeological Association](https://canadianarchaeology.com/).
- **Bison Historical Services** — [*The Visualization of Archaeological Features in Alberta from LiDAR-Based Digital Terrain Models*](https://bisonhistorical.com/visualization-archaeological-features-alberta-from-lidar/) — the Alberta precedent for the LRM method, tested at DjPm-1, DkPj-1, EdPc-1, EePf-1.
- **Elk Point Historical Society** — [Buckingham House excavation plan](https://elkpointhistory.ca/beginnings/fur-trade-history/fort-george-and-buckingham-house/buckingham-house-map) and fur-trade history archive.
- **Davis, M.J.M. et al.** — *Archaeological Potential Modelling with LIDAR.* [CAA publications](https://canadianarchaeology.com/caa/publications/archaeological-potential-modelling-lidar).
- **Guyot, A., Lennon, M., Hubert-Moy, L.** — *LiDAR Applications in Archaeology: A Systematic Review.* *Archaeological Prospection*, open access. [DOI](https://onlinelibrary.wiley.com/doi/10.1002/arp.1931).
- **Chase, A.S.Z. et al.** — *Lidar, Space, and Time in Archaeology: Promises and Challenges.* *Annual Review of Anthropology* (2023). [DOI](https://www.annualreviews.org/content/journals/10.1146/annurev-anthro-041222-093758).

---

## A note on respect

The sites named in this README are sacred to the First Nations whose ancestors built and used them, and remain under the cultural stewardship of Treaty 6, 7, and 8 communities. This project uses only publicly available, government-released LiDAR coverage; no on-the-ground survey, no excavation, no disturbance. Specific stone-feature coordinates beyond the well-published ones above are deliberately omitted, per Alberta provincial archaeology disclosure policy. Coordinates in the site table are those already published by federal and provincial agencies.
