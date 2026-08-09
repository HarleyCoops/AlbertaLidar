# Old Bow Fort Evidence Atlas Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publish and deploy a reproducible Old Bow Fort forensic atlas that presents F1 as the leading LiDAR candidate while integrating verified Palliser, Hector, Macleod, and owner-research evidence.

**Architecture:** A canonical JSON evidence manifest separates sources, observations, derived coordinate tests, LiDAR measurements, and interpretation. The existing site renderer produces neutral measured terrain; a new atlas renderer composes five deterministic public plates from that terrain, curated archival crops, and official topographic context. README and root-gallery copy consume the same verdict and artifact set, then the pushed `main` branch deploys through the repository's existing GitHub Pages workflow.

**Tech Stack:** Python 3, NumPy, SciPy, Matplotlib, Pillow, PyProj, existing NRCan LiDAR silo, Google Drive source connector, HTML/CSS, Vite, unittest/pytest, GitHub Pages.

## Global Constraints

- Work directly on `main`; do not create a git worktree.
- Public verdict: `leading candidate`; never `confirmed Old Bow Fort`.
- Cyan `#00e5ff` means measured evidence; amber `#ffd166` means interpretation.
- Do not manufacture eleven chimney matches or a missing archaeological plan.
- Attribute Palliser calculations separately from Hector handwriting.
- The Nesbitt coordinate must read `reported in the owner's research notes` until the original 1971 record is directly inspected.
- Complete private PDFs remain in Drive; commit only necessary, provenance-recorded crops whose publication rights are supportable.
- Preserve Treaty 7 and Iyarhe Nakoda stewardship language and do not expose unrelated sensitive features.
- Every located PNG must carry the existing Google Earth metadata.

## File Structure

- Create `data/old_bow_fort_evidence.json`: canonical source, coordinate, claim, LiDAR, and artifact manifest.
- Create `pipeline/21_old_bow_fort_atlas.py`: coordinate helpers, evidence validation, topographic context, and five deterministic atlas renderers.
- Create `tests/test_old_bow_fort_atlas.py`: manifest, coordinate, rendering, provenance, and artifact contract tests.
- Create `docs/images/sources/old_bow_fort/`: curated archival page crops and a machine-readable provenance sidecar.
- Modify `pipeline/20_old_bow_fort_map.py`: remove the rejected-candidate conclusion and emit neutral measured terrain metadata.
- Modify `tests/test_old_bow_fort_map.py`: test the leading-candidate and modern-control contract.
- Modify `data/old_bow_fort_lidar_map.json`: regenerated technical map manifest.
- Modify `docs/images/old_bow_fort_lidar_foundations.png`: regenerated neutral evidence plate.
- Create five public atlas PNGs under `docs/images/`.
- Modify `pipeline/08_earth_links.py`: register the five located Old Bow artifacts.
- Modify `README.md`: replace the rejected section with the forensic atlas feature.
- Modify `index.html`: replace the rejected gallery entry and use the new close-up hero.

---

### Task 1: Canonical Evidence Manifest and Coordinate Contract

**Files:**
- Create: `data/old_bow_fort_evidence.json`
- Create: `pipeline/21_old_bow_fort_atlas.py`
- Create: `tests/test_old_bow_fort_atlas.py`
- Modify: `docs/superpowers/plans/2026-08-08-old-bow-fort-evidence-atlas.md`

**Interfaces:**
- Produces: `load_evidence(path: Path) -> dict`
- Produces: `dms_to_decimal(degrees: int, minutes: int, seconds: float, hemisphere: str) -> float`
- Produces: `geodesic_distance_m(a: Sequence[float], b: Sequence[float]) -> float`
- Produces: `validate_evidence(evidence: dict) -> None`
- Produces manifest keys: `verdict`, `coordinates`, `sources`, `observations`, `lidar`, `modern_land_use`, `artifacts`

- [ ] **Step 1: Write failing coordinate and schema tests**

```python
import copy

def test_nesbitt_reported_coordinate_converges_on_f1():
    evidence = atlas.load_evidence(ROOT / "data" / "old_bow_fort_evidence.json")
    assert round(evidence["coordinates"]["nesbitt_to_f1_m"]) == 13
    assert evidence["verdict"]["status"] == "leading candidate"

def test_manifest_rejects_unqualified_nesbitt_claim():
    evidence = copy.deepcopy(
        atlas.load_evidence(ROOT / "data" / "old_bow_fort_evidence.json")
    )
    evidence["coordinates"]["nesbitt_reported"]["qualification"] = "confirmed excavation coordinate"
    with pytest.raises(ValueError, match="owner's research notes"):
        atlas.validate_evidence(evidence)
```

- [ ] **Step 2: Run the focused tests and verify failure**

Run: `python -m pytest tests/test_old_bow_fort_atlas.py -q`

Expected: FAIL because the module and manifest do not exist.

- [ ] **Step 3: Implement coordinate helpers and strict evidence validation**

Use `pyproj.Geod(ellps="WGS84").inv()` for distance. Validate exact allowed evidence statuses, required source IDs, the `leading candidate` verdict, the owner-research qualification, artifact names, and source/page/provenance fields.

- [ ] **Step 4: Add the canonical evidence records**

Record:

```json
{
  "palliser_final": [51.15, -115.0727777778],
  "palliser_individual": [51.15, -115.1333333333],
  "nesbitt_reported": [51.1430555556, -114.9947222222],
  "f1_candidate": [51.143114, -114.994567]
}
```

Include the exact Drive IDs and statuses from the approved design, the 12.66 m/5.53 km/9.74 km WGS84 geodesic comparisons, Macleod morphology observations, expedition chronology, LiDAR metadata, campsite-label discrepancy, claim vocabulary, and five artifact paths.

- [ ] **Step 5: Run focused tests and validate JSON parsing**

Run: `python -m pytest tests/test_old_bow_fort_atlas.py -q`

Expected: PASS for coordinate and schema tests.

- [ ] **Step 6: Commit the evidence foundation**

```powershell
git add data/old_bow_fort_evidence.json pipeline/21_old_bow_fort_atlas.py tests/test_old_bow_fort_atlas.py docs/superpowers/plans/2026-08-08-old-bow-fort-evidence-atlas.md
git commit -m "feat: establish Old Bow Fort evidence manifest"
```

### Task 2: Correct the Existing Terrain Renderer

**Files:**
- Modify: `pipeline/20_old_bow_fort_map.py`
- Modify: `tests/test_old_bow_fort_map.py`
- Modify: `data/old_bow_fort_lidar_map.json`
- Modify: `docs/images/old_bow_fort_lidar_foundations.png`

**Interfaces:**
- Consumes: canonical verdict and campsite control from `data/old_bow_fort_evidence.json`
- Produces: neutral paired plate and technical manifest with `status: leading candidate`
- Preserves: `stable_anomaly_mask(lrms: np.ndarray, threshold_m: float = 0.12, min_scales: int = 2) -> np.ndarray`
- Preserves: `render_paired_plate(dem: np.ndarray, stable_mask: np.ndarray, reconstruction: dict, output_path: Path, resolution_m: float, title: str) -> dict`
- Preserves: `build_map_from_slice(slice_path: Path, output_path: Path, manifest_path: Path, crop_bounds_local: tuple[float, float, float, float], reconstruction: dict, resolution_m: float = 0.2, coarse_scales_m: tuple[float, ...] = (6.0, 9.0, 12.0), threshold_m: float = 0.12) -> dict`

- [ ] **Step 1: Replace the rejection test with the leading-candidate control test**

```python
def test_build_map_from_slice_preserves_candidate_and_modern_control(tmp_path):
    yy, xx = np.mgrid[0:25:0.5, 0:25:0.5]
    zz = 100 + 0.01 * xx - 0.35 * np.exp(-((xx - 13) ** 2 + (yy - 12) ** 2) / 3)
    source = tmp_path / "slice.npz"
    np.savez_compressed(
        source,
        xyz=np.column_stack([xx.ravel(), yy.ravel(), zz.ravel()]).astype(np.float32),
        cls=np.full(xx.size, 2, dtype=np.uint8),
        origin=np.array([640000.0, 5667000.0]),
        epsg=np.int32(2955),
    )
    manifest = mapper.build_map_from_slice(
        source,
        tmp_path / "old_bow.png",
        tmp_path / "old_bow.json",
        crop_bounds_local=(0, 25, 0, 25),
        reconstruction={"enclosure": [], "building_footprints": []},
        resolution_m=0.5,
        coarse_scales_m=(3, 5, 7),
        threshold_m=0.08,
    )
    assert manifest["status"] == "leading candidate"
    assert manifest["modern_land_use_check"]["closest_campsite"] == "F1"
    assert "archaeological origin not confirmed" in manifest["caveat"]
```

- [ ] **Step 2: Run the Old Bow map tests and verify the new assertion fails**

Run: `python -m pytest tests/test_old_bow_fort_map.py -q`

Expected: FAIL because the current renderer emits `rejected`.

- [ ] **Step 3: Remove stale rejection language and revise the plate**

Set the default title to `Old Bow Fort F1 - measured LiDAR and candidate interpretation`, the right title to `TEXT-CONSTRAINED INTERPRETATION`, and the footer to `Cyan = measured relief | Amber = interpretation | archaeological origin not confirmed`. Read verdict/control copy from the canonical manifest in the script entry point.

- [ ] **Step 4: Rebuild the technical plate and manifest**

Run: `python pipeline/20_old_bow_fort_map.py`

Expected: regenerated PNG and JSON with `leading candidate`, no false-positive conclusion, and unchanged source/crop metrics.

- [ ] **Step 5: Run map tests and visually inspect the plate**

Run: `python -m pytest tests/test_old_bow_fort_map.py -q`

Inspect: `docs/images/old_bow_fort_lidar_foundations.png` at original resolution.

- [ ] **Step 6: Commit the corrected terrain contract**

```powershell
git add pipeline/20_old_bow_fort_map.py tests/test_old_bow_fort_map.py data/old_bow_fort_lidar_map.json docs/images/old_bow_fort_lidar_foundations.png
git commit -m "fix: restore Old Bow Fort F1 candidate status"
```

### Task 3: Curate Archival Source Crops and Provenance

**Files:**
- Create: `docs/images/sources/old_bow_fort/provenance.json`
- Create: selected PNG/JPEG crops under `docs/images/sources/old_bow_fort/`
- Modify: `data/old_bow_fort_evidence.json`
- Modify: `tests/test_old_bow_fort_atlas.py`

**Interfaces:**
- Consumes: canonical Drive IDs from the evidence manifest
- Produces: `archival_assets` entries with `path`, `source_id`, `title`, `page`, `crop_role`, `rights`, `transcription`, `inspection_status`
- Produces minimum roles: `palliser_coordinate`, `hector_arrival`, `hector_departure`, `macleod_description`

- [ ] **Step 1: Add failing provenance tests**

```python
def test_archival_assets_are_inspected_and_traceable():
    evidence = atlas.load_evidence(EVIDENCE_PATH)
    for role in ("palliser_coordinate", "hector_arrival", "hector_departure", "macleod_description"):
        asset = evidence["archival_assets"][role]
        assert asset["display_mode"] in {"crop", "transcription"}
        if asset["display_mode"] == "crop":
            assert (ROOT / asset["path"]).is_file()
        else:
            assert len(asset["transcription"]) >= 20
        assert asset["inspection_status"] == "page-confirmed"
        assert asset["source_id"]
        assert asset["page"]
        assert asset["rights"]
```

- [ ] **Step 2: Run the provenance test and verify failure**

Run: `python -m pytest tests/test_old_bow_fort_atlas.py -q`

Expected: FAIL because archival assets are absent.

- [ ] **Step 3: Fetch canonical source files and inspect relevant pages**

Use Google Drive canonical IDs. Render candidate PDF pages with the repository PDF tooling, compare each crop with its source, and record exact page labels. If no publishable Hector arrival/departure scan is present, use a verified itinerary crop for the event and keep the role/status accurate.

- [ ] **Step 4: Create minimal publication crops**

Preserve original marks and page texture. Crop only the coordinate work, event lines, and Macleod passage/plan evidence needed by the atlas. Do not commit complete PDFs.

- [ ] **Step 5: Write provenance records and update the evidence manifest**

For uncertain rights, omit the crop and configure the renderer to use the verified transcription instead. Resolve the `F1`/`F13` discrepancy against dated campground schematics or record it as unresolved audit metadata while using the user's current `F1` instruction.

- [ ] **Step 6: Run provenance tests and inspect every crop**

Run: `python -m pytest tests/test_old_bow_fort_atlas.py -q`

Expected: PASS, with each committed crop directly traceable.

- [ ] **Step 7: Commit the curated archive layer**

```powershell
git add docs/images/sources/old_bow_fort data/old_bow_fort_evidence.json tests/test_old_bow_fort_atlas.py
git commit -m "feat: curate Old Bow Fort archival evidence"
```

### Task 4: Render the Five-Part Evidence Atlas

**Files:**
- Modify: `pipeline/21_old_bow_fort_atlas.py`
- Modify: `tests/test_old_bow_fort_atlas.py`
- Create: `docs/images/old_bow_fort_evidence_hero.png`
- Create: `docs/images/old_bow_fort_coordinate_convergence.png`
- Create: `docs/images/old_bow_fort_archaeology_match.png`
- Create: `docs/images/old_bow_fort_august_1858.png`
- Create: `docs/images/old_bow_fort_f1_control.png`

**Interfaces:**
- Produces: `build_terrain_context(slice_path: Path, evidence: dict) -> TerrainContext`
- Produces: `render_evidence_hero(context: TerrainContext, evidence: dict, assets: dict, output_path: Path) -> dict`
- Produces: `render_coordinate_convergence(context: TerrainContext, evidence: dict, output_path: Path) -> dict`
- Produces: `render_archaeology_match(context: TerrainContext, evidence: dict, output_path: Path) -> dict`
- Produces: `render_august_chronology(evidence: dict, assets: dict, output_path: Path) -> dict`
- Produces: `render_f1_control(context: TerrainContext, evidence: dict, output_path: Path) -> dict`
- Produces: `build_atlas(repo_root: Path, output_root: Path | None = None) -> list[dict]`

- [ ] **Step 1: Write failing artifact-contract tests**

```python
def test_build_atlas_emits_five_nonblank_artifacts(tmp_path):
    records = atlas.build_atlas(ROOT, output_root=tmp_path)
    assert {record["role"] for record in records} == {
        "hero", "coordinates", "archaeology", "chronology", "modern_control"
    }
    for record in records:
        image = np.asarray(Image.open(record["path"]).convert("RGB"))
        assert image.shape[1] >= 1800
        assert image.std() > 12
```

- [ ] **Step 2: Run the atlas tests and verify failure**

Run: `python -m pytest tests/test_old_bow_fort_atlas.py -q`

Expected: FAIL because render functions are not implemented.

- [ ] **Step 3: Implement shared terrain and visual helpers**

Create a dataclass carrying DEM, hillshade, LRM stack, stable mask, crop extent, WGS84/UTM transforms, and source metrics. Centralize north arrow, scale bar, source footer, cyan/amber legends, archival inset, and output validation.

- [ ] **Step 4: Implement the evidence hero and archaeology plate**

The hero keeps terrain dominant and uses archival fragments only at the margins. The archaeology plate scores stockade shape, court, entrance, southwest bastion, building arrangement, chimney-scale mounds, and measured extent. It must report detected counts rather than drawing eleven markers.

- [ ] **Step 5: Implement coordinate, chronology, and modern-control plates**

Use official river/creek/topographic context available in the repository or fetched from an authoritative public service. Show both Palliser results, the owner-reported Nesbitt point, F1, and the three tested distances. Keep F1 campground geometry translucent and uncertainty-labeled.

- [ ] **Step 6: Generate all artifacts and run contract tests**

Run: `python pipeline/21_old_bow_fort_atlas.py`

Run: `python -m pytest tests/test_old_bow_fort_atlas.py -q`

Expected: five deterministic, nonblank, minimum-1800-pixel-wide PNGs and passing tests.

- [ ] **Step 7: Inspect all five artifacts and revise visual defects**

Check exact source labels, no text overlap, cyan/amber meaning, readable mobile-scale labels, north/scale accuracy, and no unsupported fort geometry.

- [ ] **Step 8: Commit the atlas renderer and outputs**

```powershell
git add pipeline/21_old_bow_fort_atlas.py tests/test_old_bow_fort_atlas.py docs/images/old_bow_fort_*.png data/old_bow_fort_evidence.json
git commit -m "feat: render Old Bow Fort evidence atlas"
```

### Task 5: Integrate README, Gallery, and Location Metadata

**Files:**
- Modify: `README.md`
- Modify: `index.html`
- Modify: `pipeline/08_earth_links.py`
- Modify: `tests/test_old_bow_fort_atlas.py`

**Interfaces:**
- Consumes: artifact paths and approved wording from `data/old_bow_fort_evidence.json`
- Produces: current README section and root-gallery entry with no stale rejection state

- [ ] **Step 1: Add failing public-integration tests**

```python
def test_public_copy_uses_leading_candidate_and_all_artifacts():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    page = (ROOT / "index.html").read_text(encoding="utf-8")
    assert "leading candidate" in readme.lower()
    assert "old_bow_fort_evidence_hero.png" in readme
    assert "old_bow_fort_evidence_hero.png" in page
    assert "campground false positive" not in readme.lower()
    assert "campground false positive" not in page.lower()
```

- [ ] **Step 2: Run the integration test and verify failure**

Run: `python -m pytest tests/test_old_bow_fort_atlas.py -q`

Expected: FAIL on stale README/gallery wording and missing artifacts.

- [ ] **Step 3: Rewrite the README Old Bow Fort feature**

Lead with the hero, state the approximately 13 m owner-reported coordinate convergence, separate Palliser/Hector attribution, summarize Macleod morphology, explain the F1 modern control, link the supporting plates, and retain stewardship/uncertainty language.

- [ ] **Step 4: Update the root findings gallery**

Use the new close-up hero, `leading candidate` status, concise evidence summary, and links to supporting images. Remove current-state `rejected`/`superseded` copy without deleting historical audit artifacts from git history.

- [ ] **Step 5: Register and stamp Google Earth metadata**

Add all five artifact coordinates to `pipeline/08_earth_links.py`, run the script, and verify Pillow reports the expected `GoogleEarthURL` value for each located PNG.

- [ ] **Step 6: Run integration tests and Vite build**

Run: `python -m pytest tests/test_old_bow_fort_atlas.py -q`

Run: `npm run build`

Expected: PASS and successful production build.

- [ ] **Step 7: Commit public integration**

```powershell
git add README.md index.html pipeline/08_earth_links.py docs/images/old_bow_fort_*.png tests/test_old_bow_fort_atlas.py
git commit -m "docs: publish Old Bow Fort evidence atlas"
```

### Task 6: Completion Audit, Push, and Deployment

**Files:**
- Verify all changed files
- Modify only defects discovered by the audit

**Interfaces:**
- Produces: green local verification, pushed `main`, and successful GitHub Pages deployment for the pushed commit

- [ ] **Step 1: Run the complete Python test suite**

Run: `python -m pytest -q`

Expected: all tests pass.

- [ ] **Step 2: Run build and repository consistency checks**

```powershell
npm run build
git diff --check
git status --short
Select-String -Path README.md,index.html,data\*.json,pipeline\*.py -Pattern "rejected campground false positive|superseded footprint" -CaseSensitive:$false
```

Expected: build succeeds, diff check is clean, only intentional changes exist, and no stale current-state rejection wording remains.

- [ ] **Step 3: Visually verify desktop and mobile output**

Start Vite on an available local port, capture desktop and mobile screenshots with Playwright, and verify the hero is nonblank, correctly framed, text does not overlap, and all artifact links load.

- [ ] **Step 4: Run requirement-by-requirement completion audit**

Check every acceptance criterion in `docs/superpowers/specs/2026-08-08-old-bow-fort-evidence-atlas-design.md` against the manifest, files, test output, image inspection, README, gallery, metadata, and deployment state. Fix any unproven item before continuing.

- [ ] **Step 5: Commit audit fixes if required**

```powershell
git add -- README.md index.html data/old_bow_fort_evidence.json data/old_bow_fort_lidar_map.json pipeline/08_earth_links.py pipeline/20_old_bow_fort_map.py pipeline/21_old_bow_fort_atlas.py tests/test_old_bow_fort_map.py tests/test_old_bow_fort_atlas.py docs/images/old_bow_fort_*.png docs/images/sources/old_bow_fort
git commit -m "fix: complete Old Bow Fort atlas verification"
```

Skip this commit when no audit defects exist.

- [ ] **Step 6: Push `main`**

Run: `git push origin main`

Expected: remote `main` points at the fully verified local `HEAD`.

- [ ] **Step 7: Verify deployment**

Use GitHub Actions/Pages state to confirm the workflow for the pushed commit succeeds. Open the deployed site and verify the Old Bow hero and supporting artifacts return successfully.

- [ ] **Step 8: Mark the goal complete only after deployment evidence is current**

Record the pushed commit, deployment URL, successful workflow, test totals, build result, and visual checks in the final report.
