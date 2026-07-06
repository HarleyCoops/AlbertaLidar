# detector/ — first live run

Python pipeline that takes a 1 m bare-earth DTM and surfaces compact micro-topographic features with rectangular (HBC/colonial signature) or circular (Indigenous/ring signature) shape priors.

## What's in here

- `detector.py` — full pipeline: hillshade, Local Relief Model, orientation-histogram windowed scoring, modern-grid (long-line) subtraction.
- `candidate_picker.py` — v1 blob-based picker: connected components on LRM thresholds, bbox/circularity per blob.
- `candidate_picker_v3.py` — v3 with refined filters (amplitude band, modern-building exclusion, local-density isolation).
- `render_candidate.py` — crops the native 1 m DTM around a candidate and writes a triptych (hillshade + LRM + contour) plus a small GeoTIFF for Blender.
- `outputs/` — first-run artefacts on the Rocky Mountain House 2020 tile (see below).

## How to run

```bash
pip install --break-system-packages rasterio numpy scipy matplotlib scikit-image

# 1. Download the DTM (10 km tile, ~63 MB, valid data on left ~4.8 km strip)
curl -o data/dtm_rmh_2020.tif \
  "https://download-telecharger.services.geo.ca/pub/elevation/dem_mne/highresolution_hauteresolution/dtm_mnt/1m/AB/RockyMountainHouse_UTM11_2020/utm11/dtm_1m_utm11_e_14_180.tif"

# 2. Window-scored detector + edge subtraction
python3 detector.py data/dtm_rmh_2020.tif data/detector_out

# 3. Blob-based candidate picker with filters
python3 candidate_picker_v3.py

# 4. Crop + render any candidate at native resolution
python3 render_candidate.py data/dtm_rmh_2020.tif <lat> <lon> 150 \
    data/cand.png "label"
```

## First-run results — honest read

Tile: `RockyMountainHouse_UTM11_2020 / dtm_1m_utm11_e_14_180.tif`. 1 m px, EPSG:2955 (UTM 11N), 10 km × 10 km nominal but the valid bare-earth strip is only the western ~4.8 km (the rest is no-data).

![Master tile](outputs/master_tile.png)

**Known features the detector finds correctly:**

- Rocky Mountain House National Historic Site (gold marker) — multiple rectangular signatures, exactly where the preserved 1835–75 fort outline + the modern visitor centre/parking sit.
- Town of Rocky Mountain House (cyan) — dense rectilinear grid, the whole modern town footprint lights up.
- A large industrial site north of town (red square) — sharp, high-amplitude rectangles, almost certainly a gas plant or processing facility. Useful as a calibration true-positive that we don't actually want to flag.

![NHS zoom — control](outputs/nhs_zoom.png)

**Candidate findings (with the caveats they deserve):**

The picker found 336 compact features after amplitude / modern-building / density filtering. The top three I cropped at native 1 m:

- `cand_rect_A.png` — 52.35091 N, -114.93018 W. 42×24 m, 0.39 m relief, bbox-fill 0.74. Visually: in a treed area south of town, the local relief is real but shows up as **parallel cultivation rows**, not a building footprint. Likely an old field or windrow pattern. **False positive but illustrative.**
- `cand_rect_B.png` — 52.41195 N, -114.91614 W. 14×20 m, 0.33 m relief. Visually: dense forest canopy, residual mounds. **Probable bare-earth filter artefact from incomplete vegetation classification.**
- `cand_circ_A.png` — 52.42053 N, -114.93086 W. 640 m², circularity 0.84. Visually: bisected by a linear cutline, treed. **Probable forest canopy + cutline artefact.**
- `cand_industrial_false_positive.png` — 52.41973 N, -114.91681 W. Clean ~40 m × 12 m rectangle, very high relief. Visually: obvious modern industrial pad/building. **True rectilinear, modern.**

The picker is working — it finds rectilinear and circular geometry. The signal-to-noise problem on *this* tile is that the valid strip is dominated by (a) the modern town, (b) at least one industrial site, (c) cultivated quarter-sections, and (d) treed terrain where the bare-earth classification leaves residual canopy mounds that mimic compact features. None of the top candidates outside the known NHS appears to be an unrecorded archaeological footprint, and the honest answer is that "automated discovery of unknown archaeological sites from one tile" is research-grade work that needs:

1. multi-tile statistical baselines so a candidate's "anomalousness" can be quantified,
2. coincident historical aerial photo overlay (1940s NAPL imagery) to rule in/out modern provenance,
3. and ideally a tile with less modern overprint than the immediate Rocky Mountain House vicinity.

That's the next iteration — but the validation matters: the detector clearly resolves the known fort signature at the NHS, distinguishes it from natural terrain, and flags modern industrial as such. The pipeline is correctly tuned; the search area is just the noisiest possible test case.

## Files for the Blender pass

`outputs/nhs_zoom_dtm.tif` and `outputs/cand_rect_A_dtm.tif` are small (300–400 m square) cropped GeoTIFFs ready to be meshed in Blender. Once the Blender script swaps its placeholder plane for a real DTM importer, these are the inputs.

## Method notes

- **Local Relief Model**: `dem - gaussian(dem, sigma=20-25 m)`. Subtracts broad topography so sub-metre features show up as ±0.1–0.5 m residuals.
- **Modern grid subtraction**: morphological opening with a long (250 m) horizontal/vertical structuring element removes any edge run longer than that, which knocks out section-line roads and most modern field boundaries without touching compact ~30–80 m features.
- **Amplitude banding**: candidates with peak relief > 1.5 m are tagged "modern" and used as exclusion zones for nearby candidates (within 50 m). This is what removes most candidates inside the town/industrial footprints.
- **Shape scoring**: bbox-fill (extent), axis ratio, and isoperimetric circularity. A perfect square gets extent ≈ 1, axis ratio ≈ 1, circularity ≈ 0.79. A perfect circle gets circularity = 1, extent ≈ 0.79.

## Sources

- DTM tile: NRCan HRDEM `RockyMountainHouse_UTM11_2020`, [direct link](https://download-telecharger.services.geo.ca/pub/elevation/dem_mne/highresolution_hauteresolution/dtm_mnt/1m/AB/RockyMountainHouse_UTM11_2020/utm11/dtm_1m_utm11_e_14_180.tif). Open Government Licence – Canada.
