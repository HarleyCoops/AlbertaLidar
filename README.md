<div align="center">
<img width="1200" height="475" alt="GHBanner" src="https://github.com/user-attachments/assets/0aa67016-6eaf-458a-adb2-6e31a0763ed6" />
</div>

---

## TODO: QGIS 3D LiDAR Visualization

**Goal:** Drop a pin on a location (e.g., buffalo jump) → download LiDAR → open in QGIS with 3D view where I can rotate and zoom around reconstructed terrain with vegetation removed.

### Issues to Fix
- [ ] **File size too large** - Currently downloading 10km x 10km tiles (~200MB). Need smaller area around the pin drop (e.g., 1km radius)
- [ ] **No 3D visualization** - Need to set up QGIS 3D Map View that actually works
- [ ] **Can't see terrain detail** - Need proper hillshade/3D rendering, not flat color maps
- [ ] **Point cloud vs raster** - Consider using LAZ point cloud files instead of DTM rasters for true 3D point visualization

### Options to Explore
1. **QGIS 3D Map View** - View → 3D Map Views → New 3D Map View (needs testing)
2. **QGIS Hillshade** - Layer Properties → Symbology → Hillshade render type
3. **Point Cloud Support** - QGIS 3.18+ supports LAZ/LAS point clouds natively
4. **Blender Pipeline** - Export terrain to Blender for cinematic 3D rendering
5. **Clip to smaller extent** - Use GDAL to clip tiles to area of interest before loading

### Data Types Available from NRCan
- **DTM (Digital Terrain Model)** - Bare ground, vegetation removed (what we want)
- **DSM (Digital Surface Model)** - Includes trees/buildings
- **LAZ Point Clouds** - Raw LiDAR points, can filter by classification

---

# Run and deploy your AI Studio app

This contains everything you need to run your app locally.

View your app in AI Studio: https://ai.studio/apps/drive/1gOYemQW3iihagVldm7ZjAZKXK9UqW28V

## Run Locally

**Prerequisites:**  Node.js


1. Install dependencies:
   `npm install`
2. Set the `GEMINI_API_KEY` in [.env.local](.env.local) to your Gemini API key
3. Run the app:
   `npm run dev`
