<div align="center">
<img width="1200" height="475" alt="GHBanner" src="https://github.com/user-attachments/assets/0aa67016-6eaf-458a-adb2-6e31a0763ed6" />
</div>

---

## Outstanding Issues / Roadmap Focus

*   **File Size Reduction**: Currently downloading massive 10km × 10km tiles (~200MB) from NRCan. The goal is to clip files to a smaller area of interest (e.g., 1km radius around the dropped pin) to optimize performance.
*   **True 3D Point Visualization**: Exploring the use of LAZ point cloud files instead of flat DTM/DSM rasters.
*   **QGIS & Blender Pipeline**: Enhancing the terrain detail using hillshade/3D rendering, setting up native QGIS 3D Map views, or exporting to Blender for cinematic 3D terrain flyovers.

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
