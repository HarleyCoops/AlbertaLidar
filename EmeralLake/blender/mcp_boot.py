# Boot helper: enable the BlenderMCP addon and start its socket server.
# Launched as: blender.exe --python mcp_boot.py
import bpy

print("[mcp_boot] booting …")
try:
    bpy.ops.preferences.addon_enable(module="blender_mcp_addon")
    print("[mcp_boot] addon enabled")
except Exception as e:
    print("[mcp_boot] addon enable note:", e)

try:
    bpy.ops.blendermcp.start_server()
    print("[mcp_boot] server start requested")
except Exception as e:
    print("[mcp_boot] start_server note:", e)

print("[mcp_boot] done")
