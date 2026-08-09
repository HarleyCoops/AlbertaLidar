# Old Bow Fort Evidence Atlas - Design

Date: 2026-08-08
Status: design approved; written specification awaiting user review

## Objective

Rebuild the repository's Old Bow Fort presentation as a reproducible forensic atlas that combines bare-earth LiDAR, archival field records, published descriptions, and modern land-use controls.

The public conclusion is intentionally bounded:

> The terrain feature at campground F1 is the leading Old Bow Fort candidate. Its archaeological origin is not confirmed.

The existing `rejected campground false positive` conclusion is superseded. The campsite overlap remains relevant evidence about modern disturbance, but it does not outweigh the close match between F1 and the archaeological coordinate reported in the owner's research notes.

## Decision Summary

The implementation will use a forensic-atlas structure with archival storytelling woven through it:

1. establish the August 1858 documentary chronology;
2. explain the Palliser coordinate observations and their historical error;
3. compare the recorded fort morphology with measured LiDAR relief;
4. show the convergence between the Nesbitt-derived coordinate and F1;
5. retain the campground as a visible alternative explanation and disturbance layer;
6. finish with a transparent evidence ladder and a `leading candidate` verdict.

The atlas must distinguish measured terrain, documentary evidence, derived analysis, and interpretation at every stage.

## Evidence Posture

### Supported public claims

- The Palliser expedition reached Old Bow Fort on August 7, 1858, remained there while preparing the mountain parties, and began branch departures on August 11.
- The described camp was on a level shelf a few hundred yards up the creek and approximately 90 feet above the Bow River.
- Palliser's Old Bow Fort calculation sheet records latitude `51 degrees 09 minutes N`, an individual longitude result of approximately `115 degrees 08 minutes W`, and a combined site result of `115 degrees 04 minutes 22 seconds W`.
- J. E. A. Macleod's 1931 field account describes eleven chimney ruins, a faint five-sided stockade, buildings facing a central court, an eastern entrance, and a southwest blockhouse or bastion.
- The owner's research notes report that Paul E. Nesbitt's 1971 archaeological notes place the ruins at `51 degrees 08 minutes 35 seconds N, 114 degrees 59 minutes 41 seconds W`.
- That reported coordinate is approximately 13 m from the current F1 LiDAR candidate center at `51.143114, -114.994567`.
- Public NRCan Upper Bow River 2015 LiDAR covers the candidate at approximately 19.7 returns per square metre overall; the current tight terrain crop contains approximately 7.5 ground returns per square metre.

### Required caveats

- The original Nesbitt 1971 notes or excavation plan have not yet been located as a directly inspectable Drive file. Until they are found, the coordinate must be described as reported in the owner's research notes.
- Palliser's astronomical result is evidence of the expedition's observation, not a precise modern site coordinate. The final published longitude lies about 5.5 km west of F1; the individual `115 degrees 08 minutes W` result lies about 9.7 km west.
- LiDAR measures surviving relief. It cannot identify cultural origin by itself.
- The campground road and pad may preserve, alter, cover, or imitate older relief. The overlap is a control to analyze, not an automatic disqualification.
- An older owner note identifies the central fort area as campsite `F13`, while the current repository crosswalk and the owner's current instruction identify `F1`. The implementation must verify whether this reflects a renamed campsite, a changed schematic, or an earlier transcription error before publishing a campsite label.
- The historical count of eleven chimneys is a comparison target, never a detector quota.

## Source Dossier

The implementation must use canonical copies where duplicate families exist. A source is `confirmed` only after its relevant page or text has been inspected.

| Source | Drive ID | Role | Current status |
|---|---|---|---|
| `The Palliser Papers Champlain society.pdf` | `1eh0onu0yUnxspN_xa92huE2vIUlDAxzt` | Published expedition corpus and Old Bow context | confirmed text |
| `Clean Palliser Math Old Bow Fort.pdf` | `1oT3arypAxobzaZwtKRSE4hrxBKtfZbug` | Old Bow latitude, lunar-distance work, and final longitude | confirmed text; page image required |
| `1863 Parliament Presentation.pdf` | `1x5RAWPHkayazjHRwqygR-oWaUttnRovq` | Parliamentary presentation context | cataloged |
| `1858 Hector Itinerary.pdf` | `1Y6aKGNQenc3dyipSp3j38WYuXuna0Bp3` | Route chronology beginning at Bow Fort | cataloged; page image required |
| `MS-0443-1 12 starts June 15, 1858 logbook kicking horse (1).pdf` | `1Tftif2b79TlNjWW14EzlYRHy_uORqOZj` | Original handwritten Hector logbook scan | cataloged; relevant pages required |
| `Hector_1859-09_raw.md` | `1ko7tHVHyoL8QLSdYdunY63T3WwaiV-E_` | Searchable journal transcription with editorial notes | cataloged |
| `sim_canadian-historical-review_1931-12_12_4.pdf` | `1fZYvLF9IFfuxifizir4Bi9AnhJ9q0lp7` | Macleod's 1931 description of the visible ruins | confirmed text; article pages required |
| `Macleod Piegan Post 1943.pdf` | `1c51HUE3eIeMNS974wGW8W3sixqLPoOxZ` | Post history and coordinate repetition | confirmed text |
| `old bow fort notes` | `1sJJnVSTv4NTKxhQnhdz38BCHBHRLCmd_bNKV22WM2jc` | Owner's research synthesis and source leads | confirmed owner research |
| `original grant application text` | `18iGngBPVqz0ph1jezJ9qj3DoF4cg4bj3fOeHDikOnZU` | Owner's Nesbitt-derived coordinate and navigation-error analysis | confirmed owner research |
| `Palliser Feature Final 08.14.24 erasmus correct` | `1mSn4VvlV3NXRHNA4DAqfv63SkOW8iyyZVFPFVJakf5I` | Owner's long-form narrative and archival image captions | confirmed owner narrative |
| `PalliserFolder Archive Index` | `10Cp8FgvhuVbjp6Zh9AFZ0vdidioT1-5nQPdBAZ7gr-M` | Canonical IDs, duplicate families, and fact crosswalk | confirmed index |
| `October2024OldBowFort.pdf` | `104_a2ow1u7M1z0nYdmICSqAuKRmqS7pG` | Extracted expedition narrative around Old Bow Fort | confirmed text |

The original Nesbitt record remains `unresolved`. Discovery continues during implementation, but its absence does not block publication if the reported-coordinate wording is retained.

## Evidence Data Model

A new canonical manifest, `data/old_bow_fort_evidence.json`, will hold the evidence used by renderers and public copy. It will contain:

- source records with title, Drive ID, author, date, page, rights note, and inspection status;
- quoted or transcribed observations with source references;
- geographic observations in both original notation and WGS84;
- derived distances with method and units;
- LiDAR source metadata and crop bounds;
- feature observations with geometry, scale stability, and interpretation status;
- competing modern-land-use observations;
- the public verdict and required caveat text.

The existing `data/old_bow_fort_lidar_map.json` remains a generated render manifest. It will no longer be the authority for the candidate's evidentiary status.

Required evidence statuses are:

- `primary-confirmed`: relevant primary page directly inspected;
- `published-account`: relevant published description directly inspected;
- `owner-derived`: analysis or transcription in the owner's research files;
- `measured`: computed from LiDAR or geographic coordinates;
- `interpretive`: a proposed historical identification;
- `unresolved`: source or attribution not yet verified.

## Processing Architecture

The existing per-site silo and terrain methods remain authoritative for point-cloud processing.

1. `sites/old_bow_fort/slice.npz` supplies the existing 500 m point-cloud crop in EPSG:2955.
2. The current DTM, multidirectional hillshade, and 6/9/12 m local-relief methods are reused.
3. `pipeline/20_old_bow_fort_map.py` is corrected so it emits measured terrain and neutral technical metadata without the rejected-candidate conclusion.
4. A focused `pipeline/21_old_bow_fort_atlas.py` reads the canonical evidence manifest and composes the public atlas plates.
5. Archival crops are stored under `docs/images/sources/old_bow_fort/`; complete source PDFs remain in Drive and are not committed.
6. `pipeline/08_earth_links.py` stamps the located final PNGs with the existing Google Earth metadata contract.

The atlas renderer must be deterministic. Text, coordinates, labels, crop extents, colors, and source references come from structured inputs rather than ad hoc drawing edits.

## Archival Asset Rules

- Use authentic source scans; do not generate imitation handwriting, documents, maps, or seals.
- Commit only the minimum crop needed for the visual argument.
- Record the source ID, page, crop description, and rights/provenance note in the evidence manifest.
- Preserve handwriting and page texture without aggressive cleanup that could alter marks.
- Pair difficult handwriting with a short verified transcription. Mark uncertain readings with brackets.
- If image rights are unclear, use a short transcription and citation instead of committing the scan.
- Do not describe a source as read when only its title or metadata has been found.

## Visual System

The atlas keeps the repository's dark `#0d1117` field language. Cyan `#00e5ff` denotes measured evidence; amber `#ffd166` denotes interpretation. Archival paper and ink provide a restrained neutral contrast rather than becoming the dominant palette.

All plates use stable dimensions, a metric scale, a north arrow, compact source labels, and text sized for README display. No element may imply that an interpretive line is a measured wall.

### 1. Evidence hero

Proposed output: `docs/images/old_bow_fort_evidence_hero.png`

- close oblique or plan-oblique bare-earth rendering centered on F1;
- measured relief remains visually dominant;
- cyan outlines show multi-scale-stable relief only;
- amber lines show a cautious, text-constrained fort interpretation;
- authentic Palliser and Hector fragments appear at the margins, with source labels;
- title identifies F1 as the leading candidate;
- footer states `LiDAR candidate - archaeological origin not confirmed`.

### 2. Coordinate convergence plate

Proposed output: `docs/images/old_bow_fort_coordinate_convergence.png`

- regional Bow River and Old Fort Creek context from official topographic data;
- Palliser's `115 degrees 08 minutes W` and `115 degrees 04 minutes 22 seconds W` results;
- Nesbitt coordinate as reported in owner research;
- F1 LiDAR center and approximately 13 m separation;
- error vectors and distances shown without implying modern GNSS precision for 1858 observations;
- creek, terrace, river, and route relationships visible at useful scales.

### 3. Archaeology match plate

Proposed output: `docs/images/old_bow_fort_archaeology_match.png`

- left: measured LiDAR relief and stable component outlines;
- right: the same crop with Macleod's textual morphology reconstructed as an interpretive diagram;
- explicit comparison rows for stockade shape, central court, entrance, southwest bastion, building arrangement, chimney count, and overall dimensions;
- detected chimney-scale mounds are counted from the data and may be fewer or more than eleven;
- the existing approximately 60 x 50 m rectangular overlay is not treated as ground truth;
- if a citable Nesbitt plan is found, a separately styled georeferenced plan fit may replace the text-constrained diagram.

### 4. August 1858 chronology

Proposed output: `docs/images/old_bow_fort_august_1858.png`

- August 7 arrival at Old Bow Fort;
- camp description and preparation period;
- August 11 branch departures;
- August 15-16 astronomical observations;
- cropped handwriting, itinerary, and calculation fragments tied to each event;
- attribution remains explicit so Palliser's calculations are not presented as Hector's handwriting.

### 5. Modern-land-use control

Proposed output: `docs/images/old_bow_fort_f1_control.png`

- same LiDAR base and coordinate frame as the archaeology plate;
- campground Loop F, estimated F1 pad center, and stated schematic uncertainty;
- measured relief shown beneath the modern layer;
- explanatory caption: overlap establishes a disturbance risk but does not establish feature age;
- no `false positive` language.

## Public Integration

### README

Replace the current rejected-candidate section with a new feature led by the evidence hero. The section will include:

- the `leading candidate` verdict;
- the approximately 13 m coordinate convergence;
- the Macleod morphology comparison;
- the Palliser/Hector chronology and coordinate-error explanation;
- the campsite control and remaining uncertainty;
- links to the coordinate and archaeology plates;
- public or repository-local source references;
- Treaty 7 and Iyarhe Nakoda stewardship acknowledgement.

### Root findings gallery

Update the Old Bow Fort gallery entry, summary, status, and image. The hero becomes the primary close-up image. The gallery must not retain stale `rejected` or `superseded` language.

The separate `docs/` field essay is outside this implementation unless the user explicitly extends scope after the README and root gallery are complete.

## Claim and Wording Contract

Approved labels:

- `leading candidate`
- `measured relief`
- `archaeological coordinate reported in owner research`
- `text-constrained interpretation`
- `modern disturbance control`
- `archaeological origin not confirmed`

Disallowed labels unless new excavation-grade evidence is obtained:

- `confirmed Old Bow Fort`
- `proven foundation`
- `exact chimney location`
- `campground false positive`
- `rejected candidate`

The repository must preserve the previous campsite cross-check in history or audit metadata, but public current-state copy must explain why it no longer controls the verdict.

## Error Handling

- **Primary Nesbitt record remains unavailable:** retain owner-reported wording and do not display a fabricated plan.
- **Archival page cannot be verified:** omit the scan crop and downgrade the claim status.
- **Rights are unclear:** use a short transcription and source citation without committing the image.
- **Coordinate notation is ambiguous:** preserve the original notation, document the conversion, and show all materially different results.
- **LiDAR feature is scale-unstable:** exclude it from cyan measured outlines and any morphology score.
- **Modern grading explains a feature:** mark the feature ambiguous or modern; do not use it as positive archaeological evidence.
- **Campground labels conflict:** compare dated campground schematics and road geometry; publish the verified current label and record the older `F13` reference in audit metadata.
- **Topographic data and LiDAR use different CRS:** transform through explicit EPSG definitions and test known control points.
- **Generated artifact is unreadable at README width:** simplify labels or split the plate rather than shrinking text below legibility.

## Testing and Verification

Automated checks will cover:

1. DMS-to-decimal conversion for every historical coordinate.
2. Geodesic separation between the reported Nesbitt coordinate and F1, expected to round to approximately 13 m.
3. The two Palliser-to-F1 distances and their labels.
4. Evidence-manifest schema, source IDs, page requirements, and allowed statuses.
5. Stable-feature filtering across local-relief scales.
6. Generated image existence, dimensions, and nonblank pixel variance.
7. Google Earth metadata on every located PNG.
8. README and root-gallery image paths.
9. A stale-wording scan for `rejected campground false positive`, `superseded footprint`, and equivalent current-state claims.

Manual verification will include:

- inspection of every used archival crop against its source page;
- side-by-side review of plain hillshade, LRM, ground splat, and annotated terrain;
- visual review of all plates at full resolution and README display width;
- desktop and mobile screenshots of the root gallery;
- confirmation that cyan and amber retain their evidence/interpretation meanings;
- review that no unrelated sensitive archaeological coordinates are exposed.

## Acceptance Criteria

The work is complete when:

- F1 is consistently represented as the leading candidate across data, README, and root gallery;
- the approximately 13 m coordinate alignment is reproducible and accurately qualified;
- the Palliser, Hector, Macleod, and owner-research evidence is traceable through exact source records;
- the five public plates are generated deterministically and visually inspected;
- the archaeology match does not force eleven chimneys or an unsupported plan;
- the campground is retained as a modern disturbance control rather than a rejection;
- the `F1`/`F13` label discrepancy is reconciled and documented;
- all relevant tests pass and no stale public rejection language remains;
- final located PNGs carry Google Earth metadata;
- stewardship and archaeological uncertainty language remains visible.

## Non-Goals

- Declaring Old Bow Fort archaeologically confirmed from LiDAR alone.
- Fabricating or visually reconstructing missing archival documents.
- Publishing complete private Drive documents or large source PDFs.
- Building a generalized archival content-management system.
- Reprocessing unrelated Alberta LiDAR sites.
- Updating the separate `docs/` long-form essay in this implementation.
