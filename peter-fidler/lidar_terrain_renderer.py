"""
LiDAR Terrain Renderer for Blender MCP

Render LiDAR DEM data as cinematic terrain flyovers.
Designed to be called via blender-mcp's execute_blender_code tool.

Usage via MCP:
    blender_code = '''
    import sys
    sys.path.insert(0, r"C:/Users/chris/AlbertaLidar/peter-fidler")
    from lidar_terrain_renderer import render_terrain

    result = render_terrain({
        "dem_path": "C:/Users/chris/LidarCache/downloads/tile.tif",
        "z_exaggeration": 1.25,
        "render_frames": 120,
        "output_dir": "C:/Users/chris/LidarRenders",
        "render_type": "animation"  # or "still"
    })
    print(result)
    '''

Based on: PeterFidler/Blender/oldwomanjump_terrain.py
"""

import math
import os
from typing import Optional, Tuple, Dict, Any

import bmesh
import bpy

# Optional scientific stack
try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

try:
    import rasterio
    HAS_RASTERIO = True
except ImportError:
    HAS_RASTERIO = False


def clear_scene():
    """Clear all objects from the scene."""
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    for collection in (bpy.data.meshes, bpy.data.materials, bpy.data.textures):
        for block in list(collection):
            if block.users == 0:
                collection.remove(block)


def load_dem_data(filepath: str, max_size: int = 256) -> Tuple[Optional[Any], Tuple[float, float]]:
    """
    Load DEM data from GeoTIFF using rasterio.

    Returns:
        (elevation_array, (pixel_x_meters, pixel_y_meters))
    """
    if not (HAS_RASTERIO and HAS_NUMPY):
        return None, (1.0, 1.0)

    try:
        with rasterio.open(filepath) as ds:
            band = ds.read(1, masked=True).astype("float32")
            arr = band.filled(float('nan')) if hasattr(band, 'filled') else band

            nodata = ds.nodata
            if nodata is not None:
                arr = np.where(arr == nodata, np.nan, arr)

            transform = ds.transform
            pixel_x = abs(transform.a) if transform else 1.0
            pixel_y = abs(transform.e) if transform else 1.0

            # Replace NaNs with median
            nan_mask = np.isnan(arr)
            if nan_mask.any():
                arr[nan_mask] = float(np.nanmedian(arr))

            # Downsample if needed
            height, width = arr.shape
            if max(height, width) > max_size:
                factor = int(max(height, width) / max_size)
                arr = arr[::factor, ::factor]
                pixel_x *= factor
                pixel_y *= factor

            return arr, (pixel_x, pixel_y)
    except Exception as e:
        print(f"Error loading DEM: {e}")
        return None, (1.0, 1.0)


def create_terrain_mesh(
    elevation_data,
    pixel_spacing: Tuple[float, float],
    z_exaggeration: float = 1.25,
    name: str = "Terrain"
):
    """Create terrain mesh from elevation array."""
    if elevation_data is None:
        return create_procedural_terrain(name)

    height, width = elevation_data.shape
    px_size, py_size = pixel_spacing

    elev_min = float(np.min(elevation_data))
    elev_max = float(np.max(elevation_data))

    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()
    verts = []

    for y in range(height):
        for x in range(width):
            px = (x - width / 2) * px_size
            py = (y - height / 2) * py_size
            pz = (elevation_data[y, x] - elev_min) * z_exaggeration
            verts.append(bm.verts.new((px, py, pz)))

    bm.verts.ensure_lookup_table()

    for y in range(height - 1):
        for x in range(width - 1):
            v1 = verts[y * width + x]
            v2 = verts[y * width + (x + 1)]
            v3 = verts[(y + 1) * width + (x + 1)]
            v4 = verts[(y + 1) * width + x]
            bm.faces.new([v1, v2, v3, v4])

    bm.to_mesh(mesh)
    bm.free()

    # Material - earthy terrain
    mat = bpy.data.materials.new(name="TerrainMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.4, 0.35, 0.25, 1)
        bsdf.inputs["Roughness"].default_value = 0.9
    obj.data.materials.append(mat)

    # Smooth shading
    for poly in obj.data.polygons:
        poly.use_smooth = True

    return obj


def create_procedural_terrain(name: str = "Terrain", size: int = 100, subdivisions: int = 128):
    """Create procedural terrain as fallback."""
    bpy.ops.mesh.primitive_grid_add(
        x_subdivisions=subdivisions,
        y_subdivisions=subdivisions,
        size=size,
    )
    terrain = bpy.context.active_object
    terrain.name = name

    disp = terrain.modifiers.new(name="Displace", type="DISPLACE")
    tex = bpy.data.textures.new("TerrainNoise", type="CLOUDS")
    tex.noise_scale = 2.0
    tex.noise_depth = 4
    disp.texture = tex
    disp.strength = 15
    disp.mid_level = 0.5

    bpy.context.view_layer.objects.active = terrain
    bpy.ops.object.modifier_apply(modifier="Displace")

    mat = bpy.data.materials.new(name="TerrainMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.45, 0.35, 0.25, 1)
    bsdf.inputs["Roughness"].default_value = 0.85
    terrain.data.materials.append(mat)

    bpy.ops.object.shade_smooth()
    return terrain


def setup_lighting():
    """Create sun lamp."""
    light_data = bpy.data.lights.new(name="Sun", type="SUN")
    light_data.energy = 3
    light_obj = bpy.data.objects.new(name="Sun", object_data=light_data)
    bpy.context.collection.objects.link(light_obj)
    light_obj.rotation_euler = (math.radians(30), math.radians(20), math.radians(45))
    return light_obj


def setup_world():
    """Setup world environment with sky color."""
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("TerrainWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.6, 0.7, 0.9, 1)
        bg.inputs["Strength"].default_value = 0.8


def setup_camera_orbit(center: Tuple[float, float, float], radius: float, height: float, frames: int):
    """Create orbiting camera with keyframe animation."""
    cam_data = bpy.data.cameras.new("OrbitCamera")
    cam_data.lens = 35
    cam_data.clip_end = 5000
    camera = bpy.data.objects.new("OrbitCamera", cam_data)
    bpy.context.collection.objects.link(camera)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=center)
    target = bpy.context.active_object
    target.name = "CameraTarget"

    track = camera.constraints.new("TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = frames

    for frame in range(1, frames + 1):
        angle = (frame / frames) * 2 * math.pi
        camera.location = (
            center[0] + radius * math.cos(angle),
            center[1] + radius * math.sin(angle),
            center[2] + height
        )
        camera.keyframe_insert(data_path="location", frame=frame)

    scene.camera = camera
    return camera


def setup_render(output_dir: str, frames: int, render_type: str = "animation") -> str:
    """Configure render settings and return output path."""
    scene = bpy.context.scene

    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True

    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080

    if render_type == "animation":
        scene.render.image_settings.file_format = "FFMPEG"
        scene.render.ffmpeg.format = "MPEG4"
        scene.render.ffmpeg.codec = "H264"
        scene.render.ffmpeg.constant_rate_factor = "HIGH"
        output_path = os.path.join(output_dir, "terrain_flyover.mp4")
    else:
        scene.render.image_settings.file_format = "PNG"
        output_path = os.path.join(output_dir, "terrain_render.png")

    scene.render.filepath = output_path
    return output_path


def render_terrain(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Main entry point for terrain rendering.

    Args:
        config: Dictionary with:
            - dem_path: Path to GeoTIFF DEM file
            - z_exaggeration: Vertical exaggeration (default: 1.25)
            - max_size: Max grid dimension (default: 256)
            - render_frames: Animation frames (default: 120)
            - output_dir: Output directory (default: temp)
            - render_type: "animation" or "still" (default: animation)
            - orbit_multiplier: Camera orbit radius multiplier (default: 0.85)

    Returns:
        Dict with success status, output path, and metadata
    """
    # Extract config with defaults
    dem_path = config.get("dem_path")
    z_exaggeration = config.get("z_exaggeration", 1.25)
    max_size = config.get("max_size", 256)
    render_frames = config.get("render_frames", 120)
    output_dir = config.get("output_dir") or os.path.join(os.path.expanduser("~"), "LidarRenders")
    render_type = config.get("render_type", "animation")
    orbit_multiplier = config.get("orbit_multiplier", 0.85)

    try:
        print("=" * 60)
        print("LIDAR TERRAIN RENDERER")
        print("=" * 60)

        # Clear scene
        clear_scene()

        # Load DEM
        if dem_path and os.path.exists(dem_path):
            print(f"Loading DEM: {dem_path}")
            elevation, spacing = load_dem_data(dem_path, max_size)
        else:
            print(f"DEM not found: {dem_path}")
            elevation, spacing = None, (1.0, 1.0)

        # Create terrain
        if elevation is not None:
            terrain = create_terrain_mesh(elevation, spacing, z_exaggeration)
            terrain_source = "LiDAR DEM"
        else:
            terrain = create_procedural_terrain()
            terrain_source = "Procedural (DEM not loaded)"

        bpy.context.view_layer.update()

        # Setup scene
        setup_lighting()
        setup_world()

        # Camera orbit
        bbox = terrain.bound_box
        max_z = max(v[2] for v in bbox)
        span = max(terrain.dimensions.x, terrain.dimensions.y)

        center = (0, 0, max_z * 0.5)
        orbit_radius = span * orbit_multiplier
        orbit_height = max(max_z + span * 0.25, span * 0.35)

        setup_camera_orbit(center, orbit_radius, orbit_height, render_frames)

        # Setup render
        os.makedirs(output_dir, exist_ok=True)
        output_path = setup_render(output_dir, render_frames, render_type)

        print(f"Rendering to: {output_path}")

        # Render
        if render_type == "animation":
            bpy.ops.render.render(animation=True)
        else:
            bpy.ops.render.render(write_still=True)

        print("=" * 60)
        print(f"Render complete: {output_path}")
        print("=" * 60)

        return {
            "success": True,
            "output_path": output_path,
            "terrain_source": terrain_source,
            "frames": render_frames if render_type == "animation" else 1,
            "resolution": "1920x1080",
            "render_type": render_type
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


# For testing in Blender directly
if __name__ == "__main__":
    result = render_terrain({
        "dem_path": None,  # Will use procedural terrain
        "render_frames": 60,
        "render_type": "still"
    })
    print(result)
