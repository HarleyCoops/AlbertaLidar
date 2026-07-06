# 05 — One-click Blender scene builder for the fort point clouds.
# Run inside Blender (Scripting tab → Open → Run), or headless:
#   blender --background --python pipeline/05_blender_import.py
# Builds the staged scene: imports the PLY, converts vertices to true points
# via Geometry Nodes, lights it, and frames a camera — ready to orbit or render.
import os
import bpy

PLY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "forts_slice_4M.ply")
POINT_RADIUS = 0.12          # metres; raise to 0.2 for a denser look
Z_EXAGGERATION = 1.5


def clean_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


def import_cloud(path):
    if hasattr(bpy.ops.wm, "ply_import"):
        bpy.ops.wm.ply_import(filepath=path)          # Blender 4.x
    else:
        bpy.ops.import_mesh.ply(filepath=path)        # Blender 3.x
    obj = bpy.context.selected_objects[0]
    obj.name = "FortGeorge_BuckinghamHouse"
    obj.scale.z = Z_EXAGGERATION
    return obj


def add_point_nodes(obj):
    """Mesh vertices → rendered points, colored by the PLY vertex colors."""
    mod = obj.modifiers.new("Points", "NODES")
    ng = bpy.data.node_groups.new("MeshToPoints", "GeometryNodeTree")
    mod.node_group = ng
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nodes, links = ng.nodes, ng.links
    n_in = nodes.new("NodeGroupInput")
    n_out = nodes.new("NodeGroupOutput")
    to_pts = nodes.new("GeometryNodeMeshToPoints")
    to_pts.inputs["Radius"].default_value = POINT_RADIUS
    mat = nodes.new("GeometryNodeSetMaterial")
    mat.inputs[2].default_value = make_material()
    links.new(n_in.outputs[0], to_pts.inputs["Mesh"])
    links.new(to_pts.outputs[0], mat.inputs[0])
    links.new(mat.outputs[0], n_out.inputs[0])


def make_material():
    m = bpy.data.materials.new("PointCloud")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    attr = m.node_tree.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "Col"                       # PLY vertex color attribute
    m.node_tree.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    return m


def stage_scene(obj):
    dims = obj.dimensions
    cx, cy = obj.location.x + dims.x / 2, obj.location.y + dims.y / 2
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 4.0
    sun.rotation_euler = (0.9, 0.1, 2.4)              # low NW light, archaeology-style
    bpy.context.collection.objects.link(sun)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    cam.location = (cx, cy - dims.y * 1.1, dims.z * 6)
    cam.rotation_euler = (1.05, 0, 0)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    bpy.context.scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.01, 0.012, 0.02, 1)
    bpy.context.scene.render.engine = "BLENDER_EEVEE_NEXT" if hasattr(bpy.types, "SceneEEVEE") else "BLENDER_EEVEE"


if __name__ == "__main__":
    clean_scene()
    cloud = import_cloud(os.path.normpath(PLY))
    add_point_nodes(cloud)
    stage_scene(cloud)
    print("Scene staged. Orbit the viewport, or hit F12 to render when you want to.")
