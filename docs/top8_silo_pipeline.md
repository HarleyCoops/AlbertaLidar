# Top-8 Site Silo Pipeline

This pipeline builds repeatable per-site artifacts for the first eight entries
in `data/sites_ranked.json`, ranked by LiDAR density:

1. Paskapoo Slopes (Calgary)
2. Fort Calgary (NWMP 1875)
3. Fish Creek Park sites
4. Nose Hill tipi rings (Calgary)
5. Fort Whoop-Up
6. Fort Macleod (NWMP 1874)
7. Fort George (NWC, 1792)
8. Buckingham House (HBC, 1792)

The batch runner is `pipeline/11_build_top8_silos.py`. It deduplicates shared
tiles, downloads missing COPC LAZ files into `sites/_tiles/`, writes
`sites/top8_silo_manifest.json`, then delegates each site to
`pipeline/09_build_silo.py`.

Use a dry run first:

```bash
python pipeline/11_build_top8_silos.py --dry-run
```

Download all unique tiles:

```bash
python pipeline/11_build_top8_silos.py --download-only
```

Run stages one at a time when shell timeouts are a risk:

```bash
python pipeline/11_build_top8_silos.py --stage slice --skip-download
python pipeline/11_build_top8_silos.py --stage ply --skip-download
python pipeline/11_build_top8_silos.py --stage splat --skip-download
python pipeline/11_build_top8_silos.py --stage dtm --skip-download
python pipeline/11_build_top8_silos.py --stage oblique --skip-download
python pipeline/11_build_top8_silos.py --stage detect --skip-download
```

Per-site outputs land in `sites/<slug>/`: `slice.npz`, `<slug>_slice.ply`,
`ground_splat.png`, `dtm_annotated.png`, `lrm_fine.png`, `oblique.png`,
`detections.json`, `detections_overlay.png`, and `silo.json`.

These are candidate/context artifacts unless compared against a documented
plan or excavation record. Do not publish precise coordinates for unpublished
stone features.
