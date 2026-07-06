# PeterFidler LiDAR Toolkit

This toolkit provides a bridge between the Alberta LiDAR Finder web app and professional GIS/Rendering tools (QGIS and Blender).

## Current Workflow
1. **Find**: Use the web app to locate LiDAR tiles in Alberta.
2. **Transfer**: Send the data directly to QGIS or Blender via the local bridge.
3. **Render**: Process geo-data in QGIS or create cinematic visuals in Blender.

## Planned Tools

### 1. QGIS Bridge (`qgis_bridge.py`)
- Python script to be run within QGIS or as an MCP tool.
- Automatically downloads and loads GeoTIFF/LAS files into the current QGIS project.
- Sets appropriate CRS (Coordinate Reference Systems).

### 2. Blender Cinematic Tool (`blender_bridge.py`)
- Script to be run within Blender (via `bpy`).
- **Terrain Import**: Converts GeoTIFF heightmaps into high-density meshes.
- **Point Cloud Import**: Uses Geometry Nodes to render LAS/LAZ data with cinematic shaders.
- **Windows Integration**: Utilizes the "Windows DOM" (COM) or an MCP server to listen for import requests from the browser.

### 3. MCP Server Integration
- A dedicated Model Context Protocol server that bridges the React frontend with local system commands.
- Tools:
  - `load_in_qgis(file_url)`
  - `load_in_blender(file_url, preset="cinematic")`

## Integration Status
- [x] Create project structure
- [ ] Implement QGIS automation
- [ ] Implement Blender geometry node presets
- [ ] Connect React frontend to MCP server
