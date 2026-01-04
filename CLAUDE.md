# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Build and Development Commands

```bash
npm install          # Install dependencies
npm run dev          # Start dev server on port 3000 with hot reload
npm run build        # Production build
npm run preview      # Serve production build locally
```

No test framework is configured. If adding tests, use `*.test.tsx` files and add `npm run test` script.

## Architecture Overview

This is an AI-powered LiDAR data finder for Alberta, Canada. Users click on a Google Map to select coordinates, and the app uses Google Gemini AI to identify and return download links for LiDAR elevation data from Natural Resources Canada.

### Data Flow
1. User clicks map → `App.tsx` captures coordinates via `handleMapClick`
2. `App.tsx` calls `findLidarFile()` from `services/geminiService.ts`
3. Gemini analyzes coordinates and returns LiDAR project info (DEM/DSM URLs)
4. Results display in `ResultsPanel.tsx` with copyable FTP paths

### Key Files
- `App.tsx` - Main layout, state orchestration, coordinates the map and results panel
- `services/geminiService.ts` - Gemini API integration with structured JSON response schema
- `components/Map.tsx` - Google Maps integration using `@react-google-maps/api`
- `components/ResultsPanel.tsx` - Displays loading states, errors, and LiDAR results
- `types.ts` - Shared TypeScript interfaces (`LatLngLiteral`, `LidarData`)

### Environment Variables
Set in `.env.local` (never commit):
- `GEMINI_API_KEY` - Google Gemini API key
- `REACT_APP_GOOGLE_MAPS_API_KEY` - Google Maps JavaScript API key

### Build Configuration
- Vite with React plugin, uses CDN imports for React/Gemini in `index.html`
- Environment variables mapped via `vite.config.ts` define block
- Path alias: `@/*` maps to project root
- Tailwind CSS loaded via CDN script tag

## Code Style
- TypeScript + React with ES modules
- 2-space indentation, semicolons
- PascalCase for components, camelCase for functions/variables
- Service logic in `services/`, UI in `components/`
- Conventional commits: `feat:`, `refactor:`, `fix:`
