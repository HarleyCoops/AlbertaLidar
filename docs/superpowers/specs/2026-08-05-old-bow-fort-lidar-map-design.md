# Old Bow Fort LiDAR Foundation Map — Design

Date: 2026-08-05

## Objective

Build a reproducible, public-facing LiDAR survey of Old Bow Fort (Peagan/Piegan Post) and add it to the repository README. The principal artifact is a side-by-side plate that separates terrain evidence from historical interpretation:

- left: bare-earth LiDAR evidence with measured candidate anomalies;
- right: the same extent with an explicitly interpretive reconstruction of the reported stockade, buildings, and eleven chimneys.

The map must never imply that a LiDAR anomaly is an excavation-confirmed foundation.

## Site anchor and disclosure

The user's research notes place the post near the north bank of the Bow River at the mouth of Old Fort Creek, at `51°09′ N, 115°04′22″ W`, or approximately `51.150000, -115.072778`. The `155°` longitude appearing in one transcription is treated as an obvious transcription error because the described site is west of Calgary.

The user approved publishing the exact anchor in the README. This is a documented historical fur-trade post rather than an unpublished stone feature, so the repository's coordinate-withholding rule does not apply. The artifact must still retain the repository's Treaty stewardship acknowledgement and avoid disclosing unrelated sensitive features found during inspection.

## Research inputs

1. Current public NRCan CanElevation COPC LiDAR coverage at the approved anchor.
2. The user's research notes, used as an internal location and historical-description source.
3. Public primary or authoritative sources for facts presented in the README.
4. If found, a published plan or mapped survey of the ruins. If no plan can be sourced, the right-hand reconstruction remains schematic and is described as such.

The private Google Drive note is not linked from the public README. Public claims will cite accessible public sources.

## Deliverables

1. A per-site data silo under `sites/old_bow_fort/` containing the cropped point-cloud slice, metadata, terrain rasters, detections, and supporting renders needed for reproducibility.
2. A purpose-built paired foundation plate in `docs/images/`, following the existing dark-theme visual language.
3. A README section describing the site, coverage, method, evidence, interpretation, limitations, and source trail.
4. A Google Earth link embedded in the final PNG metadata and exposed through the README caption or link pattern.
5. Reusable pipeline code or configuration rather than a one-off notebook-only result.

Large raw COPC tiles remain local/cache artifacts unless the repository's existing data policy explicitly tracks them.

## Processing architecture

The build extends the verified pipeline instead of replacing it:

1. `01_find_coverage.py` resolves every public tile intersecting the site window.
2. The selected tile or tile set is ranked by recency, point density, ground-return fraction, and complete coverage of the survey window.
3. The site is registered in `data/sites_ranked.json` with the approved anchor and a candidate-status description.
4. `09_build_silo.py` supplies the per-site crop, point-cloud metadata, baseline DTM/LRM products, splat render, and disturbance detections.
5. A focused Old Bow map renderer reuses the DEM, multidirectional hillshade, and LRM helpers from `04_stage_visuals.py`, then adds multi-scale feature stability tests and the paired public plate.
6. `08_earth_links.py` is updated so the final public PNG carries its location metadata.

The initial extraction window is approximately 500 m square, large enough to test the anchor against the creek mouth and terrace context. The final paired plate uses a tighter shared extent around the strongest historically compatible evidence, while preserving a small locator inset or coordinate label.

## Terrain products and candidate extraction

Only class-2 ground returns feed the archaeological terrain products. Noise classes 7 and 18 are excluded.

DTM resolution adapts to measured point density:

- `0.15 m` when density is at least 15 points/m²;
- `0.5 m` for sparser coverage;
- a coarser fallback only if the available ground-return spacing makes the preferred grids unreliable.

The analysis compares local-relief models with coarse scales of 6 m, 10 m, and 15 m. Multidirectional hillshade uses the repository's 225°, 270°, 315°, and 360° azimuth set. Candidate features include:

- rectilinear berm or stockade-like alignments;
- corners and repeated line segments;
- cellar- or building-scale depressions;
- chimney-sized positive mounds or compact rubble concentrations;
- spatial arrangements compatible with buildings around a central court.

A feature is retained as evidence only when it remains legible across more than one illumination direction or relief scale and is not better explained by drainage, roads, modern grading, vegetation gaps, or raster interpolation.

The historical count of eleven chimneys is a comparison target, not a detector quota. The pipeline must not manufacture eleven symbols merely because the written source reports eleven remains.

## Paired-plate design

Both panels use identical crop, orientation, scale, and base terrain so differences represent annotation rather than changed visualization.

### Left — LiDAR evidence

- multidirectional hillshade with restrained local-relief color;
- stable measured anomalies outlined in cyan;
- labels limited to observed geomorphic form, such as `linear rise`, `rectangular depression`, or `compact mound`;
- no reconstructed walls, buildings, or chimney identities.

### Right — interpretive reconstruction

- same terrain base at the same contrast and extent;
- amber reconstruction lines and translucent footprints;
- published plan geometry used when a citable plan is available;
- otherwise, a schematic stockade/building/court arrangement constrained by observed anomalies and the historical description;
- inferred chimney locations distinguished from LiDAR-observed compact mounds;
- an in-panel label stating `candidate reconstruction — not excavation confirmed`.

### Shared map elements

- title: `Old Bow Fort (Peagan Post) — LiDAR foundation survey`;
- north arrow and metric scale bar;
- approved geographic anchor;
- LiDAR project, acquisition year, density, and DTM resolution;
- cyan for evidence and amber for interpretation;
- dark `#0d1117` background;
- compact source/caveat footer readable at README display width.

## README integration

The README section will present the map as a candidate interpretation. It will explain:

- that the site anchor comes from historical research placing the post at Old Fort Creek;
- that LiDAR removes canopy and broad slope but does not identify cultural origin by itself;
- which anomalies are directly visible and which lines are reconstructed;
- whether a published plan was available;
- that confirmation requires comparison with archaeological survey or excavation records.

The section will cite public sources for the post's history and reported ruins. It will not promote the result to `confirmed` solely because the reconstruction resembles the terrain.

## Failure handling

- **No public point-cloud coverage:** document the verified coverage gap and do not substitute a lower-resolution DEM while calling it LiDAR.
- **Window crosses tile boundaries:** read every intersecting COPC tile and merge only the requested crop.
- **Low ground density:** increase DTM cell size and state the effective resolution on the map.
- **Modern disturbance dominates:** show it in the evidence panel, label the ambiguity, and reduce or omit reconstruction rather than forcing a fort outline.
- **No citable historical plan:** publish a clearly schematic right panel based on the textual description.
- **Anchor and terrain disagree:** expand the context window, report the discrepancy, and avoid moving the site silently.

## Verification

Before publication:

1. Confirm the geographic-to-UTM transformation and that the approved anchor falls inside the extracted point-cloud bounds.
2. Record tile URLs, CRS, point count, total density, ground fraction, and acquisition metadata.
3. Confirm candidate anomalies survive at least two relief scales or illumination configurations.
4. Compare the evidence panel against a plain hillshade and the raw ground-point splat to detect interpolation artifacts.
5. Check north arrow, scale bar, panel extents, coordinate label, and source footer.
6. Inspect the final PNG at full size and at README display width.
7. Run PNG metadata verification after stamping the Google Earth URL.
8. Run relevant pipeline tests and a README link/image-path check.

## Acceptance criteria

The work is complete when:

- current public LiDAR coverage has been queried and the selected source is recorded;
- the site silo can be rebuilt from recorded inputs;
- the paired plate cleanly distinguishes observed evidence from interpretation;
- no unsupported wall, building, or chimney is presented as a confirmed foundation;
- the README contains the public map, exact approved anchor, methods, caveat, and public sources;
- the final image follows the repository's visual and Google Earth metadata contracts;
- verification results are recorded and the rendered artifact has been visually inspected.

## Non-goals

- Declaring the fort archaeologically confirmed from LiDAR alone.
- Publishing unrelated sensitive archaeological features found in the wider crop.
- Building a generalized automatic fort-reconstruction system.
- Replacing the existing per-site silo or terrain-rendering pipeline.
