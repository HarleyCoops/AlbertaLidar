# Emerald Lake Lodge — zoomable surface scene builder.
# Runs INSIDE Blender 4.3 (driven by push_scene.py over the BlenderMCP socket).
#
# Scene recipe follows pipeline/05_blender_import.py (Geometry Nodes point
# splats, "Col" attribute material, low NW sun, dark world, EEVEE), extended
# with a solid imagery-draped terrain mesh, an emerald water plane, site
# markers, and three framed cameras. Units: km, origin at AOI centre, VE 1.5.
import json
import math
import os

import bpy
import numpy as np

BLEND_DIR = os.path.dirname(os.path.abspath(__file__))
META = json.loads(open(os.path.join(BLEND_DIR, "scene_meta.json")).read())
GRID_NPY = META["grid_npy"]
PLY = META["ply"]
IMG_PNG = META["imagery_png"]
BLEND_PATH = os.path.join(BLEND_DIR, "EmeraldLakeLodge_Surface.blend")
RENDER_DIR = os.path.normpath(os.path.join(BLEND_DIR, "..", "renders"))

ROWS, COLS = META["shape"]
X0, X1, Y0, Y1 = META["extent_km"]
LAKE = META["lake"]
LODGE = META["lodge"]
PEAKS = META["peaks"]

CYAN = (0.0, 0.898, 1.0, 1.0)      # #00e5ff
AMBER = (1.0, 0.82, 0.4, 1.0)      # #ffd166
DARK = (0.050, 0.074, 0.106, 1.0)  # #0d1117


def log(msg):
    print(f"[emerald] {msg}")


def clean_scene():
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                  bpy.data.cameras, bpy.data.lights, bpy.data.node_groups):
        for item in list(block):
            try:
                block.remove(item)
            except Exception:
                pass
    log("scene cleaned")


def new_collection(name):
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if col.name not in [c.name for c in bpy.context.scene.collection.children]:
        bpy.context.scene.collection.children.link(col)
    return col


def move_to_collection(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def emission_material(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = color
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


# ------------------------------------------------------------------ terrain
def stage_terrain():
    col = new_collection("Terrain")
    z = np.load(GRID_NPY)  # rows x cols, km, VE baked
    xs = np.linspace(X0, X1, COLS)
    ys = np.linspace(Y1, Y0, ROWS)  # row 0 = north
    xx, yy = np.meshgrid(xs, ys)
    verts = np.stack([xx, yy, z], axis=-1).reshape(-1, 3).astype(np.float64)
    r, c = np.meshgrid(np.arange(ROWS - 1), np.arange(COLS - 1), indexing="ij")
    v0 = (r * COLS + c).ravel()
    faces = np.stack([v0, v0 + 1, v0 + 1 + COLS, v0 + COLS], axis=-1)
    mesh = bpy.data.meshes.new("EmeraldTerrain")
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    mesh.update()
    for p in mesh.polygons:
        p.use_smooth = True

    # planar UVs from grid position
    uv_layer = mesh.uv_layers.new(name="UVMap")
    loop_vi = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", loop_vi)
    vr = loop_vi // COLS
    vc = loop_vi % COLS
    uvs = np.stack([vc / (COLS - 1), 1.0 - vr / (ROWS - 1)], axis=-1).ravel()
    uv_layer.data.foreach_set("uv", uvs.astype(np.float32))

    obj = bpy.data.objects.new("EmeraldTerrain", mesh)
    col.objects.link(obj)

    mat = bpy.data.materials.new("TerrainImagery")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.95
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(IMG_PNG)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    obj.data.materials.append(mat)

    sub = obj.modifiers.new("Smooth", "SUBSURF")
    sub.subdivision_type = "CATMULL_CLARK"
    sub.levels = 1
    sub.render_levels = 1
    log(f"terrain mesh built: {len(verts)} verts, {len(faces)} quads")
    return obj


# ------------------------------------------------------------- water+markers
def stage_water_markers():
    col = new_collection("Markers")
    wcol = new_collection("Water")

    # emerald water sheet over the lake basin
    bpy.ops.mesh.primitive_plane_add(size=1)
    water = bpy.context.selected_objects[0]
    water.name = "EmeraldWater"
    water.scale = (0.95, 0.62, 1.0)
    water.location = (LAKE["local"][0], LAKE["local"][1], LAKE["z_km"] + 0.004)
    move_to_collection(water, wcol)
    wm = bpy.data.materials.new("EmeraldWater")
    wm.use_nodes = True
    bsdf = wm.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.0, 0.30, 0.26, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["Metallic"].default_value = 0.35
    bsdf.inputs["Emission Color"].default_value = (0.0, 0.20, 0.18, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.5
    water.data.materials.append(wm)
    log("water plane placed")

    def pin(name, local, z_km, color, beam=False, label=None):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, segments=16, ring_count=8)
        s = bpy.context.selected_objects[0]
        s.name = name
        s.location = (local[0], local[1], z_km + 0.03)
        s.data.materials.append(emission_material(name + "_mat", color, 4.0))
        move_to_collection(s, col)
        if beam:
            bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.55)
            b = bpy.context.selected_objects[0]
            b.name = name + "_beam"
            b.location = (local[0], local[1], z_km + 0.30)
            b.data.materials.append(emission_material(name + "_beam_mat", color, 7.0))
            move_to_collection(b, col)
        if label:
            cu = bpy.data.curves.new(name + "_label", "FONT")
            cu.body = label
            cu.align_x = "CENTER"
            cu.align_y = "CENTER"
            cu.size = 0.13
            t = bpy.data.objects.new(name + "_label", cu)
            t.location = (local[0], local[1], z_km + (0.62 if beam else 0.22))
            t.rotation_euler = (math.radians(90), 0, 0)
            cu.materials.append(emission_material(name + "_label_mat", color, 3.0))
            col.objects.link(t)

    pin("Lodge", LODGE["local"], LODGE["z_km"], CYAN, beam=True, label="Emerald Lake Lodge")
    for p in PEAKS:
        safe = p["name"].replace(" ", "_")
        pin(safe, p["local"], p["z_km"], AMBER, label=p["name"])
    log("markers placed")


# ---------------------------------------------------------------------- rig
def stage_rig():
    col = new_collection("Rig")
    scene = bpy.context.scene

    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 4.0
    sun.rotation_euler = (0.9, 0.1, 2.4)  # repo convention: low NW light
    col.objects.link(sun)

    world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = DARK
    bg.inputs[1].default_value = 0.45
    scene.world = world

    tgt = bpy.data.objects.new("LakeTarget", None)
    tgt.location = (LAKE["local"][0], LAKE["local"][1] + 0.35, 0.30)
    col.objects.link(tgt)

    def camera(name, loc, lens, ortho=None, dof=False):
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        cam.location = loc
        if ortho:
            cam.data.type = "ORTHO"
            cam.data.ortho_scale = ortho
        cam.data.lens = lens
        con = cam.constraints.new("TRACK_TO")
        con.target = tgt
        con.track_axis = "TRACK_NEGATIVE_Z"
        con.up_axis = "UP_Y"
        if dof:
            cam.data.dof.use_dof = True
            cam.data.dof.focus_object = tgt
            cam.data.dof.aperture_fstop = 8.0
        col.objects.link(cam)
        return cam

    lx, ly = LAKE["local"]
    cams = {
        "Postcard": camera("Postcard", (lx + 0.55, ly - 3.6, 1.55), 40, dof=True),
        "Cirque": camera("Cirque", (-6.8, -7.2, 5.8), 32),
        "Map": camera("Map", (0, 0, 13.0), 50, ortho=12.4),
    }
    scene.camera = cams["Postcard"]

    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.image_settings.file_format = "PNG"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.unit_settings.system = "METRIC"
    try:
        scene.unit_settings.length_unit = "KILOMETERS"
    except Exception:
        pass
    log("rig staged (sun, world, 3 cameras, EEVEE)")
    return cams


# -------------------------------------------------------------- point cloud
def stage_points():
    col = new_collection("PointCloud_GN")
    if hasattr(bpy.ops.wm, "ply_import"):
        bpy.ops.wm.ply_import(filepath=PLY)
    else:
        bpy.ops.import_mesh.ply(filepath=PLY)
    obj = bpy.context.selected_objects[0]
    obj.name = "EmeraldPoints"
    move_to_collection(obj, col)

    m = bpy.data.materials.new("PointCloud")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    attr = m.node_tree.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "Col"
    m.node_tree.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9

    mod = obj.modifiers.new("Points", "NODES")
    ng = bpy.data.node_groups.new("MeshToPoints", "GeometryNodeTree")
    mod.node_group = ng
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nodes, links = ng.nodes, ng.links
    n_in = nodes.new("NodeGroupInput")
    n_out = nodes.new("NodeGroupOutput")
    to_pts = nodes.new("GeometryNodeMeshToPoints")
    to_pts.inputs["Radius"].default_value = 0.021  # splat diameter >= point spacing
    mat = nodes.new("GeometryNodeSetMaterial")
    mat.inputs[2].default_value = m
    links.new(n_in.outputs[0], to_pts.inputs["Mesh"])
    links.new(to_pts.outputs[0], mat.inputs[0])
    links.new(mat.outputs[0], n_out.inputs[0])
    log("GN point cloud staged from PLY")
    return obj


# --------------------------------------------------------------- save+render
def stage_fixup3():
    """Water glare tame + Emerald Peak label lift."""
    wm = bpy.data.materials.get("EmeraldWater")
    if wm:
        bsdf = wm.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.0, 0.30, 0.27, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.24
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Emission Strength"].default_value = 0.5
    lbl = bpy.data.objects.get("Emerald_Peak_label")
    if lbl:
        p = next(p for p in PEAKS if p["name"] == "Emerald Peak")
        lbl.location = (p["local"][0], p["local"][1], p["z_km"] + 0.5)
    log("fixup3 applied")


def stage_fixup2():
    """True-shoreline water sheet + final postcard framing."""
    scene = bpy.context.scene
    old = bpy.data.objects.get("EmeraldWater")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    outline = LAKE.get("outline_local_km")
    wcol = bpy.data.collections.get("Water") or new_collection("Water")
    verts = [(x, y, LAKE["z_km"] + 0.004) for x, y in outline]
    mesh = bpy.data.meshes.new("EmeraldWaterMesh")
    mesh.from_pydata(verts, [], [list(range(len(verts)))])
    mesh.update()
    water = bpy.data.objects.new("EmeraldWater", mesh)
    wcol.objects.link(water)
    wm = bpy.data.materials.get("EmeraldWater") or bpy.data.materials.new("EmeraldWater")
    wm.use_nodes = True
    bsdf = wm.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.0, 0.26, 0.24, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.13
    bsdf.inputs["Metallic"].default_value = 0.05
    bsdf.inputs["Emission Color"].default_value = (0.0, 0.22, 0.20, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.35
    water.data.materials.append(wm)

    lx, ly = LAKE["local"]
    pc = bpy.data.objects["Postcard"]
    pc.location = (lx + 0.25, ly - 3.9, 0.78)
    pc.data.lens = 45
    bpy.data.objects["LakeTarget"].location = (lx, ly + 0.3, 0.45)

    lbl = bpy.data.objects.get("Lodge_label")
    if lbl:
        lbl.location = (LODGE["local"][0] + 0.32, LODGE["local"][1], LODGE["z_km"] + 0.72)
        lbl.data.size = 0.11
    beam = bpy.data.objects.get("Lodge_beam")
    if beam:
        beam.scale = (0.7, 0.7, 1.0)
    log("fixup2 applied: shoreline water, postcard framing")


def stage_fixup():
    """Framing fixes after first render review."""
    scene = bpy.context.scene
    # Map camera: true north-up orthographic (no track-to tilt)
    cam = bpy.data.objects["Map"]
    for c in list(cam.constraints):
        cam.constraints.remove(c)
    cam.rotation_euler = (0, 0, 0)
    cam.location = (0, 0, 13.0)
    # Postcard camera: low shoreline angle looking across the lake
    lx, ly = LAKE["local"]
    pc = bpy.data.objects["Postcard"]
    pc.location = (lx + 0.35, ly - 4.3, 0.55)
    pc.data.lens = 45
    tgt = bpy.data.objects["LakeTarget"]
    tgt.location = (lx, ly + 0.35, 0.50)
    # lodge label beside its beam, not pierced by it
    lbl = bpy.data.objects.get("Lodge_label")
    if lbl:
        lbl.location = (LODGE["local"][0] + 0.85, LODGE["local"][1], LODGE["z_km"] + 0.22)
    # water sheet sized to the true lake footprint
    w = bpy.data.objects.get("EmeraldWater")
    if w:
        w.scale = (0.80, 0.75, 1.0)
    log("fixup applied")


def stage_save():
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    log(f"saved {BLEND_PATH}")


def stage_render():
    shots = {
        "blender_postcard.png": "Postcard",
        "blender_cirque.png": "Cirque",
        "blender_map.png": "Map",
    }
    scene = bpy.context.scene
    out = []
    for fname, camname in shots.items():
        scene.camera = bpy.data.objects[camname]
        path = os.path.join(RENDER_DIR, fname)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        out.append(path)
        log(f"rendered {fname}")
    scene.camera = bpy.data.objects["Postcard"]
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    return out
