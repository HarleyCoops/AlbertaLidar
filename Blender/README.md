# Blender MCP Demo (Peter Fidler Modern Path)

This folder contains a minimal Blender/MCP proof-of-concept that renders a rotating camera move around a chosen geographic point. It is intended as the first working demo for modern-terrain cinematic tests along Peter Fidler's Alberta path.

## What the demo does
- Clears the scene and builds a simple ground plane and marker at a target latitude/longitude.
- Sets up a sun light and an orbiting camera constrained to a circular path.
- Renders a short turntable animation to an `.mp4` file using Blender's FFMPEG output.

> **Note:** The script intentionally keeps geometry simple so it can run in a headless Blender session. Terrain import (Google 3D tiles or DEM) will be added in subsequent phases; the camera rig and render pipeline are already structured to accommodate that expansion.

## Requirements
- Blender 3.x (tested against 3.6+). Run the script from Blender's Python to ensure `bpy` is available.
- No external Python dependencies are required for this demo.

## Quick start
Render a 6-second (180 frame) orbit around a point on the Alberta stretch of the South Saskatchewan River near Medicine Hat:

```bash
blender --background --python Projects/Blender/rotating_spot_demo.py -- \
  --lat 50.0383 --lon -110.6766 \
  --label "South Saskatchewan River test" \
  --radius 120 \
  --frames 180 \
  --output ./Projects/Blender/output
```

When finished, the script writes `rotating_spot_demo.mp4` (and keyframes if desired) into the output folder you provide.

## Parameters
- `--lat` / `--lon`: Geographic coordinate of the marker (decimal degrees). Used for naming and future terrain imports.
- `--label`: Text label rendered as a floating marker.
- `--radius`: Orbit radius for the camera path (default: `80`).
- `--frames`: Number of frames for the looped orbit (default: `120`).
- `--output`: Directory where renders are written (default: `./render_output`).

## MCP integration

The demo now includes a dedicated MCP entrypoint (`mcp_entrypoint.py`) that wraps the core render function and returns structured metadata.

### Python module usage (direct import)

```python
from Blender.mcp_entrypoint import render_rotating_spot

result = render_rotating_spot(
    lat=50.0383,
    lon=-110.6766,
    label="South Saskatchewan River test",
    radius=120.0,
    frames=180,
    output_dir="./Blender/output"
)

if result["success"]:
    print(f"Rendered to: {result['output_path']}")
    print(f"Duration: {result['duration_seconds']}s")
else:
    print(f"Render failed: {result['error']}")
```

### CLI usage (subprocess)

```bash
blender --background --python Blender/mcp_entrypoint.py -- \
  --lat 50.0383 --lon -110.6766 \
  --label "South Saskatchewan River test" \
  --radius 120 --frames 180 --output ./Blender/output
```

The CLI prints a JSON result to stdout:

```json
{
  "success": true,
  "output_path": "/absolute/path/to/rotating_spot_demo.mp4",
  "metadata": {
    "lat": 50.0383,
    "lon": -110.6766,
    "label": "South Saskatchewan River test",
    "camera_radius": 120.0,
    "frames": 180,
    "fps": 30,
    "resolution": "1920x1080",
    "render_engine": "CYCLES",
    "samples": 64
  },
  "duration_seconds": 6.0
}
```

### Integration notes
- The entrypoint validates inputs (lat/lon ranges, positive radius/frames)
- Returns structured metadata suitable for MCP tool responses
- Handles errors gracefully with `success: false` and `error` message
- Future phases will swap the placeholder ground plane with imported terrain (Google 3D tiles or DEM) while keeping the camera rig and constraints stable

## Next steps
1. Replace the flat plane with a terrain importer that accepts a bounding box around the target coordinate.
2. Accept GPX/GeoJSON inputs and project the polyline onto the terrain, keeping the orbit camera rig.
3. Expose the script as an MCP tool (`generate_camp_tableau_scene`) that returns the rendered file path and metadata to the backend API.

For detailed feature planning and timeline, see [ROADMAP.md](ROADMAP.md).

## Project Documentation

- **[ARCHITECTURE.md](ARCHITECTURE.md)** - Code organization, design principles, and extension points
- **[ROADMAP.md](ROADMAP.md)** - Planned features, phases, and timeline
- **[CONTEXT.md](CONTEXT.md)** - Project audit results and tech stack assessment
