"""
Rotating spot demo for the Peter Fidler modern-path Blender pipeline.

Run from Blender:

blender --background --python Projects/Blender/rotating_spot_demo.py -- \
  --lat 50.0383 --lon -110.6766 \
  --label "South Saskatchewan River test" \
  --radius 120 --frames 180 --output ./Projects/Blender/output
"""

import argparse
import json
import math
from pathlib import Path

import bpy


def clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()

    for collection in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.curves):
        for block in collection:
            collection.remove(block, do_unlink=True)


def create_ground_plane(size: float = 400.0) -> bpy.types.Object:
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0.0, 0.0, 0.0))
    plane = bpy.context.active_object
    plane.name = "Ground"

    material = bpy.data.materials.new(name="GroundMaterial")
    material.diffuse_color = (0.38, 0.35, 0.30, 1.0)
    plane.data.materials.append(material)
    return plane


def create_marker(label: str) -> bpy.types.Object:
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.0, 0.0, 0.0))
    marker = bpy.context.active_object
    marker.name = "TargetMarker"

    bpy.ops.object.text_add(location=(0.0, 0.0, 2.0))
    text_obj = bpy.context.active_object
    text_obj.data.body = label
    text_obj.data.size = 2.0
    text_obj.data.align_x = "CENTER"
    text_obj.data.align_y = "CENTER"

    text_obj.parent = marker
    return marker


def setup_sun_light(elevation_deg: float = 45.0, azimuth_deg: float = 35.0, strength: float = 3.0) -> bpy.types.Object:
    sun_data = bpy.data.lights.new(name="Sun", type="SUN")
    sun_data.energy = strength

    sun_object = bpy.data.objects.new(name="Sun", object_data=sun_data)
    bpy.context.collection.objects.link(sun_object)

    elevation = math.radians(elevation_deg)
    azimuth = math.radians(azimuth_deg)
    radius = 200.0

    sun_object.location = (
        radius * math.cos(elevation) * math.cos(azimuth),
        radius * math.cos(elevation) * math.sin(azimuth),
        radius * math.sin(elevation),
    )
    sun_object.rotation_euler = (elevation, 0.0, azimuth)
    return sun_object


def setup_camera_orbit(target: bpy.types.Object, radius: float, frames: int) -> bpy.types.Object:
    bpy.ops.curve.primitive_bezier_circle_add(radius=radius, enter_editmode=False)
    path = bpy.context.active_object
    path.name = "CameraOrbitPath"

    camera_data = bpy.data.cameras.new(name="OrbitCamera")
    camera = bpy.data.objects.new("OrbitCamera", camera_data)
    bpy.context.collection.objects.link(camera)

    follow = camera.constraints.new(type="FOLLOW_PATH")
    follow.target = path
    follow.forward_axis = "FORWARD_Y"
    follow.up_axis = "UP_Z"
    follow.use_curve_follow = True

    track = camera.constraints.new(type="TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    bpy.context.view_layer.objects.active = path
    bpy.ops.object.select_all(action="DESELECT")
    path.select_set(True)
    # Enable path animation (Blender 4.x compatible)
    path.data.use_path = True
    path.data.path_duration = frames

    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = frames

    # Animate using the constraint's offset factor (Blender 4.x approach)
    follow.use_fixed_location = True
    bpy.context.scene.frame_set(1)
    follow.offset_factor = 0.0
    follow.keyframe_insert(data_path="offset_factor", frame=1)
    bpy.context.scene.frame_set(frames)
    follow.offset_factor = 1.0
    follow.keyframe_insert(data_path="offset_factor", frame=frames)

    camera.data.lens = 50
    camera.data.clip_end = 10000
    return camera


def configure_render(output_dir: Path, frames: int, fps: int = 30) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 64
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = fps

    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.ffmpeg.gopsize = 12
    scene.render.filepath = str(output_dir / "rotating_spot_demo.mp4")

    scene.frame_start = 1
    scene.frame_end = frames


def build_scene_and_render(lat: float, lon: float, label: str, radius: float, frames: int, output_dir: Path) -> None:
    clear_scene()
    ground = create_ground_plane()
    marker = create_marker(label=label)
    marker.location = (0.0, 0.0, 0.0)

    setup_sun_light()
    camera = setup_camera_orbit(target=marker, radius=radius, frames=frames)

    bpy.context.scene.collection.objects.link(marker)
    bpy.context.scene.camera = camera
    configure_render(output_dir=output_dir, frames=frames)

    bpy.context.view_layer.update()
    bpy.ops.render.render(animation=True)

    metadata = {
        "lat": lat,
        "lon": lon,
        "label": label,
        "camera_radius": radius,
        "frames": frames,
        "output": str(output_dir / "rotating_spot_demo.mp4"),
    }
    print(json.dumps(metadata, indent=2))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render a rotating camera demo around a target coordinate.")
    parser.add_argument("--lat", type=float, required=True, help="Latitude in decimal degrees")
    parser.add_argument("--lon", type=float, required=True, help="Longitude in decimal degrees")
    parser.add_argument("--label", type=str, default="Target", help="Text label for the marker")
    parser.add_argument("--radius", type=float, default=80.0, help="Camera orbit radius")
    parser.add_argument("--frames", type=int, default=120, help="Total frames for the orbit animation")
    parser.add_argument("--output", type=Path, default=Path("./render_output"), help="Directory for rendered output")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    build_scene_and_render(
        lat=args.lat,
        lon=args.lon,
        label=args.label,
        radius=args.radius,
        frames=args.frames,
        output_dir=args.output,
    )


if __name__ == "__main__":
    main()
