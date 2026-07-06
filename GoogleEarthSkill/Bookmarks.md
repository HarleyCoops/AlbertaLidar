Gaussian Splat Skill


OK we dont have a new GPU card so we are going to reserve this skill for later. Lets focus on basic map/blender usage. 



To design a comprehensive Claude code skill framework for digital cartography and 3D modeling, we can categorize the tools and processes identified in the sources into a functional rubric. This framework focuses on the transition from raw data (video/images) to complex 3D Gaussian splats and composite renders in Blender.

### **3rd Party Tool Documentation & Input Rubric**

The following table documents the tools mentioned and the specific roles they play in the workflow, which will serve as the technical input for the skill building rubric.

| **Tool Mentioned** | **How the Tool is Used** | **Expected Output** | **Key Dependencies/Requirements** |
| :--- | :--- | :--- | :--- |
| **Blender (v4.5/5)** | Video editing to extract still frames; importing point clouds; final compositing and rendering. | PNG image sequences; `.blend` files with integrated 3D objects and splats. | Video Editing workspace; Output Properties set to PNG. |
| **Colmap** | Photogrammetry software used to calculate 3D reconstructions from images. | Sparse reconstruction data (point clouds and camera positions). | Windows CUDA compatible graphics card; Bin folder added to OS Path. |
| **Glow Map** | Works alongside Colmap to compute models significantly faster. | Accelerated processing of photogrammetry models. | CUDA compatibility; Bin folder added to OS Path. |
| **Python (`runglowmap.py`)** | A script used to execute the photogrammetry calculation via command line. | A "Sparse" folder containing reconstruction data (e.g., folder '0'). | Python installed; `--image_path` argument specified. |
| **Brush (App)** | Processes the sparse reconstruction to generate thousands of Gaussian splats. | A `.ply` file containing the Gaussian splat data. | Requires loading the directory of the sparse reconstruction. |
| **Photogrammetry Importer** | Blender add-on to bring Colmap data into the 3D scene. | Point cloud and animated camera frames within Blender. | Requires dependencies: `setup tools`, `pillow`, `lasers`, `LASPI`, and `pint cloud`. |
| **Kiri 3DGS Render** | Blender add-on to import and render `.ply` Gaussian splat files. | Visualized Gaussian splats that interact with 3D objects. | Version 4.0 for Blender 5; enables "Combine with Native Render". |

---

### **Specific Skill Tool & Function Framework**

To build a Claude code skill around these applications, we define the following functions and use-case rubric:

#### **1. Function Name: `extract_spatial_frames`**
*   **Use Case:** Converting source video or Google Earth Pro footage into high-quality stills for photogrammetry.
*   **Action:** Automated frame-stepping in Blender's video timeline.
*   **Rubric Requirement:** Must constrain scene duration to clip length to avoid redundant frames. Output must be PNG for higher quality over JPEG.

#### **2. Function Name: `compute_reconstruction`**
*   **Use Case:** Running the Colmap and Glow Map pipeline via the Python bridge.
*   **Action:** Executes `python runglowmap.py --image_path [path]`.
*   **Rubric Requirement:** System environment variables must be pre-verified for Colmap and Glow Map `bin` paths.

#### **3. Function Name: `generate_splat_ply`**
*   **Use Case:** Utilizing the Brush app to transform point clouds into impressionistic 3D forms.
*   **Action:** Processes sparse data for a set number of steps (e.g., 10,000).
*   **Rubric Requirement:** Exported `.ply` must be saved to the project folder for later import.

#### **4. Function Name: `composite_3d_environment`**
*   **Use Case:** Merging Gaussian splats with LiDAR data or standard 3D geometry (like a Suzanne or Cube) in Blender.
*   **Action:** Parents the `.ply` splat to the OpenGL point cloud empty to ensure alignment.
*   **Rubric Requirement:** Support for "Combined Pass" (Gaussian + Native Render) and "Depth Pass" for advanced compositing.

### **The Use-Case Rubric for Skill Success**
To ensure the Claude code skill operates effectively across "Blender, Google Earth Pro, and LiDAR data", the skill must validate:
*   **Path Alignment:** Ensuring the Gaussian point cloud aligns perfectly with the original photogrammetry point cloud through parenting (Ctrl+P).
*   **Version Compatibility:** Specifically checking if the Blender version (e.g., v5) supports the specific importer add-ons being used.
*   **Hardware Readiness:** Confirming CUDA availability for Colmap/Glow Map to prevent processing failures.

Building this 3D scene is like **assembling a digital sandwich**: you start with the "bread" (the raw video frames), add the "filling" (the mathematical reconstruction from Colmap), and finish with "condiments" (the Gaussian splats and 3D objects) to create a single, cohesive result.