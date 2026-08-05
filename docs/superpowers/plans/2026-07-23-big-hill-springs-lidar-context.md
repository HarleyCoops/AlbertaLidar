# Big Hill Springs LiDAR Context Pack Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a reproducible, visually polished LiDAR terrain-context pack for Big Hill Springs Provincial Park without publishing the protected archaeological site's location.

**Architecture:** A standalone scout module downloads four public CanElevation COPC tiles, streams only a public park-wide crop into memory, and derives a ground DTM, multidirectional hillshade, local-relief models, slope, and drainage/crest context. It writes dark-theme PNG artifacts plus a provenance manifest; README copy presents documented history and terrain observations while explicitly separating them from archaeological confirmation.

**Tech Stack:** Python 3, laspy/lazrs, NumPy, SciPy, Matplotlib, Pillow, pyproj, unittest, NRCan CanElevation COPC.

## Global Constraints

- Use only public park-level coordinates; do not encode or publish the location of protected archaeological site EhPo-45.
- Describe terrain signals as context, not archaeological confirmation.
- Keep the Treaty stewardship note and advise reporting discoveries to park staff without disturbance.
- Keep raw `.laz`, `.npz`, and `.ply` products out of Git.
- Use the repository palette: `#0d1117` background, `#00e5ff` terrain/context annotations, `#ffd166` interpretation.
- Use EPSG:2955 for the zone-11 source data.
- Do not commit or push until the user requests it.

---

### Task 1: Terrain Derivation and Public-Safety Contract

**Files:**
- Create: `tests/test_big_hill_springs_scout.py`
- Create: `pipeline/19_big_hill_springs_scout.py`

**Interfaces:**
- Produces: `make_dem(points, bounds, resolution_m) -> tuple[np.ndarray, np.ndarray]`
- Produces: `derive_terrain_products(dem, resolution_m) -> dict[str, np.ndarray]`
- Produces: `validate_public_payload(payload) -> None`

- [x] **Step 1: Write failing synthetic-terrain tests**

```python
def test_derive_terrain_products_separates_trough_and_crest():
    scout = load_module()
    x = np.linspace(-1, 1, 121, dtype=np.float32)
    trough = np.abs(x)[None, :] * 6 + np.zeros((121, 1), dtype=np.float32)
    products = scout.derive_terrain_products(trough, 1.0)
    assert products["drainage_score"][:, 58:63].mean() > products["drainage_score"][:, :10].mean()

def test_public_payload_rejects_protected_site_coordinates():
    scout = load_module()
    with self.assertRaises(ValueError):
        scout.validate_public_payload({"protected_site_coordinates": [1, 2]})
```

- [x] **Step 2: Run tests and verify RED**

Run: `python -m unittest tests.test_big_hill_springs_scout -v`

Expected: failure because `pipeline/19_big_hill_springs_scout.py` does not exist.

- [x] **Step 3: Implement minimal terrain and safeguard functions**

Use nearest-filled ground-cell maxima for the DTM. Derive 8 m and 30 m local relief, multidirectional hillshade, slope, normalized drainage likelihood, and normalized crest likelihood. Recursively reject payload keys containing `protected_site`, `archaeological_coordinates`, or `ehpo_45_coordinates`.

- [x] **Step 4: Run focused tests and verify GREEN**

Run: `python -m unittest tests.test_big_hill_springs_scout -v`

Expected: all focused tests pass.

### Task 2: Streaming Crop, Renderers, and Manifest

**Files:**
- Modify: `pipeline/19_big_hill_springs_scout.py`
- Modify: `.gitignore`
- Test: `tests/test_big_hill_springs_scout.py`

**Interfaces:**
- Produces: `stream_crop(tile_paths, bounds) -> dict[str, np.ndarray]`
- Produces: `render_coverage`, `render_terrain`, `render_landforms`, and `render_hero`
- Produces: `build_public_manifest(...) -> dict`

- [x] **Step 1: Add a failing streaming-crop test**

Create two tiny LAS fixtures in a temporary directory, put points inside and outside the requested bounds, and assert that `stream_crop()` returns only in-bounds, non-noise points with preserved classification.

- [x] **Step 2: Run the focused test and verify RED**

Run: `python -m unittest tests.test_big_hill_springs_scout.BigHillSpringsScoutTests.test_stream_crop_filters_bounds_and_noise -v`

Expected: failure because `stream_crop` is undefined.

- [x] **Step 3: Implement streaming and renderers**

Read each LAS/COPC with `laspy.open(...).chunk_iterator(2_000_000)`. Render:

- `big_hill_springs_coverage.png`: public park context and the four source tile footprints.
- `big_hill_springs_terrain.png`: hillshade, 8 m LRM, and 30 m landform context.
- `big_hill_springs_landforms.png`: drainage/crest likelihood with restrained annotations.
- `big_hill_springs_hero.png`: close-up three-panel hero with title, source, and caveat.

Stamp every PNG with `Artifact`, `DataProduct`, `Caveat`, `GoogleEarthURL`, and public park-level coordinates. Write `data/big_hill_springs/big_hill_springs_scout.json` with tile URLs, point counts, ground density, processing parameters, official source links, and no protected-site coordinate fields.

- [x] **Step 4: Ignore regenerable raw products**

Add scoped patterns for `data/big_hill_springs/**/*.laz`, `*.npz`, and `*.ply`.

- [x] **Step 5: Run focused and full tests**

Run:

```powershell
python -m unittest tests.test_big_hill_springs_scout -v
python -m unittest discover -s tests -v
```

Expected: all tests pass.

### Task 3: Live Data Pull and Public Presentation

**Files:**
- Create: `data/big_hill_springs/big_hill_springs_scout.json`
- Create: `docs/images/big_hill_springs_coverage.png`
- Create: `docs/images/big_hill_springs_terrain.png`
- Create: `docs/images/big_hill_springs_landforms.png`
- Create: `docs/images/big_hill_springs_hero.png`
- Modify: `README.md`

**Interfaces:**
- Consumes: `pipeline/19_big_hill_springs_scout.py`
- Produces: park-wide context artifacts and README section.

- [x] **Step 1: Run the live scout**

Run: `python pipeline/19_big_hill_springs_scout.py`

Expected: four resumable downloads totalling approximately 589 MiB, a streamed crop, four PNGs, and one JSON manifest.

- [x] **Step 2: Inspect all PNGs**

Check that text is legible, panels are nonblank, local-relief color is not saturated, labels do not overlap, and the hero foregrounds actual terrain rather than explanatory cards.

- [x] **Step 3: Add the README section**

Lead with `big_hill_springs_hero.png`. State that the 1979 Alberta field report documented a protohistoric site and butchered bison remains in the valley, but do not map the site's location. Explain what LiDAR resolves: spring valley, terraces, modern trail disturbance, and historic-use context. State what it cannot resolve: buried deposits or cultural affiliation.

- [x] **Step 4: Verify metadata, manifest, and presentation**

Run:

```powershell
python -m py_compile pipeline/19_big_hill_springs_scout.py tests/test_big_hill_springs_scout.py
python -m unittest discover -s tests -v
git diff --check
```

Open every generated PNG and confirm the manifest contains no protected-site coordinate keys.

## Self-Review

- Spec coverage: four tiles, park-wide terrain, natural/modern/historic controls, provenance, public caveats, README, and protected-location withholding are all assigned.
- Placeholder scan: no deferred implementation steps or ambiguous outputs remain.
- Type consistency: test and implementation interfaces use the same function names and return types.
