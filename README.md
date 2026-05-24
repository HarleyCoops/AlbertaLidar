# Archaeo-LiDAR: Automated Feature Extraction and Spatial Pattern Matching in Anthropogenic Landscapes

An academic-grade, automated computational pipeline for the discovery, extraction, and spatial pattern classification of archaeological sites across the Canadian landscape using high-resolution LiDAR Digital Terrain Models (DTMs) and LAZ point clouds.

---

## Abstract and System Architecture

This repository implements a high-performance geospatial processing system designed to identify and visualize anthropomorphic landscape modifications. It bridges the gap between raw public remote-sensing databases and professional GIS/rendering environments (QGIS and Blender), with a focus on preserving and analyzing historical features of cultural significance.

The pipeline integrates the **Borden System**—the standard national archaeological coordinate registry utilized by the **Canadian Archaeological Association (CAA)**—to perform targeted geospatial analysis of known and potential sites.

```mermaid
graph TD
    A[Borden Coordinate Input] --> B[NRCan HRDEM REST API Query]
    B --> C[Retrieve 10km x 10km DTM / LAZ Tiles]
    C --> D[Programmatic Spatial Clipping to 1km AOI]
    D --> E[Bare-Earth Terrain Classification Engine]
    E --> F[QGIS Automated 3D GIS Project Loading]
    E --> G[Blender Cycles 3D Mesh Generation & Render]
```

---

## Core Scientific Methodology

Our research centers on automated **Landform Pattern Matching**—developing algorithms capable of distinguishing geological formations from highly degraded archaeological remnants. This tool extracts micro-topographical variances by stripping vegetative canopies (Bare-Earth classification) and running statistical classifiers over the resulting surfaces.

### Comparative Spatial Morphology

The computational model differentiates between two distinct spatial and architectural paradigms:

#### 1. Corporate Uniformity: Standardized Colonial Cartography
The Hudson's Bay Company (HBC) and contemporary colonial actors operated under centralized corporate and military doctrines. Their physical sites (forts, trading posts, and colonies) represent highly structured, geometric intrusions into the landscape.
*   **Geometric Parameters**: Rectilinear boundaries, precise right-angle intersections, systematic fortification sizing, and cardinal orientation of bastions and palisades.
*   **Signal Signature**: Sharp, high-frequency linear gradients in the elevation profile that remain detectable through sub-surface anomalies even after centuries of degradation and erosion.

#### 2. Indigenous Cultural Harmonics: Topologically Adaptive Landscapes
First Nations spatial footprints (tipi ring clusters, bison driving lanes, and processing sites like buffalo jumps) reflect sophisticated adaptions to local geomorphology.
*   **Geometric Parameters**: Circular and curvilinear geometries, localized clustered arrangements, and tactical alignment with natural landscape features (cliffs, coulees, and river drainage systems).
*   **Signal Signature**: Low-amplitude, repeating circular micro-elevations (such as stone circles under sediment) and highly structured linear patterns (drive lanes) converging on natural geographic drop-offs.

---

## Pipeline Capabilities and Module Specifications

### 1. Automated GIS Query and Sub-Tile Clipping
To resolve performance limits caused by downloading massive 10km x 10km tiles (~200MB) from the Natural Resources Canada (NRCan) database, the pipeline automates:
*   **API Interrogation**: Interrogates the ESRI MapServer REST layers to determine local UTM coordinate coverage.
*   **GDAL/Rasterio Sub-Tile Clipping**: Programmatically slices the source GeoTIFF/LAZ file to a precise 1km radius Area of Interest (AOI) around the Borden coordinate, reducing file size by 99% for real-time visualization.

### 2. Automated QGIS Integration (`peter-fidler/qgis_bridge.py`)
This module enables programmatic loading of remote sensing data directly into QGIS:
*   Auto-resolves appropriate local Projected Coordinate Systems (e.g., UTM Zone 11N or 12N) based on the target coordinate.
*   Constructs hillshade, slope, and aspect layers to highlight micro-topographical structural details.

### 3. Blender Cycles Terrain flyovers (`peter-fidler/lidar_terrain_renderer.py`)
A custom Python implementation leveraging Blender's `bpy` and `bmesh` APIs to produce movie-quality, medically accurate 3D terrain reconstructions:
*   **High-Density Mesh Construction**: Converted from Bare-Earth Digital Terrain Models with user-controlled vertical exaggeration (Z-scale) to accentuate micro-topography.
*   **Cycles GPU Renderer Setup**: Implements realistic light path calculations, sun angle simulation, and cinematic camera tracking to capture micro-topological features.

---

## Installation & Local Development

### Prerequisites
*   **Node.js** (v18+)
*   **Python 3.10+** (with `rasterio`, `numpy`, and `matplotlib` installed)
*   **Blender** (with `bpy` capability)

### Step 1: Environment Setup
Clone the repository and install the web dashboard dependencies:
```bash
git clone https://github.com/HarleyCoops/AlbertaLidar.git
cd AlbertaLidar
npm install
```

### Step 2: API Credentials
Create a `.env.local` file at the root level of the project:
```env
GEMINI_API_KEY=your_gemini_api_key_here
REACT_APP_GOOGLE_MAPS_API_KEY=your_google_maps_key_here
```

### Step 3: Run the Web Dashboard
```bash
npm run dev
```

---

## Executing the Blender Rendering Pipeline

The rendering system can be invoked programmatically via the python command line to process and render bare-earth terrains:

```python
import sys
# Update to reflect the path of your local repository installation
sys.path.insert(0, r"C:/Users/admin/AppData/Local/Temp/opencode/AlbertaLidar/peter-fidler")
from lidar_terrain_renderer import render_terrain

# Generate bare-earth 3D terrain animations
render_result = render_terrain({
    "dem_path": "path/to/downloaded_dem_tile.tif",
    "z_exaggeration": 1.25,
    "render_frames": 120,
    "output_dir": "C:/Users/admin/LidarRenders",
    "render_type": "animation"
})

print(f"Render completed. Output file: {render_result['output_path']}")
```

---

## Active Development and Research Initiatives
*   **Localized Sub-Grid Extraction**: Programmatic clipping of LiDAR data down to small grids using coordinate offsets before importing to GIS systems.
*   **LAZ Native Classification**: Transitioning from rasterized DTMs to native point-cloud processing of raw LAZ files to evaluate 3D structural patterns directly.
*   **Geospatial Machine Learning Classifiers**: Creating supervised neural-network models trained on known HBC and First Nations configurations to automate predictive spatial sweeps for undiscovered sites.

---

## References & Data Sources
*   **Natural Resources Canada (NRCan)**: High-Resolution Digital Elevation Model (HRDEM) Open Data Program.
*   **Borden System of Canada**: Under the guidance and standards of the Canadian Archaeological Association (CAA).
