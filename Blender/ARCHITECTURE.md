# Blender MCP Architecture

This document describes the code organization and design principles for the Blender/MCP rendering pipeline.

## Project Overview

The Blender project provides a minimal proof-of-concept for rendering geospatial visualizations using Blender's bpy API. The current implementation focuses on camera orbit animations around geographic coordinates, with a clear path for terrain integration in future phases.

## File Structure

```
Projects/Blender/
├── README.md              # User-facing documentation and quick start
├── CONTEXT.md             # Repository audit criteria
├── ARCHITECTURE.md        # This file - code organization and design
├── ROADMAP.md             # Planned features and expansion phases
└── rotating_spot_demo.py  # Main entrypoint script
```

## Core Architecture

### Single-Script Design

The current implementation intentionally uses a single-file architecture (`rotating_spot_demo.py`) to minimize complexity during the proof-of-concept phase. All functionality is organized into clearly separated functions with single responsibilities.

### Module Organization

The script is organized into six functional layers:

1. **Scene Management** (`clear_scene`)
   - Removes all objects, meshes, materials, cameras, lights, and curves
   - Ensures clean state before building new scene
   - Single responsibility: cleanup

2. **Geometry Creation** (`create_ground_plane`, `create_marker`)
   - Builds simple geometric primitives
   - No bpy dependencies in logic (pure math)
   - Returns Blender object references for constraint setup

3. **Lighting Setup** (`setup_sun_light`)
   - Configures sun lamp with spherical coordinate positioning
   - Accepts elevation/azimuth in degrees
   - Uses standard Blender light types (SUN)

4. **Camera Rig** (`setup_camera_orbit`)
   - Creates circular Bezier path as orbit guide
   - Applies FOLLOW_PATH and TRACK_TO constraints
   - Keyframes path evaluation across frame range
   - Single responsibility: camera animation

5. **Render Configuration** (`configure_render`)
   - Sets Cycles renderer with fixed sample count
   - Configures FFMPEG H.264 output
   - Resolution, FPS, and codec settings
   - Output path management

6. **Orchestration** (`build_scene_and_render`, `main`)
   - Entry point that coordinates all setup steps
   - CLI argument parsing
   - Metadata collection and JSON output

### Design Principles

**Separation of Concerns**
- Each function has a single, clear responsibility
- No function exceeds ~40 lines of code
- Scene setup → rendering → metadata output flow

**Testability Path**
- Pure math/validation logic can be extracted to non-bpy modules
- Geometry and constraint setup is independent
- Clear interfaces between components

**Extensibility**
- Ground plane can be replaced with terrain importer
- Camera rig remains stable across terrain changes
- Render configuration is isolated from scene setup

**MCP Integration Ready**
- `build_scene_and_render` accepts keyword arguments
- Metadata emitted as JSON to stdout
- Output paths are configurable

## Current Constraints

### bpy Dependencies

All code currently depends on Blender's `bpy` module. This is intentional for the proof-of-concept phase but limits:
- Unit testing without Blender runtime
- CI/CD integration
- Standalone development

**Future Refactor**: Extract pure-Python utilities for coordinate math, validation, and configuration parsing.

### Fixed Render Settings

Render configuration uses hardcoded values:
- Resolution: 1920×1080
- Samples: 64 (Cycles)
- Codec: H.264 (medium quality)
- FPS: 30

**Future Enhancement**: Add configuration file support with preset system.

### No Error Handling

The script assumes valid inputs and available Blender environment. Production usage requires:
- Input validation (coordinate bounds, positive radius/frames)
- File system checks (output directory writable)
- Blender version detection
- Graceful failure modes

## Data Flow

```
CLI Arguments
    ↓
parse_args()
    ↓
build_scene_and_render()
    ↓
    ├── clear_scene()
    ├── create_ground_plane()
    ├── create_marker()
    ├── setup_sun_light()
    ├── setup_camera_orbit()
    └── configure_render()
    ↓
bpy.ops.render.render(animation=True)
    ↓
JSON metadata → stdout
```

## Key Technical Decisions

### Bezier Circle for Camera Path

Uses Blender's primitive circle curve instead of manually constructing path points:
- Simpler constraint setup
- Automatic tangent calculation
- Easy to extend to elliptical or custom paths

### FOLLOW_PATH + TRACK_TO Constraints

Two-constraint system keeps camera pointing at target while orbiting:
- `FOLLOW_PATH`: Positions camera along circular path
- `TRACK_TO`: Orients camera toward marker
- Decoupled position and orientation for flexibility

### eval_time Keyframing

Animates the path's evaluation time parameter instead of the camera directly:
- Path duration set to match frame count
- Linear interpolation from 0 to frames
- Easy to modify for variable speed or multi-rev orbits

### H.264/MP4 Output

Direct video encoding via Blender's FFMPEG integration:
- Single output file (no frame sequence cleanup)
- Medium quality preset balances size and fidelity
- Compatible with web/mobile playback

## Extension Points

The current architecture provides clear extension points for future phases:

### 1. Terrain Importer Module
```python
def import_terrain(lat, lon, radius):
    """Replace ground plane with DEM or 3D tile data"""
    pass
```
- Swap `create_ground_plane()` call in `build_scene_and_render()`
- Keep camera rig and constraints unchanged
- Guarded by feature flag for demo stability

### 2. Configuration Layer
```python
class RenderPreset:
    resolution: Tuple[int, int]
    samples: int
    codec: str
    # ... etc
```
- Load from YAML/JSON config file
- Override via CLI arguments
- Preset library (preview/production/high-quality)

### 3. Coordinate Projection
```python
def lat_lon_to_scene_coords(lat, lon):
    """Convert geographic to Blender scene coordinates"""
    pass
```
- Currently marker is at (0,0,0)
- Future: project lat/lon onto terrain mesh
- Support UTM zones and custom projections

### 4. GPX/GeoJSON Path Import
```python
def import_path(geojson_path):
    """Load polyline and project onto terrain"""
    pass
```
- Replace circular orbit with custom camera path
- Maintain TRACK_TO constraint for point-of-interest tracking
- Support multi-segment paths

### 5. MCP Tool Wrapper
```python
@mcp_tool
def generate_camp_tableau_scene(lat, lon, label, ...):
    """Expose render pipeline as MCP function"""
    pass
```
- Call `build_scene_and_render()` from MCP tool
- Return output path and metadata
- Integrate with backend API for task tracking

## Testing Strategy (Future)

Current implementation has no tests. Recommended structure for future development:

### Unit Tests
- Pure math utilities (coordinate conversion, bounds checking)
- Configuration parsing and validation
- Metadata generation

### Integration Tests
- Scene setup functions (requires Blender runtime)
- Constraint application correctness
- Render output validation (file exists, correct format)

### Snapshot Tests
- Render output frames at key positions
- Visual regression detection
- Performance benchmarking (render time vs. complexity)

## Performance Considerations

### Current Baseline
- Simple geometry (1 plane + 1 marker + 1 text object)
- 64 Cycles samples
- 1920×1080 resolution
- ~2-5 seconds per frame (depends on hardware)

### Terrain Phase Impact
- DEM import: +10-100k vertices
- 3D tiles: +1M+ triangles
- Render time: 10-60 seconds per frame
- Memory: 2-8GB for large terrain meshes

**Optimization Paths**:
- Adaptive sampling based on camera distance
- Level-of-detail terrain meshes
- GPU acceleration (OptiX denoising)
- Frame caching for iterative renders

## Related Documentation

- [README.md](README.md) - User-facing quick start guide
- [CONTEXT.md](CONTEXT.md) - Repository audit criteria
- [ROADMAP.md](ROADMAP.md) - Planned features and milestones
- [Projects/_index.yml](../_index.yml) - Project registry and metadata
