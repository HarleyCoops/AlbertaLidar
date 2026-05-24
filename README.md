<div align="center">
<img width="1200" height="475" alt="GHBanner" src="https://github.com/user-attachments/assets/0aa67016-6eaf-458a-adb2-6e31a0763ed6" />

# Project Peter Fidler
### *Deciphering Cultural and Anthropogenic Footprints in the Canadian Landscape via High-Resolution LiDAR*

[![Vite Build](https://img.shields.io/badge/Vite-Built-green.svg?style=flat-square&logo=vite)](https://vite.dev)
[![React Version](https://img.shields.io/badge/React-19-blue.svg?style=flat-square&logo=react)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-Typed-blue.svg?style=flat-square&logo=typescript)](https://www.typescriptlang.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)

</div>

---

## 📖 The Vision: Deciphering the Earth's Memory

Every civilization, culture, and corporation that has inhabited the Canadian vastness has left a signature in the landscape. Some are prominent, like modern cities; others are faint, hidden beneath centuries of soil, dense vegetation, and river silt. 

**Project Peter Fidler** (named after the legendary English explorer, surveyor, and cartographer of the Hudson's Bay Company) is an advanced archaeo-informatics system. We have built an automated pipeline that can discover, download, and analyze high-resolution LiDAR data, stripping away vegetation to reveal the bare earth below. 

By integrating the **Borden System**—the national archaeological site coordinate standard recognized by the **Canadian Archaeological Association (CAA)**—we are transforming how we locate, visualize, and protect historic sites.

```
                  THE PETER FIDLER ARCHITECTURE
                  
     [ Interactive 3D Web App ] <---> [ Borden Site DB ]
                 │
                 ▼
    [ NRCan HRDEM API Discovery ]
                 │
                 ▼ (Bare-Earth DTM / LAZ Point Clouds)
   ┌─────────────┴─────────────┐
   ▼                           ▼
[ QGIS 3D GIS Bridge ]   [ Blender Cinematic Renderer ]
 - Auto-CRS Projection    - Geometry Node Terrain Generators
 - Bare-Earth Hillshade   - Cycles GPU Movie-Quality Flyovers
```

---

## 🔍 The Science: Corporate Blueprints vs. Cultural Footprints

Our core research explores the concept of **Landform Pattern Matching**. We are building a statistical analysis engine capable of distinguishing natural topography from historical human intervention by analyzing subtle patterns in bare-earth LiDAR datasets.

### 🏛️ Corporate Uniformity (The Hudson's Bay Company)
The Hudson's Bay Company and early colonial ventures operated as corporate entities governed by standardized training methods, structural rules, and rigorous military/trading guidelines. 
*   **Geometric Rules**: Forts, trading posts, and colonial camps followed strict rules regarding construction, size, aspect ratio, and cardinal orientation.
*   **The Signature**: These sites present sharp, rectilinear shapes—right angles, palisades, bastions, and systematic trenching—which are mathematically unique compared to natural landscapes.

### 🌲 Cultural Harmonics (First Nations Camps)
In contrast, Indigenous camps, tipi rings, and processing sites (like buffalo jumps) reflect systems of harmony, landscape navigation, and cultural rules optimized over thousands of years.
*   **Geometric Rules**: Circular cluster arrangements, seasonal orientations (such as door-openings facing away from prevailing winds), and tactical proximity to natural topography (cliffs, creeks, coulees).
*   **The Signature**: Gentle, repeating circular patterns and strategic soil density modifications that manifest as subtle elevation variations.

Our statistical tool parses high-density Digital Terrain Models (DTMs) to detect these geometric and spatial signatures, acting as an automated "pattern matcher" across thousands of square kilometers of Canadian wilderness.

---

## 🖼️ Gallery: Visualizing the Landscape

### The Interactive 3D Cesium Explorer
Drop pins on known archaeological boundaries or enter precise Borden designations to automatically pull live coverage tiles.
<div align="center">
<img width="800" alt="Cesium Globe Interface" src=".playwright-mcp/cesium-globe.png" />
</div>

### Reconstructed Terrains
Strip away forests and undergrowth to reveal the absolute raw topography.
<div align="center">
<img width="800" alt="Terrain Exploration" src=".playwright-mcp/cesium-after-drag.png" />
</div>

---

## 🛠️ Core Capabilities

### 1. Automated LiDAR Discovery (`services/lidarService.ts`)
Direct integration with the **Natural Resources Canada (NRCan) High-Resolution Digital Elevation Model (HRDEM)** database. The app queries ESRI MapServer layers in parallel to locate available bare-earth data for any given coordinate on the globe.

### 2. QGIS GIS Bridge (`peter-fidler/qgis_bridge.py`)
An automated QGIS workflow script. Run within the QGIS Python Console, it downloads targeted LiDAR GeoTIFF tiles and loads them directly into your active project, auto-configuring the Coordinate Reference System (CRS) for immediate geospatial analysis.

### 3. Blender Cinematic Renderer (`peter-fidler/lidar_terrain_renderer.py`)
An advanced Python script that drives Blender's rendering engine (using `bpy` and `bmesh`).
*   **DEM Loader**: Reads GeoTIFF files and builds high-density 3D meshes using true elevation data.
*   **Cinematic Camera**: Sets up an automated, mathematically perfect camera orbit around the area of interest.
*   **Cycles Engine**: Renders high-fidelity, movie-quality terrain flyover videos (`.mp4`) with realistic lighting, shadows, and geological hillshading.

---

## 🚀 Installation & Local Development

### Prerequisites
*   **Node.js** (v18+)
*   **Python 3.10+** (with `rasterio`, `numpy`, and `matplotlib` for GIS tools)
*   **Blender** (for cinematic renderings)

### Step 1: Clone & Configure
```bash
git clone https://github.com/HarleyCoops/AlbertaLidar.git
cd AlbertaLidar
npm install
```

### Step 2: Setup Environment Keys
Create a `.env.local` file at the root:
```env
GEMINI_API_KEY=your_gemini_api_key_here
REACT_APP_GOOGLE_MAPS_API_KEY=your_google_maps_key_here
```

### Step 3: Launch Web Interface
```bash
npm run dev
```
Open your browser to `http://localhost:5173` to explore the interactive 3D map!

---

## 🎬 Generating Movie-Quality Terrain Flyovers in Blender

To render a 3D LiDAR tile in Blender, use the automated script in the `peter-fidler` toolkit:

```python
import sys
# Insert path to your local clone
sys.path.insert(0, r"C:/Users/admin/AppData/Local/Temp/opencode/AlbertaLidar/peter-fidler")
from lidar_terrain_renderer import render_terrain

# Render bare-earth terrain with vertical exaggeration
result = render_terrain({
    "dem_path": "path/to/downloaded_bare_earth_dtm.tif",
    "z_exaggeration": 1.3,
    "render_frames": 120,
    "output_dir": "C:/Users/admin/LidarRenders",
    "render_type": "animation"  # or "still"
})

print(f"Render completed: {result['output_path']}")
```

---

## 📍 Outstanding Issues & Active Development
*   **File Size Optimization**: Clipping the massive 10km × 10km NRCan LiDAR tiles (~200MB) to a tight 1km radius around the target Borden coordinate prior to local processing.
*   **True 3D Point Visualization**: Transitioning from raster heights to processing raw LAZ point clouds natively.
*   **Pattern Matching Classifier**: Developing the machine-learning/statistical classification module to auto-detect palisades, bastions, and circular clusters in new bare-earth scans.

---

## 📜 Acknowledgments & Affiliations
*   **Canadian Archaeological Association (CAA)** and the **Borden System of Canada**.
*   **Natural Resources Canada (NRCan)** for their incredible High-Resolution Digital Elevation Model (HRDEM) open-data coverage.
*   The open-source communities behind **CesiumJS**, **QGIS**, and **Blender**.

*Developed with ❤️ to protect and explore Canada's hidden historic landscapes.*
