# Download the unique COPC tiles for the top-8 site silo pipeline.
# The Python builder reads data/sites_ranked.json, deduplicates shared tiles,
# and writes the current manifest to sites/top8_silo_manifest.json.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
python (Join-Path $root "pipeline\11_build_top8_silos.py") --download-only
