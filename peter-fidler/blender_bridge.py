import bpy
import os

def create_cinematic_terrain(filepath, name="LiDAR_Terrain"):
    """
    Import a GeoTIFF as a high-resolution mesh with displacement.
    """
    # 1. Create a plane
    bpy.ops.mesh.primitive_plane_add(size=10, enter_editmode=False, align='WORLD', location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name

    # 2. Add subdivision surface (simple)
    subsurf = obj.modifiers.new(name="Subsurf", type='SUBSURF')
    subsurf.subdivision_type = 'SIMPLE'
    subsurf.levels = 6
    subsurf.render_levels = 8

    # 3. Add displacement
    displace = obj.modifiers.new(name="Displace", type='DISPLACE')
    
    # Create texture
    tex = bpy.data.textures.new(name + "_Heightmap", type='IMAGE')
    try:
        img = bpy.data.images.load(filepath)
        tex.image = img
    except Exception as e:
        print(f"Error loading image: {e}")
        return

    displace.texture = tex
    displace.strength = 1.5
    
    # 4. Set up cinematic material
    mat = bpy.data.materials.new(name=name + "_Material")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    
    # Simple cinematic look: dark reflective surface
    principled = nodes.get("Principled BSDF")
    principled.inputs['Base Color'].default_value = (0.01, 0.02, 0.05, 1.0) # Dark Blue
    principled.inputs['Roughness'].default_value = 0.1
    principled.inputs['Metallic'].default_value = 0.5
    
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)

    print(f"Imported {filepath} into Blender.")

# Example usage:
# create_cinematic_terrain("C:/path/to/your/lidar.tif")
