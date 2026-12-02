# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) and AI agents working in this repository.

Read `AGENTS.md` for the full repository map, data schemas, and archaeological pipeline conventions.

## Build and Development Commands

```bash
npm install          # Install frontend dependencies (0 vulnerabilities)
npm run api          # Start FastAPI + MCP v2 backend on http://127.0.0.1:8080
npm run dev          # Start Vite + CesiumJS Explorer on http://localhost:3001 (proxies /v1 & /health -> :8080)
npm run typecheck    # TypeScript strict typecheck (tsc --noEmit)
npm run build        # Production Vite bundle
npm run query -- <lat> <lng> [--json]   # CLI coverage check (HRDEM + STAC DataCube + Borden)
```

Python unit tests live in `tests/`:

```bash
python -m unittest discover -s tests -t .
```

## Universal Explorer Architecture (Frontend + Backend)

Users can explore and render Alberta (and Canadian) LiDAR & elevation data from **any** location or GeoJSON polygon AOI:

1. **Interactive 3D Globe (`components/CesiumMap.tsx`)**:
   - Click anywhere on the globe, search any place/coordinate/site/Borden block (`/v1/geocode`), click a featured preset, or drag-and-drop a GeoJSON polygon AOI.
   - Toggle all **114 Alberta CanElevation LiDAR project footprints** colored by point density (`/v1/projects-geojson`).
   - Drape rendered bare-earth `LRM + Multishade` or `Creeks & Ridges` overlays (`SingleTileImageryProvider`) directly onto the 3D terrain with live opacity control.
2. **Multi-Source Audit & Universal Render Studio (`services/lidarService.ts` + `components/ResultsPanel.tsx` + `pipeline/22_universal_explorer.py`)**:
   - **Tier 1 (`copc_pointcloud`)**: Streams raw 3D points directly from NRCan S3 `.copc.laz` tiles via block-cached HTTP Range octree queries (multi-tile & cross-CRS safe).
   - **Tier 2 (`hrdem_1m`)**: Streams pixel-verified NRCan HRDEM / HRDEM-Mosaic 1m–2m bare-earth COGs via `/vsicurl/`.
   - **Tier 3 (`mrdem_30m`)**: Seamless NRCan CanElevation MRDEM-30 bare-earth DTM + DSM fallback across LiDAR gaps (e.g. Ghost PLUZ / Rockies), reporting exact distance & compass direction to the nearest COPC tile with a 1-click jump button.
3. **Inline 3D Point-Cloud & Surface Orbit Viewer (`components/Terrain3DViewer.tsx`)**:
   - Interactive 3D canvas viewer supporting classified point clouds (bare-earth toggle), shaded LRM surface meshes, 3D pit/ring markers, and vertical exaggeration control, plus 1-click exports (`PLY` for Blender, `GeoTIFF` for QGIS, `NPZ`, `JSON`).
