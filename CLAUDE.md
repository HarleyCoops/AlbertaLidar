# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Build and Development Commands

```bash
npm install          # Install dependencies
npm run dev          # Start dev server on port 3001 with hot reload
npm run build        # Production build
npm run preview      # Serve production build locally
```

No test framework is configured.

## Architecture Overview

LiDAR data finder for Alberta, Canada. Users click on a CesiumJS 3D globe to select coordinates, and the app queries Natural Resources Canada's ESRI REST API to find available HRDEM tiles with direct download URLs.

### Data Flow
1. User clicks 3D globe → `CesiumMap.tsx` captures coordinates → `App.tsx` receives via `handleMapClick`
2. `App.tsx` calls `findLidarFiles()` from `services/lidarService.ts`
3. `lidarService.ts` queries NRCan ESRI REST API (both even/odd UTM zone layers)
4. Results display in `ResultsPanel.tsx` with expandable tile cards and direct FTP download links

### Key Files
- `App.tsx` - Main layout, state orchestration
- `services/lidarService.ts` - ESRI REST API queries (primary data source, no AI)
- `services/geminiService.ts` - Gemini AI fallback for coordinate lookup (legacy)
- `components/CesiumMap.tsx` - CesiumJS 3D globe with terrain, click handling, markers
- `components/ResultsPanel.tsx` - Displays tiles with DTM/DSM/hillshade download buttons
- `types.ts` - Shared TypeScript interfaces (`LatLngLiteral`, `LidarData`)

### ESRI REST API Integration
The app queries NRCan's coverage layers at `maps-cartes.services.geo.ca`:
- Layer 2: Even UTM zones
- Layer 3: Odd UTM zones

Both are queried in parallel and results are deduplicated by `dtmUrl`.

### Environment Variables
Set in `.env.local` (never commit):
- `GEMINI_API_KEY` - Google Gemini API key (for legacy geminiService)
- `REACT_APP_GOOGLE_MAPS_API_KEY` - Google Maps API key (if using Map.tsx)
- `CESIUM_ION_TOKEN` - Cesium Ion access token for terrain/imagery

### Build Configuration
- Vite with React and Cesium plugins
- Environment variables mapped via `vite.config.ts` define block
- Path alias: `@/*` maps to project root
- Tailwind CSS loaded via CDN

## Code Style
- TypeScript + React with ES modules
- 2-space indentation, semicolons
- PascalCase for components, camelCase for functions/variables
- Service logic in `services/`, UI in `components/`
- Conventional commits: `feat:`, `refactor:`, `fix:`
