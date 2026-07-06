# Blender MCP Roadmap

This document outlines the planned features and expansion phases for the Blender/MCP rendering pipeline.

## Vision

Build a production-ready geospatial visualization system that renders cinematic fly-throughs along historical paths (starting with Peter Fidler's Alberta explorations). The system should integrate with MCP tooling to allow automated scene generation, terrain import, and render orchestration.

## Current Status: Phase 0 (Proof of Concept)

**Completed:**
- ✅ Basic camera orbit rig with FOLLOW_PATH constraints
- ✅ Sun lighting and simple ground plane
- ✅ H.264/MP4 video output via FFMPEG
- ✅ CLI interface for latitude/longitude targeting
- ✅ JSON metadata export for backend integration

**Limitations:**
- No terrain data (flat ground plane only)
- Fixed render settings (no presets)
- No error handling or input validation
- All code in single file (no modularization)
- No tests or CI integration

## Phase 1: Code Modularization & Testing

**Goal**: Separate concerns, enable unit testing, and prepare for team development.

### 1.1 Extract Pure-Python Utilities
- Create `utils/` directory for non-bpy code
- `utils/coords.py`: Lat/lon validation, projection math
- `utils/config.py`: Configuration loading and validation
- `utils/metadata.py`: Structured metadata output

**Benefit**: Unit tests without Blender runtime

### 1.2 Add Test Suite
- `tests/test_coords.py`: Coordinate conversion and bounds checking
- `tests/test_config.py`: Configuration parsing and defaults
- `tests/integration/test_render.py`: Full scene setup (requires Blender)

**Benefit**: Catch regressions, support CI/CD

### 1.3 Error Handling
- Input validation: lat/lon bounds, positive radius/frames
- File system checks: output directory writable
- Blender version detection: require 3.6+
- Graceful failure modes with clear error messages

**Benefit**: Production-ready reliability

### 1.4 Documentation
- ✅ ARCHITECTURE.md: Code organization and design principles
- ✅ ROADMAP.md: This file
- Add inline docstrings with type hints
- Sphinx/MkDocs for API reference

**Benefit**: Onboarding and maintenance

## Phase 2: Configuration & Presets

**Goal**: Make render settings configurable without code changes.

### 2.1 Configuration File Support
- `config/default.yml`: Base configuration
- `config/preview.yml`: Low-quality fast renders
- `config/production.yml`: High-quality final outputs

**Example:**
```yaml
render:
  resolution: [1920, 1080]
  samples: 128
  codec: H264
  quality: MEDIUM
camera:
  default_radius: 80
  default_frames: 120
  lens_mm: 50
lighting:
  sun_elevation: 45
  sun_azimuth: 35
  sun_strength: 3.0
```

### 2.2 CLI Override System
- Load config file as base
- Override via CLI flags: `--resolution 3840x2160 --samples 256`
- Precedence: CLI > config file > hardcoded defaults

**Benefit**: Flexibility for different use cases

### 2.3 Preset Library
- Quick access: `--preset preview` or `--preset production`
- User-defined presets in `~/.blender_mcp/presets/`
- Share presets across team via version control

**Benefit**: Consistent render quality, no manual tweaking

## Phase 3: Terrain Integration

**Goal**: Replace flat ground plane with real-world elevation data.

### 3.1 DEM (Digital Elevation Model) Import
- Support common formats: GeoTIFF, HGT (SRTM), ASCII Grid
- Specify bounding box around target coordinate
- Automatic mesh generation with configurable resolution
- Texture mapping from satellite imagery (optional)

**Tools/Libraries**:
- `rasterio` for GeoTIFF reading
- `gdal` for coordinate reprojection
- `bpy` mesh generation from heightmap

**Example Usage**:
```bash
blender --background --python Projects/Blender/rotating_spot_demo.py -- \
  --lat 50.0383 --lon -110.6766 \
  --terrain-source dem \
  --terrain-path ./data/alberta_srtm.tif \
  --terrain-radius 5000  # meters around target
```

### 3.2 Google 3D Tiles Import
- Fetch 3D tiles from Google Maps Tiles API
- Convert to Blender geometry (via glTF import)
- Handle LOD (Level of Detail) for performance
- Cache tiles locally to avoid repeated API calls

**Challenges**:
- API rate limits and costs
- Tile stitching and alignment
- Texture resolution vs. mesh complexity

**Example Usage**:
```bash
blender --background --python Projects/Blender/rotating_spot_demo.py -- \
  --lat 50.0383 --lon -110.6766 \
  --terrain-source google3d \
  --terrain-lod 15  # Zoom level
```

### 3.3 Terrain-Aware Camera Rig
- Auto-adjust orbit radius based on terrain bounding box
- Collision detection to keep camera above ground
- Adaptive height offset for consistent framing
- Optional terrain-following mode (vs. fixed orbit)

**Benefit**: Robust rendering across varied topography

### 3.4 Feature Flag System
- `--enable-terrain` flag for gradual rollout
- Demo mode (flat plane) remains default
- Terrain import guarded by feature flag for stability

**Benefit**: Incremental deployment, easy rollback

## Phase 4: Path Animation

**Goal**: Support custom camera paths beyond circular orbits.

### 4.1 GPX/GeoJSON Import
- Load polyline paths from GPS tracks or trail data
- Project path onto terrain mesh
- Generate camera rig that follows path points
- Maintain TRACK_TO constraint for point-of-interest tracking

**Example Usage**:
```bash
blender --background --python Projects/Blender/rotating_spot_demo.py -- \
  --path ./data/fidler_route.gpx \
  --terrain-source dem \
  --terrain-path ./data/alberta_srtm.tif
```

### 4.2 Variable Speed Animation
- Speed mapping: slow down at points of interest, speed up in transit
- Keyframe-based control: `frame 0-60: slow, 60-120: fast`
- Auto-calculate speed based on path distance and desired duration

**Benefit**: Cinematic control over pacing

### 4.3 Multi-Segment Paths
- Support for complex routes with waypoints
- Camera cuts or smooth transitions between segments
- Metadata for each segment (location name, description)

**Example**:
```json
{
  "segments": [
    {"start": [50.0383, -110.6766], "end": [50.1000, -110.8000], "duration": 60},
    {"start": [50.1000, -110.8000], "end": [50.2000, -111.0000], "duration": 90}
  ]
}
```

### 4.4 Point of Interest (POI) System
- Mark specific coordinates along path
- Auto-generate camera orbit around POI
- Render "tableau" scenes at each POI
- Stitch together into final video

**Benefit**: Tell rich geographical stories

## Phase 5: MCP Tool Integration

**Goal**: Expose rendering pipeline as MCP function for backend orchestration.

### 5.1 MCP Tool Wrapper
- Define `generate_camp_tableau_scene` tool
- Input schema: lat, lon, label, terrain_config, render_preset
- Output: file path, metadata JSON, thumbnail

**Example MCP Call**:
```python
@mcp_tool
def generate_camp_tableau_scene(
    lat: float,
    lon: float,
    label: str,
    terrain_source: str = "dem",
    preset: str = "production"
) -> dict:
    """Render a rotating camera tableau around a geographic coordinate."""
    # Call build_scene_and_render() internally
    # Return structured metadata
    pass
```

### 5.2 Batch Rendering Support
- Queue multiple render jobs
- Parallel execution with Blender instances
- Progress tracking and status updates
- Output aggregation (video playlist, metadata manifest)

**Benefit**: Render entire route in parallel

### 5.3 API Integration
- REST API for job submission
- WebSocket for real-time progress
- S3/CDN upload for rendered videos
- Database for job history and metadata

**Benefit**: Production-grade render farm

### 5.4 Render Monitoring & Telemetry
- Track render times per frame
- Memory usage and GPU utilization
- Error rates and failure modes
- Cost estimation (cloud compute)

**Benefit**: Optimize performance and costs

## Phase 6: Advanced Features

**Goal**: Polish and expand capabilities for production use.

### 6.1 Dynamic Lighting
- Time-of-day simulation (sun position by lat/lon/time)
- Weather effects (fog, clouds, rain)
- Volumetric lighting for atmosphere

**Benefit**: Cinematic realism

### 6.2 Annotation Overlays
- Text labels at POIs
- Distance/elevation markers
- Historical context cards
- Fade in/out animations

**Benefit**: Educational value

### 6.3 Audio Integration
- Narration track support
- Ambient sound effects (wind, water)
- Music synchronization
- FFmpeg audio mixing

**Benefit**: Complete multimedia experience

### 6.4 Interactive Preview
- Web-based 3D preview before render
- Adjust camera path in browser
- Real-time parameter tweaking
- "Render" button triggers backend job

**Benefit**: Faster iteration, less wasted compute

### 6.5 Performance Optimization
- GPU-accelerated rendering (OptiX)
- Adaptive sampling based on camera distance
- Level-of-detail terrain meshes
- Frame caching for iterative renders

**Benefit**: Faster turnaround, lower costs

## Timeline & Prioritization

| Phase | Est. Effort | Priority | Dependencies |
|-------|-------------|----------|--------------|
| Phase 1 | 2-3 weeks | HIGH | None |
| Phase 2 | 1-2 weeks | HIGH | Phase 1 |
| Phase 3 | 4-6 weeks | CRITICAL | Phase 1, 2 |
| Phase 4 | 3-4 weeks | MEDIUM | Phase 3 |
| Phase 5 | 4-6 weeks | HIGH | Phase 1-4 |
| Phase 6 | Ongoing | LOW | Phase 1-5 |

**Critical Path**: Phase 1 → Phase 2 → Phase 3 → Phase 5

## Success Metrics

### Phase 1 (Code Quality)
- [ ] 80%+ test coverage for pure-Python code
- [ ] Zero lint errors (ruff/black/mypy)
- [ ] CI passing on all commits

### Phase 2 (Configuration)
- [ ] 3+ preset configurations available
- [ ] CLI overrides for all render settings
- [ ] User documentation for config files

### Phase 3 (Terrain)
- [ ] DEM import working for 10+ test cases
- [ ] Google 3D tiles proof-of-concept
- [ ] Render time < 30 sec/frame for 1080p

### Phase 4 (Paths)
- [ ] GPX import supporting 100+ waypoints
- [ ] Variable speed animation working
- [ ] End-to-end render of 5km+ path

### Phase 5 (MCP)
- [ ] MCP tool deployed and callable
- [ ] Batch rendering of 10+ scenes
- [ ] API response time < 5 sec for job submission

### Phase 6 (Polish)
- [ ] Dynamic lighting for time-of-day
- [ ] Annotation overlay system
- [ ] Interactive preview demo

## Contributing

This roadmap is a living document. Priorities may shift based on:
- User feedback and feature requests
- Technical blockers or opportunities
- Resource availability (time, budget, APIs)
- Integration with broader MCP ecosystem

To propose changes:
1. Open an issue describing the feature or improvement
2. Reference this roadmap and suggest phase placement
3. Include estimated effort and dependencies
4. Discuss trade-offs and alternatives

## Related Documentation

- [README.md](README.md) - User-facing quick start guide
- [ARCHITECTURE.md](ARCHITECTURE.md) - Code organization and design principles
- [CONTEXT.md](CONTEXT.md) - Repository audit criteria
- [Projects/_index.yml](../_index.yml) - Project registry and metadata
