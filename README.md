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

### Old Bow Fort — F1 is the leading candidate

<a href="https://earth.google.com/web/@51.143114,-114.994567,500a,800d,35y,0h,0t,0r">
<img src="docs/images/old_bow_fort_evidence_hero.png" alt="Old Bow Fort F1 evidence hero combining measured LiDAR relief, Hector's itinerary, and Palliser's longitude result" width="920"/>
</a>

*The 2015 NRCan bare-earth surface is dominant. Cyan outlines are recurring measured relief;
amber is a text-constrained interpretation. F1 is the leading Old Bow Fort candidate, not a
confirmed archaeological identification. [Open F1 in Google
Earth](https://earth.google.com/web/@51.143114,-114.994567,500a,800d,35y,0h,0t,0r).*

The decisive change is a coordinate that was missing from the first interpretation. The
owner's research notes report Paul E. Nesbitt's 1971 archaeological coordinate as
**51°08′35″ N, 114°59′41″ W**. Its WGS84 geodesic separation from the F1 LiDAR center at
**51.143114° N, -114.994567° W** is **12.66 m**. That is close enough to move F1 from an
interesting anomaly to the leading candidate, while the qualification matters: the original
Nesbitt field note has not yet been inspected directly.

Palliser's astronomical work gives a different kind of control. His combined Old Bow Fort
result, **51°09′ N, 115°04′22″ W**, lies **5.53 km** from F1; his individual lunar-distance
result at **115°08′ W** lies **9.74 km** away. Those observations constrain the historical
valley and expose nineteenth-century longitude error; they do not override the much closer
archaeological coordinate reported in the owner's notes.

<img src="docs/images/old_bow_fort_coordinate_convergence.png" alt="Official NRCan CanVec topography comparing Palliser's two longitude results, the owner-reported Nesbitt coordinate, and F1" width="920"/>

J.E.A. Macleod's 1931 account supplies the morphology test: a faint **five-sided stockade**,
western wall parallel to the creek ravine, eastern entrance, acute north end, buildings facing
a central court, a southwest bastion, and eleven visible chimney ruins. The F1 relief envelope
is compatible with a fort-scale, approximately **58 × 52 m** enclosure and court-scale
interior. Features not resolved by the LiDAR stay unresolved: this atlas does **not** force an
eleven-chimney match, an entrance, or a bastion into the data.

<img src="docs/images/old_bow_fort_archaeology_match.png" alt="Macleod's recorded Old Bow Fort morphology compared with measured F1 LiDAR relief" width="920"/>

The papers also form a compact chronology. The expedition account and Hector material place
the party at Old Bow Fort on **August 7, 1858**; Hector's handwritten itinerary begins
*“Start from Bow Fort Aug. 11, 1858”*; Palliser's calculations follow on August 15–16. Hector's
handwriting and Palliser's printed mathematics are attributed separately in the source
provenance.

<img src="docs/images/old_bow_fort_august_1858.png" alt="August 1858 Old Bow Fort chronology with Hector manuscript excerpts" width="920"/>

The campground remains an important **modern disturbance control**, but not a rejection. The
current schematic crosswalk calls the nearby pad **F1**, about 6 m from the LiDAR target within
an estimated ±15 m map uncertainty. An older owner note calls it **F13**; that map-version
discrepancy remains unresolved. The campsite coincidence establishes a competing modern
formation process and disturbance risk. It does not establish the age of the measured relief.

<img src="docs/images/old_bow_fort_f1_control.png" alt="F1 campground overlap shown as a modern disturbance control around the measured LiDAR center" width="920"/>

The reproducible record is in [`data/old_bow_fort_evidence.json`](data/old_bow_fort_evidence.json),
the neutral technical plate remains at
[`docs/images/old_bow_fort_lidar_foundations.png`](docs/images/old_bow_fort_lidar_foundations.png),
and every archival crop carries a page-level provenance sidecar. **Caveat: LiDAR candidate —
archaeological origin not confirmed.** Old Bow Fort lies on Treaty 7 and Iyarhe Nakoda lands;
interpretation and any future field verification must proceed through Indigenous and
archaeological stewardship, with no disturbance based on this public remote-sensing result.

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

## Run 4 — Cluny Fortified Village: relocating a National Historic Site inside the open data

Cluny (EePf-1, **Earthlodge Village National Historic Site of Canada**) is the site this
project's thesis needs most. Built around A.D. 1740 by an unidentified people probably from
the middle Missouri — in the heart of Blackfoot territory, at Blackfoot Crossing on the Siksika
Nation — it is the only fortified village on the Canadian plains: a semicircular ditch backed
by vertical posts, enclosing a ring of pit features around an open plaza. It breaks the neat
square-versus-circle binary the rest of this README leans on, which is exactly why it makes
the best stress test. Run 4 set out to build its silo. What it actually produced was a
correction, a relocation, and an honest lesson about coordinates.

### The coordinate bug: passing the Borden check while being eleven kilometres wrong

`data/sites_ranked.json` carried Cluny at **50.7735° N, -112.999° W** with `approx: false`.
The silo built there without complaint: the probe found a Siksika 2017 COPC tile, the slice
came back at 12.0 pts/m², and the disturbance detector returned **259 cellar-scale pits**. The
fine LRM told the real story — hummocky kettle-and-mound upland, no river anywhere in the
window. Every one of those 259 detections was glacial, not cultural. The published record
(Canadian Register of Historic Places; Galt Museum; Forbis's 1960 excavation report) puts the
village *on a grassy flat on the north bank of the Bow*, down the hill from the Blackfoot
Crossing interpretive centre — eleven kilometres east of where our database pointed. The
subtle part: both the wrong point and the right one fall inside Borden block **EePf**, so the
grid-code verification in `07_borden_sites.py` passed all along. A Borden block is 10' × 10'.
A coordinate can be provably in the right block and still be an entire landscape wrong.

### Triangulating the true setting from public anchors

No survey-grade coordinate for EePf-1 is published (deliberately — provincial disclosure
policy), so the relocation used only public, citable anchors, cross-checked against the LiDAR:

the Canadian Register's generalized point for the NHS (50.7810, -112.8550 — it plots amid the
park facilities on the upland, not on the flat); the OSM footprint of the interpretive centre
(50.78302, -112.84572) and the Highway 842 bridge over the Bow (50.77152, -112.84619); Forbis's
1960 locational statement — the village sits *about half a mile below (downstream of) the
crossing, on the north side*; and the physical description shared by Parks Canada and the Galt
Museum — a semicircular trench roughly 250-300 m long and ~90 m across, its south/east side
closed by an **old dry channel of the Bow**, with ten or eleven oval pits five to six and a
half metres wide behind it.

Six Siksika-2017 tiles were pulled and merged (the setting sits at a four-tile NTS corner —
this run is why `09_build_silo.py` now accepts comma-separated tile lists), and the merged
DEM rendered hypsometrically:

<a href="https://earth.google.com/web/@50.77425,-112.83845,800a,1280d,35y,0h,0t,0r">
<img src="sites/cluny_fortified_village/terrain_context_hypso.png" alt="Blackfoot Crossing terrain context, hypsometric LiDAR DEM" width="920"/>
</a>

*The whole story in one DEM: the interpretive centre on the 870 m upland (top), the Bow
wrapping the promontory from the 842 bridge (bottom left) and flowing east, and the 818-822 m
north-bank flats below the long glacis — with an old channel arcing across them.
[🌍 Open in Google Earth](https://earth.google.com/web/@50.77425,-112.83845,800a,1280d,35y,0h,0t,0r)*

Every published constraint converges on one flat: north bank ✓, ~630 m downstream of the
modern bridge ✓ (Forbis's *"about half a mile below the crossing"* — the historic ford is not
the modern bridge line), ~1.1 km down the hill SSE of the interpretive centre ✓, bounded on
the south and west by a fossil Bow channel ✓. The corrected anchor adopted into
`sites_ranked.json` is **50.77425° N, -112.83845° W (UTM 12N E370377 N5626332)** — flagged
`approx: true`, because it is a landscape-argument fix, not a survey point.

### What the 2017 point cloud does and does not resolve

<a href="https://earth.google.com/web/@50.77425,-112.83845,800a,1280d,35y,0h,0t,0r">
<img src="sites/cluny_fortified_village/cluny_artifact_hero.png" alt="Cluny rebuilt LiDAR artifact sheet: terrain context, candidate-zone close-up, verification pass" width="920"/>
</a>

*Rebuilt Cluny artifact sheet. Left: the upland, Bow flat, and old channel establish the
published setting. Centre: the close-up resolves visible terrain signals — trail ruts, channel
edge, modern dugouts, and a disturbed mound/brush complex inside the approximate candidate
zone. Right: the verification pass keeps the claim honest; shallow pit-scale lows exist, but
the fitted ring is scatter, not confirmation.*

<img src="sites/cluny_fortified_village/dtm_annotated.png" alt="Cluny candidate zone annotated DTM" width="920"/>

The rebuilt silo (2.9 M points, 11.6 pts/m², 74 % ground) resolves the setting beautifully:
the old channel with its levee sweeping past the candidate zone, a **fan of historic trail
ruts converging on the crossing** — the physical reason Treaty 7 was signed here — two
sharp-rimmed modern dugouts, and a low brush-covered mound complex inside the candidate
circle. Those are real LiDAR artifacts in the terrain. What the 2017 flight does *not* cleanly
resolve is the monument itself:

<img src="sites/cluny_fortified_village/candidate_zone_verify.png" alt="Cluny candidate zone verification pass" width="920"/>

*The verification pass, reported honestly: 13 pit-scale depressions ≥ 10 cm in the candidate
zone, but the least-squares circle fit (Ø 222 m, rms 12.9 m) is scatter, not a ring — several
"pits" sit on trail ruts. A stricter 18 cm, 5-9 m pit filter finds 12 depressions, but the
densest 120 m cluster contains only three. The 2.5 m-wide, centuries-infilled trench is below
the noise floor of an 8-12 pts/m² summer flight under brush; the mounded vegetation may occupy
disturbed ground, but this dataset cannot confirm the works.*

Three specific detector lessons came out of Run 4, all now in the pipeline. First, fluvial
landforms are prolific liars: point-bar swales and channel scars vote as beautiful arcs, which
is why `17_arc_hough.py` gates on slope and still reported its channel-bar hits — on a braided
floodplain, arc geometry alone is not evidence. Second, scale gates matter: the 259-pit false
run and the 177-pit rebuilt run are both dominated by natural depressions until the physical
thresholds are retuned (ring-scale: ≥ 0.2 m depth, 8-60 m² → 21 candidates). Third, negative
relief has a vegetation problem the Frog Lake forts didn't have: brush directly degrades
bare-earth quality precisely where old ground was disturbed. The right next data move is a
coverage watch for a newer, denser, ideally leaf-off flight over Blackfoot Crossing — and the
anchor now in the database means the silo rebuilds itself the day that flight appears.

*A note on respect: Earthlodge Village is a National Historic Site inside Blackfoot Crossing
National Historic Site, on Siksika Nation land, and its precise location is generalized in
every public record for a reason. This run used only published descriptions and open
government LiDAR; the adopted anchor stays flagged approximate; and nothing here is an
invitation to visit the flat except through the park's own interpretive program.*

---

## Run 5 -- Big Hill Springs: a park-scale spring-valley scout

Big Hill Springs Provincial Park is a stronger open-data target than a speculative remote
search. Alberta Parks describes a **31.54 ha spring-fed valley** with rocky terraces, small
waterfalls, a historic fish hatchery, and the remains of Alberta's first commercial creamery.
Its public visitor map also gives a visible check on the modern creek trail and park
infrastructure. That makes the park useful for a different test: can the pipeline separate
landform structure from modern-use surfaces before anyone starts calling a shape cultural?

<a href="https://earth.google.com/web/@51.2517163069,-114.387743067,1300a,2080d,35y,0h,0t,0r">
<img src="docs/images/big_hill_springs_hero.png" alt="Big Hill Springs LiDAR hero: canopy-off terrain, micro-relief, and landform context" width="920"/>
</a>

*Big Hill Springs as a public terrain artifact. The main plate fuses a 0.25 m ground DTM,
multidirectional hillshade, and 8 m local relief; the close-ups separate fine surface
continuity from 30 m drainage and crest context. The star is the published park entrance,
not an archaeological location. [Open the public park entrance in Google
Earth](https://earth.google.com/web/@51.2517163069,-114.387743067,1300a,2080d,35y,0h,0t,0r).*

### The coverage correction

An entrance-only query suggested two north/south kilometre tiles because the parking area
sits only 59 m north of a tile edge. The official park map showed the real geometry: the
spring corridor runs west from the entrance and crosses an easting edge as well. The honest
park-wide pull is therefore **four Calgary West 2020 COPC tiles**, not two.

<img src="docs/images/big_hill_springs_coverage.png" alt="Four CanElevation LiDAR tiles covering the Big Hill Springs public park window" width="920"/>

The streamed 1.14 km2 scout retained **25,975,170 returns**, including **14,350,137 class-2
ground returns**. Ground density supported a **0.25 m DTM**; 40.7% of raster cells were
directly observed before nearest-neighbour gap filling. Raw COPC files and the 442 MB local
crop cache stay gitignored. The source URLs, byte counts, point counts, processing caveats,
and public output inventory live in `data/big_hill_springs/big_hill_springs_scout.json`.

### What the terrain supports

<img src="docs/images/big_hill_springs_terrain.png" alt="Big Hill Springs hillshade, 8 metre local relief, and 30 metre local relief" width="920"/>

The products make the **sinuous spring-creek corridor**, inset gullies, terrace and bench
edges, valley shoulders, the road embankment, and concentrated modern-use surfaces legible
under the canopy. The 8 m band emphasizes fine morphology and trail-scale continuity; the
30 m band suppresses that texture and holds the valley's larger benches and swales.

<img src="docs/images/big_hill_springs_landforms.png" alt="Terrain-derived drainage lows and crest highs at Big Hill Springs" width="920"/>

*Cyan is a terrain-derived local low; amber is a local high. This is a landform classifier,
not a cultural-feature detector. Creek migration, erosion, vegetation gaps, trails, and
historic park infrastructure all produce overlapping morphology.*

The result is **context, not an archaeological identification**. Alberta's public 1979
archaeology report documents a protected archaeological resource and buried bison-bone
deposits in the Big Hill Springs valley, including impact from a modern hiking trail. That
record establishes sensitivity; it does not authorize publishing a precise location. This
scout stores only the public park entrance, omits protected coordinates, and makes no
feature-level claim.

Rebuild the complete public artifact set with:

```bash
python pipeline/19_big_hill_springs_scout.py
```

Sources: [Alberta Parks research and
management](https://www.albertaparks.ca/parks/kananaskis/big-hill-springs-pp/park-research-management/),
[official visitor map](https://www.albertaparks.ca/media/6496989/big-hill-springs-map.pdf),
and [Archaeology in Alberta
1979](https://open.alberta.ca/dataset/0246d7f2-564a-4406-a450-247165e03404/resource/94b4ffc2-4128-4ed1-861f-4e6ee377ac40/download/occasional15-albertaarchaeology-1980.pdf).

*Respect note: Big Hill Springs lies in Treaty 7 territory. The terrain shown here is public
park-scale context assembled from open government data, not an invitation to search,
disturb, or disclose archaeological places. Any unexpected find should be left in place and
reported to Alberta Parks staff.*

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

## Global search: is there LiDAR here?

`pipeline/20_ab_gov_lidar_index.py` answers the question this repo keeps asking one site at a
time — *does the Alberta government have LiDAR over this point* — properly, for anywhere in
the province:

```
python pipeline/20_ab_gov_lidar_index.py --build          # refresh the full province-wide project index
python pipeline/20_ab_gov_lidar_index.py 51.0447 -114.0398 # query a point (Fort Calgary)
```

Two corrections over the earlier ad hoc checks in this repo:

**Bbox overlap isn't coverage.** A project's *bounding box* can span a real hole in its own
tile mosaic — this is how an early check on Old Bow Fort (51.15°N, 115.073°W, east of Exshaw)
read as "covered" when it wasn't: the 2015 `Upper_Bow_River` flight's overall extent contains
the fort's coordinates, but the nearest actual tile edge is **854 m away** — a gap, not a
rounding error, almost certainly because the fort sits on a terrace bench above the river,
outside a corridor survey's flight lines. `query_point()` checks true polygon containment
(reprojected to EPSG:3400, NAD83 / Alberta 10-TM Forest — low-distortion province-wide, and it
sidesteps the UTM 11N/12N zone-boundary bugs a per-point UTM pick would hit near -114°W), then
falls back to nearest-tile distance so "no coverage" and "854 m away" are never conflated.

**"Provider=AB" undercounts Alberta's own coverage.** The CanElevation index's `Provider` field
records who *submitted* a flight to the federal program, not who commissioned it. Checked
against this README's own density table: `Calgary_West_utm11_2020` — the flight behind Fort
Calgary and Paskapoo Slopes at 100+ pts/m², the best-documented archaeology in the province —
is tagged `Provider=NRCAN`. Only 45 of the 112 projects touching Alberta (40%) carry
`Provider=AB`; filtering to that tag alone silently drops the majority of real coverage,
including the best of it. `query_point()` therefore searches every provider by default and
labels each hit's provider rather than filtering on it — pass `provider="AB"` explicitly if
you specifically want flights the Alberta government itself was the submitting party for. The
existing `pipeline/ab_projects.geojson` (which feeds `07_borden_sites.py`) already mixes
providers the same way; this just makes the split visible and re-queryable live instead of
hand-curated.

It also cross-checks live against **GeoDiscover Alberta** (`geodiscover.alberta.ca/geoportal`),
the province's own catalog, via its OpenSearch API — not a tile index, but it surfaces
LiDAR-derived products (habitat models, DEMs, wet-areas mapping) and occasional
government-hosted downloads that never made it into the CanElevation federation.

Exposed as a service capability too: `core.search_ab_lidar(lat, lon, radius_deg, provider)`,
`GET /v1/ab-lidar-search`, and the `search_ab_lidar` MCP tool — same polygon-correct check, same
all-provider default.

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

Four legs: a browser app for *finding* LiDAR, a Python pipeline for *processing* point
clouds, a Blender stack for *rendering*, and a REST + MCP service that *serves* all of it
(section below).

```mermaid
graph LR
    A[Click the 3D globe] --> B[NRCan REST: HRDEM tiles]
    A2[lat/lon] --> C[01: COPC tile URLs]
    C --> D[02: density scan] --> E[03: slice + PLY]
    E --> F[04: stage visuals]
    E --> G[06: disturbance detector]
    C --> H[07: Borden database + site ranking]
    E --> I[05: Blender scene -> orbit/flythrough]
    C --> J[09: per-site silo builder]
    J --> K[REST API /v1/*  +  MCP tools]
    G --> K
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
python 09_build_silo.py cluny t1.laz,t2.laz    # full per-site silo; tiles may be a
                                               #   comma-list to straddle NTS corners
python 16_ditch_scout.py tile.laz 50.78 -112.84  # zoomed high-gain LRM earthwork hunt
python 17_arc_hough.py tile.laz e0 e1 n0 n1    # Hough vote for circular-arc earthworks
```

Every script is small, dependency-light, and parameterized — feed `01` any coordinates in
Canada, hand its tile URL and a UTM box to `03`, and the rest of the chain follows. The
`_cluny_*.py` files are the working notebooks of Run 4, kept as worked examples of driving
the toolkit at an unlocated site.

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

### When there is no LiDAR: the fallback build (Emerald Lake Lodge, Yoho BC)

Ask the coverage question about a beautiful place and sometimes the honest answer is
**nobody has flown it**. That is the answer at Emerald Lake Lodge (51.4399, -116.5385),
verified 2026-07-18 from four independent indexes. The fallback playbook below produces a
fully-labelled, zoomable Blender surface anyway — and leaves the site on gap-watch. The
worked example lives in `EmeralLake/`; every render carries the caveat in its pixels and
its PNG metadata.

**Step 1 — audit before you build, and audit every index.** A "no" from one catalogue is
not a no from all of them:

```bash
# (a) NRCan CanElevation point clouds (this repo's tool):
python pipeline/01_find_coverage.py 51.4399 -116.5385 0.8     # 0 tiles within ~55 km

# (b) NRCan HRDEM 1 m LiDAR-derived rasters (different product, different index!):
curl "https://datacube.services.geo.ca/stac/api/collections/hrdem-lidar/items?bbox=-116.62,51.40,-116.45,51.51"

# (c) LidarBC DEM + point-cloud tile indexes (ArcGIS FeatureServer):
#     layer 6 = DEM 1:20k, layer 4 = point clouds, layer 0 = project extents
curl "https://services6.arcgis.com/ubm4tcTYICKBpist/arcgis/rest/services/LiDAR_BC_S3_Public/FeatureServer/6/query?geometry=-117.6,50.8,-116.0,52.1&geometryType=esriGeometryEnvelope&inSR=4326&spatialRel=esriSpatialRelIntersects&outFields=*&returnGeometry=true&outSR=4326&f=json"
```

**Step 1b — do not trust extent polygons.** At Emerald Lake the HRDEM project
`BC_East_Kootenay_UTM11_2015` extent *contains* the lodge on paper, but the real coverage
stops short of the park: window reads at the site return 100% nodata. Always confirm with
the `-coverage.gpkg` asset or an actual raster window read before claiming data exists.
Distance-to-nearest-real-data is the honest metric (here: LidarBC tile edge 26.7 km,
nearest *valid* data 35.6 km).

**Step 2 — if it is a gap, say so loudly, then build from the best honest elevation.**
The two no-key sources that cover anywhere in the mountains:

```python
# Copernicus DEM GLO-30 (30 m radar): 1x1-degree COGs, straight off S3
COP30 = "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N51_00_W117_00_DEM/Copernicus_DSM_COG_10_N51_00_W117_00_DEM.tif"
# ESRI World Imagery drape: MapServer export, reprojected server-side to your UTM zone
ESRI = "https://services.arcgisonline.com/arcgis/rest/services/World_Imagery/MapServer/export?bbox=<utm>&bboxSR=2955&imageSR=2955&size=2048,1834&format=png32&f=image"
```

Read the COP30 box with `rasterio` + `WarpedVRT` (reprojects to UTM on the fly; the COG's
native grid is EPSG:4326 for COP30, EPSG:3979 for HRDEM — never assume). All of this is
wrapped in `EmeralLake/prepare_emerald_lake.py` (`coverage` / `data` / `renders` stages),
which also emits the repo-style hillshade/LRM/hypso panels and a coverage-audit map.

**Step 3 — build the surface exactly like a LiDAR build.** The scene recipe does not
change just because the source is coarser: grid → smooth UV-draped mesh for zooming, plus
the signature Geometry-Nodes splat cloud (`MeshToPoints`, `Col` vertex-color attribute,
radius ≥ point spacing) from a repo-format PLY whose colors are sampled from the ortho.
Add a true-shoreline water sheet (lake-level percentile from the DEM → mask polygon →
n-gon mesh), emissive site markers, the low NW sun (energy 4, rotation `(0.9, 0.1, 2.4)`),
`#0d1117` world, EEVEE. `EmeralLake/export_blender_assets.py` writes the PLY/NPY/meta;
`EmeralLake/blender/build_scene.py` assembles the scene.

**Step 3b — drive Blender over the MCP socket.** With the BlenderMCP addon installed
(View3D sidebar → BlenderMCP → **Connect to Claude**, port 9876), an external script pushes
staged `execute_code` calls — clean scene, mesh, water+markers, rig, GN points, save,
render — each isolated so failures are debuggable:

```bash
python EmeralLake/blender/push_scene.py all     # builds + saves .blend + 3 renders
```

**Step 4 — ship the context, not just the surface.** The deliverable includes a crop of
the *nearest real LiDAR* (LidarBC `082n018`, 1 m, 35.6 km away) so viewers can see what
the basin would look like flown, a coverage-audit map, and a `coverage_report.json` with
every distance and query. Then the site goes on the gap-watch list: re-run the audit on
every index refresh, because first coverage of a place like this is a headline.

Fallback caveats, non-negotiable on every artifact: 30 m radar is not LiDAR — sub-30 m
features (cabins, bridges, cellar-scale pits) do not exist in this surface; satellite
imagery may be a snow-season capture; vertical exaggeration (1.5× here) is always labelled.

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

## The API + MCP endpoint: the pipeline as a service

Everything above — coverage discovery, the ranked site database, the Borden encoder, the
six-stage silo builder, the field-validated disturbance detector — is now also a deployable
service. One Python core, two transport shells: a **REST API** (FastAPI, OpenAPI 3.1) for
humans and scripts, and an **MCP server** (Model Context Protocol, stdio + streamable HTTP)
that hands the same capabilities to AI agents as first-class tools. The design goal is that
*nothing lives in the shells*: `server/core.py` owns every capability as a plain function
with JSON-serializable inputs and outputs, and `server/app.py` / `server/mcp_server.py` are
each under two hundred lines of routing.

```
server/
  core.py         the engine — every capability as a typed, documented function
  app.py          FastAPI shell: REST routes + /mcp mount (streamable HTTP)
  mcp_server.py   FastMCP shell: 8 tools; stdio entrypoint for Claude Desktop/Code
  requirements.txt
  Dockerfile      python:3.12-slim + GDAL, sites/ as a volume
```

### Run it

```bash
pip install -r server/requirements.txt
uvicorn server.app:app --host 0.0.0.0 --port 8080
# REST docs (interactive):  http://localhost:8080/docs
# MCP endpoint (agents):    http://localhost:8080/mcp
```

or containerized, with the artifact store persisted outside the image:

```bash
docker build -t alberta-lidar -f server/Dockerfile .
docker run -p 8080:8080 -v $(pwd)/sites:/app/sites alberta-lidar
```

For Claude Desktop / Claude Code / Cowork, the same server speaks stdio with zero
configuration beyond:

```json
{
  "mcpServers": {
    "alberta-lidar": {
      "command": "python",
      "args": ["<repo>/server/mcp_server.py"]
    }
  }
}
```

### The REST surface

| Route | What it does |
|-------|--------------|
| `GET /health` | liveness + inventory (site records, built silos) |
| `GET /v1/coverage?lat&lon&radius_deg` | CanElevation COPC tiles covering a point, from NRCan's official tile/project indexes (cached shapefiles, auto-downloaded on first use) |
| `GET /v1/hrdem?lat&lon` | HRDEM raster products (1 m DTM/DSM, hillshade, slope, aspect) with direct download URLs — a live port of the finder app's `lidarService.ts`, querying both even/odd UTM ESRI layers and deduping on DTM URL |
| `GET /v1/borden?lat&lon` | Borden minor-block encoder + block bounds (pipeline 07) |
| `GET /v1/sites` | the density-ranked documented-site database, with per-record `has_silo` |
| `GET /v1/sites/{slug}` | one site's silo metadata, artifact inventory, and pit detections (fuzzy slug: `cluny` resolves to `cluny_fortified_village`) |
| `GET /v1/sites/{slug}/artifacts/{name}` | serve any silo artifact — annotated DTM PNGs, colored PLY point clouds, the raw slice NPZ |
| `POST /v1/analyze` | start a full six-stage silo build as a background job → `202 + job_id` |
| `GET /v1/jobs/{id}` | poll a job: current stage, status, final silo summary |
| `POST /v1/detect` | re-run the disturbance detector on a built slice with custom physical thresholds |

A worked example against the live server, end to end on the Cluny anchor:

```bash
curl 'http://localhost:8080/v1/borden?lat=50.77425&lon=-112.83845'
# {"borden_block": "EePf", ...}                      <- right block for EePf-1

curl 'http://localhost:8080/v1/coverage?lat=50.77425&lon=-112.83845&radius_deg=0.01'
# 8 Siksika_First_Nation COPC tiles with S3 URLs

curl -X POST http://localhost:8080/v1/detect -H 'Content-Type: application/json' \
  -d '{"site":"cluny","pit_depth_m":0.2,"min_area_m2":8,"max_area_m2":60}'
# ring-scale retune: 21 candidates, deepest 0.32 m, in UTM
```

### The MCP surface

Eight tools, mirroring the REST routes one-to-one so an agent's session reads like the
research workflow this README documents: `find_coverage` → `run_analysis` → `poll_job` →
`get_site` → `detect_disturbances`, with `hrdem_lookup`, `borden_encode`, and `list_sites` as
context tools. Tool descriptions carry the physical meaning of every parameter (what
`pit_depth_m` is, why the defaults are the Buckingham House parameters, when to retune to
ring scale) so a model can drive the detector intelligently rather than blindly. Heavy
artifacts stay on disk and are returned *by reference* — an agent gets the artifact filename
list from `get_site` and fetches pixels through the REST artifact route only when it actually
wants to look at something. Transports: stdio for local agent configs, and streamable HTTP
mounted at `/mcp` inside the same FastAPI process (the FastMCP session manager runs in the
app lifespan — one process, one port, both protocols).

### Design decisions worth writing down

**One core, thin shells.** REST and MCP disagree about everything superficial (verbs,
errors, streaming) and agree about everything that matters. Keeping capabilities in
`core.py` means a bug fixed once is fixed for curl users and Claude sessions alike, and the
test suite (`tests/test_server_core.py`) targets the engine, not the transports.

**Jobs are stage-wise subprocesses with an on-disk ledger.** `POST /v1/analyze` shells out to
`pipeline/09_build_silo.py` one stage at a time — the same restartable stages a human runs —
and journals progress to `sites/_jobs.json` after every transition. A crashed server loses no
job history; a crashed stage reports its stderr in the job record; a finished job embeds the
full silo summary. No queue infrastructure, because the workload is one long geoprocessing
task at a time, not a thousand small ones.

**Lazy heavy imports.** `laspy`, `geopandas`, and the pipeline modules import inside the
functions that need them. `/health`, `/docs`, `/v1/sites`, and MCP tool listing respond
instantly on cold start — which matters when an agent is deciding whether the server is alive.

**The API speaks WGS84 only.** Every UTM zone/EPSG decision (including NAD83(CSRS) zone
mapping and the four-tile-corner merge that Cluny required) stays inside the pipeline. Callers
give lat/lon; silo metadata reports the UTM box it chose and the EPSG it used.

**Deployment posture.** The service is deliberately unauthenticated — it serves open
government data and derived artifacts — but it can write to `sites/` and download tiles, so
deploy it behind a reverse proxy or on a private network, and mount `sites/` as a volume so
tiles (hundreds of MB each) and finished silos survive image rebuilds. Verified in this
build: all ten REST routes live, the MCP `initialize` handshake over streamable HTTP, the
8-tool stdio listing, and 12/12 pytest tests including five new engine tests.

---

## Anchor sites

The pipeline is being tuned against sites that bracket the argument.

**Fort George & Buckingham House — 53.8667° N, -110.7667° W (FlOq).** The proof-of-method pair
documented above: enclosure geometry recovered from 2024 point clouds, one fort confirmed, one
candidate-located by soil disturbance alone.

**Old Bow Fort search — 51.1431° N, -114.9946° W (EgPr).** F1 is the leading candidate: the
owner-reported Nesbitt archaeological coordinate converges within 12.66 m, and the measured
relief is compatible with Macleod's fort-scale five-sided description. The nearby campground
is retained as a modern disturbance control. Archaeological origin is not confirmed.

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

What works now: the finder app; the NRCan REST queries with even/odd UTM dedupe; the Blender orbit-render demo; the v3 raster detector + candidate picker; **native LAZ point-cloud processing end-to-end** (coverage → density → slice → stage visuals → Blender scene); **the soil-disturbance detector, field-validated at Buckingham House**; **the Borden grid database with per-site density ranking**; **multi-tile silos + the arc-Hough shape scout** (Run 4, Cluny); **the REST API + MCP endpoint serving the whole pipeline** (`server/`, smoke-tested live on all routes and both MCP transports).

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
| Shape scoring | **First pass shipped in Run 4:** `17_arc_hough.py` votes for circular-arc earthworks with a slope gate. Lesson learned at Blackfoot Crossing: on braided floodplains, point-bar swales vote as beautiful arcs — the next iteration needs a fluvial-context penalty (distance-to-channel, along-arc depth coherence) before arc geometry counts as evidence. | Ranked shapes with landform context, not just clustered depression blobs. |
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
- **Canadian Cowboys Country Historical Society** — [Old Bow Fort recollections](https://cchgoldentipi.ca/nrs/recollections/old-bow-fort/) (creek-valley Junction, steep east slope, fort on the flats, and Nesbitt's 1970 site identification).
- **Stoney Park Campgrounds** — [official campground maps](https://stoneycampgrounds.com/gallery) and [reservation map](https://stoneycampgrounds.com/reserve), used as the modern-land-use control for the F1 Old Bow Fort candidate.
- **University of Calgary Archives** — [J.E.A. Macleod fonds](https://searcharchives.ucalgary.ca/j-e-a-macleod-fonds) (archival context for the 1931 observation note).
- **Library and Archives Canada** — [Remains of Thompson's Old Bow Fort](https://recherche-collection-search.bac-lac.gc.ca/eng/Home/Record?IdNumber=3303518&app=fonandcol&ecopy=c000531), H. Pollard photograph C-000531 (copyright expired).
- **Canadian Register of Historic Places** — [Earthlodge Village National Historic Site of Canada](https://www.historicplaces.ca/en/rep-reg/place-lieu.aspx?id=19552) (Run 4 anchor + site description: semicircular ditch, eleven depressions, old-channel terminus).
- **Galt Museum & Archives** — [*The Cluny Fortified Village*](https://www.galtmuseum.com/articles/2015/07/the-cluny-fortified-village.html) (trench ~300 m, enclosure ~90 m, ten oval pits 5-6.5 m × ~1 m; old channel on the south side).
- **Walde, D. & Evans, S.** — [*The 2013 Archaeological Field Season at Blackfoot Crossing Historical Park*](https://arts.ucalgary.ca/sites/default/files/teams/ANTHARKY/Public%20Archaeology/walde_evans_2014_the_2013_archaeological_field_season_at_blackfoot_crossing_historical_parl.pdf), University of Calgary public archaeology program.
- **OpenStreetMap contributors** — interpretive-centre footprint, Highway 842 bridge node, hydrography, and [Stoney Park Loop F](https://www.openstreetmap.org/way/1315760175) used as public georeference anchors (© OSM, ODbL).
- **Davis, M.J.M. et al.** — *Archaeological Potential Modelling with LIDAR.* [CAA publications](https://canadianarchaeology.com/caa/publications/archaeological-potential-modelling-lidar).
- **Guyot, A., Lennon, M., Hubert-Moy, L.** — *LiDAR Applications in Archaeology: A Systematic Review.* *Archaeological Prospection*, open access. [DOI](https://onlinelibrary.wiley.com/doi/10.1002/arp.1931).
- **Chase, A.S.Z. et al.** — *Lidar, Space, and Time in Archaeology: Promises and Challenges.* *Annual Review of Anthropology* (2023). [DOI](https://www.annualreviews.org/content/journals/10.1146/annurev-anthro-041222-093758).

---

## A note on respect

The sites named in this README are sacred to the First Nations whose ancestors built and used them, and remain under the cultural stewardship of Treaty 6, 7, and 8 communities. This project uses only publicly available, government-released LiDAR coverage; no on-the-ground survey, no excavation, no disturbance. Specific stone-feature coordinates beyond the well-published ones above are deliberately omitted, per Alberta provincial archaeology disclosure policy. Coordinates in the site table are those already published by federal and provincial agencies.
