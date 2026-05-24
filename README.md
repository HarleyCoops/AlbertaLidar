# AlbertaLidar — Reading Culture in the Ground

> A worldview leaves a footprint. This project tries to see it from the air.

**🌐 Live essay:** [harleycoops.github.io/AlbertaLidar](https://harleycoops.github.io/AlbertaLidar/) — scrollable field essay with the thesis, the anchor sites, the pipeline diagram, and the first-run findings rendered against real NRCan LiDAR.

![Terrain flythrough still](Blender/blender-mcp/Output/frame_0025.png)

*A frame from the project's first Blender flythrough. Render pipeline lives in `Blender/`. First-run detector outputs live in `detector/`. The published site is built from `docs/`.*

---

## The thesis

Two ways of being in the land sat side-by-side on the Alberta plains for more than two centuries, and they left two different kinds of marks.

The Hudson's Bay Company arrived with a worldview built on enclosure. Forts were squares. Palisades met at right angles. Bastions pointed to the cardinal directions. A clerk in London could read a fur post's footprint the same way he read a ledger. That geometry was the company's culture made physical — and once you cut a square corner into the prairie, the ground remembers. Centuries later, after the timber rotted and the cellars caved in, the rectangle is still there, a faint scar a few centimetres deep.

Niitsitapi (Blackfoot), Nehiyawak (Cree), Tsuut'ina, and Stoney peoples were building too, but to a different rule. Tipi rings followed wind and drainage, not a grid. Bison drive lanes curved across kilometres of coulee to deliver a herd to the one cliff edge that would do the work. Medicine wheels radiated. The geometry was circular, adaptive, conversational with the landform — and it also remembers, in the form of low cobble rings, cairn lines, and worn paths that a contour map misses but a LiDAR hillshade catches.

This repository is a tool for testing that idea. Pull free, sub-metre Canadian LiDAR. Look at a known site. Ask whether the cultural signature really is legible in the dirt. Then render it as a film so anyone — not just an archaeologist — can see what the ground is saying.

---

## Anchor sites

The pipeline is being tuned against three sites that bracket the argument.

**Rocky Mountain House — 52.3793° N, -114.9183° W.** Four overlapping fur-trade posts on the North Saskatchewan, 1799–1875. NWC and HBC built and rebuilt rectilinear palisaded enclosures on Niitsitapi land. Two stone chimneys still stand. Companion archive: David Thompson's manuscript map of the Oregon Territory in [Library and Archives Canada](https://recherche-collection-search.bac-lac.gc.ca/eng/home/record?app=fonandcol&IdNumber=4125149) (pre-1923, public domain) — the colonial cartographic gaze laid down in ink the same decade the forts were laid down in timber. Ground photos: [Wikimedia Commons category](https://commons.wikimedia.org/wiki/Category:Rocky_Mountain_House). Parks Canada record: [DFHD #41](https://www.pc.gc.ca/apps/dfhd/page_nhs_eng.aspx?id=41).

**Head-Smashed-In Buffalo Jump — 49.7053° N, -113.6534° W.** A 10-metre sandstone cliff used by Niitsitapi for nearly 6,000 years. The "structure" is the landscape itself — kilometres of curvilinear cairn drive lanes funnel bison across topography read like a tool. No right angles, no imposed grid. UNESCO World Heritage Site 158. Visuals: [UNESCO maps gallery](https://whc.unesco.org/en/list/158/maps/), [Wikimedia Commons category](https://commons.wikimedia.org/wiki/Category:Head-Smashed-In_Buffalo_Jump), [UCalgary digital preservation page](https://alberta.preserve.ucalgary.ca/sites/head-smashed-in-buffalo-jump/).

**Majorville Medicine Wheel (Iniskim Umaapi) — 50.5852° N, -112.4106° W.** A 27-metre cobble circle with 28 radiating spokes around a 9-metre central cairn. Continuously used for ~5,200 years — older than Stonehenge. The geometry is radial and cosmological, oriented to sky and to the iniskim ("buffalo-calling stones") eroding out of the bedrock below. References: [Wikipedia entry](https://en.wikipedia.org/wiki/Majorville_Cairn_and_Medicine_Wheel_site), [Alberta Register of Historic Places 4665-0042](https://hermis.alberta.ca/ARHP/Details.aspx?DeptID=1&ObjectID=4665-0042), aerial precedent in [CSEG RECORDER, Feb 2015](https://csegrecorder.com/columns/view/science-break-201502).

**Tipi-ring landscape — Suffield NHS, ~50.59° N, -110.59° W.** Alberta has more than 8,000 recorded stone-circle sites. A lone ring is a single lodge. A cluster of 200+ rings is an alliance camp. Placement tracks wind, drainage, and sightline, not cardinal grid. From a LiDAR hillshade the clusters read as constellations along coulee edges. Reference: [Parks Canada DFHD #11171](https://www.pc.gc.ca/apps/dfhd/page_nhs_eng.aspx?id=11171); diagrams in the Alberta Historic Places blog post ["Tipis, Bison and Dogs"](https://albertashistoricplaces.com/2024/03/13/tipis-bison-and-dogs-visualizing-an-archaeological-feature-in-southern-alberta/).

The visual argument the README is being built toward: a Wikimedia ground photo of the chimney stack at Rocky Mountain House beside our own LiDAR-derived hillshade of its rectangular palisade footprint, set next to a Commons photo of the Head-Smashed-In cliff beside our own hillshade of the curvilinear drive lanes. Same continent, same century, two cultures, two unmistakable signatures.

---

## What the repo does today

The pipeline runs in two halves: a browser app for *finding* free LiDAR, and a Blender stack for *rendering* it.

```mermaid
graph LR
    A[Click a point on the 3D globe] --> B[Query NRCan HRDEM REST API]
    B --> C[Return tile metadata + direct FTP links]
    C --> D[Download DTM / DSM / hillshade GeoTIFF]
    D --> E[Blender: DTM -> mesh -> orbit/flythrough render]
    E --> F[MP4 + frame stack]
```

### Half 1: The finder (Vite + React + Cesium)

Open the app. Click a point on the 3D globe over Alberta. The app calls Natural Resources Canada's ESRI REST coverage layers (both even and odd UTM zones, queried in parallel and deduped), and returns every available high-resolution tile for that location with direct FTP download links to the DTM, DSM, and pre-baked hillshade, slope, and aspect rasters.

Key files:
- `App.tsx` — layout + state orchestration
- `services/lidarService.ts` — NRCan ESRI REST queries (this is the only data source needed; no AI required)
- `services/geminiService.ts` — legacy Gemini fallback for free-text coordinate lookup
- `components/CesiumMap.tsx` — CesiumJS 3D globe, click capture, markers
- `components/ResultsPanel.tsx` — tile cards with download buttons
- `types.ts` — shared `LatLngLiteral`, `LidarData`

### Half 2: The renderer (Blender)

Once you have a DTM tile, the `Blender/` folder turns it into a film. The current proof-of-concept (`Blender/rotating_spot_demo.py` + `Blender/mcp_entrypoint.py`) builds a ground plane and marker at a target lat/lng, sets up a sun light and an orbiting camera on a circular path, and renders a short turntable to MP4 via Blender's FFMPEG output. A finished 50-frame test sits in `Blender/blender-mcp/Output/` (output.mp4 + frame stack). The script is structured so the placeholder plane swaps out for a real DTM mesh in the next phase without touching the camera rig.

---

## Quick start

```bash
git clone https://github.com/HarleyCoops/AlbertaLidar.git
cd AlbertaLidar
npm install
npm run dev    # http://localhost:3001
```

Create `.env.local` at the repo root (never commit):

```env
CESIUM_ION_TOKEN=your_cesium_ion_token
GEMINI_API_KEY=your_gemini_api_key            # optional, legacy fallback only
REACT_APP_GOOGLE_MAPS_API_KEY=your_maps_key   # optional, only if using Map.tsx
```

To render a Blender flythrough headlessly:

```bash
blender --background --python Blender/mcp_entrypoint.py -- \
  --lat 52.3793 --lon -114.9183 \
  --label "Rocky Mountain House" \
  --radius 120 --frames 180 \
  --output ./Blender/output
```

Returns a JSON result with `output_path`, render metadata, and duration.

---

## The "Blender-like movie" idea, plainly

Most archaeological LiDAR ends life as a flat hillshade PNG in a journal figure. That's a waste of a dataset that contains millions of 3D points per square kilometre. What this repo is building toward is the cinematic version: take the same DTM, mesh it with a small vertical exaggeration to bring sub-metre features above the noise, light it with a low-angle sun to throw the cultural geometry into shadow, and orbit a camera around it. Twelve seconds of footage tells the story a static figure can't — that the square corner of a 19th-century fort and the radial cobble pattern of a 5,000-year-old wheel are both *still right there*, in the surface of the prairie, visible from above, waiting.

---

## First live detector run

The `detector/` folder contains the first end-to-end pass: pull a real 63 MB 1 m DTM tile from NRCan, compute a Local Relief Model, scan for compact rectilinear (HBC/colonial signature) and circular (Indigenous/ring signature) features, filter out modern grid and high-amplitude built structures, and crop the top candidates at native resolution.

![Master tile annotated](detector/outputs/master_tile.png)

What we learned in run #1, on the Rocky Mountain House 2020 tile:

The detector resolves the known fort area at the National Historic Site as a cluster of rectilinear signatures — confirmation that the math is right. It also lights up the modern town and a large industrial pad north of the river. After amplitude and density filtering, the three highest-scoring candidates outside those known footprints all turned out to be (a) cultivation row pattern, (b) treed terrain with bare-earth-filter artefacts, and (c) a forest cutline. No unrecorded archaeological footprint was confirmed on this single tile. That outcome is informative: the pipeline works, the search area is just unusually noisy with modern overprint. See [`detector/README.md`](detector/README.md) for the full honest write-up, the picker parameters, and how to run it. The findings are also rendered as an interactive panel on the [live site](https://harleycoops.github.io/AlbertaLidar/#findings-head).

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
  bundled.html       single-file fallback (~2.8 MB, base64-embedded)
```

To publish: in **Settings → Pages**, set Source = **Deploy from a branch**, Branch = **main**, folder = **/docs**. The site appears at `https://<owner>.github.io/AlbertaLidar/` within ~30 seconds. To preview locally, `cd docs && python3 -m http.server 8765` and open `http://localhost:8765`.

## Roadmap (honest about status)

What works now: the finder app, the NRCan REST queries with even/odd UTM dedupe, the Blender orbit-render demo, and the v3 detector + candidate picker with cropped-DTM output ready for Blender.

What's next:
- Replace the Blender placeholder plane with a real DTM-to-mesh importer pointed at `detector/outputs/*_dtm.tif`.
- Pull a less-overprinted neighbouring tile (e.g. east-bank river bluffs, or further along Peter Fidler's 1792 path) and re-run the detector.
- Overlay 1940s NAPL historical aerial imagery to rule modern provenance in or out for any new candidate.
- Add multi-tile baseline statistics so a candidate's anomalousness can be quantified instead of just ranked.
- Native LAZ point-cloud processing for sites where the rasterized DTM smooths out the feature.

---

## References

- **Natural Resources Canada — HRDEM Open Data.** Tiles used in this project are licensed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). Attribution string: *"Contains information licensed under the Open Government Licence – Canada."*
- **Borden System of Canada** — national archaeological coordinate registry maintained under the [Canadian Archaeological Association](https://canadianarchaeology.com/).
- **Davis, M.J.M. et al.** — *Archaeological Potential Modelling with LIDAR.* [CAA publications](https://canadianarchaeology.com/caa/publications/archaeological-potential-modelling-lidar).
- **Guyot, A., Lennon, M., Hubert-Moy, L.** — *LiDAR Applications in Archaeology: A Systematic Review.* *Archaeological Prospection*, open access. [DOI](https://onlinelibrary.wiley.com/doi/10.1002/arp.1931).
- **Chase, A.S.Z. et al.** — *Lidar, Space, and Time in Archaeology: Promises and Challenges.* *Annual Review of Anthropology* (2023). [DOI](https://www.annualreviews.org/content/journals/10.1146/annurev-anthro-041222-093758).

---

## A note on respect

The sites named in this README are sacred to the First Nations whose ancestors built and used them, and remain under the cultural stewardship of Treaty 6, 7, and 8 communities. This project uses only publicly available, government-released LiDAR coverage; no on-the-ground survey, no excavation, no disturbance. Specific stone-feature coordinates beyond the well-published ones above are deliberately omitted, per Alberta provincial archaeology disclosure policy.
