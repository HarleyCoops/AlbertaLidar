# Push runner: drives build_scene.py inside Blender over the BlenderMCP socket.
# Usage: python push_scene.py <stage_group>
#   groups: load | base | points | save | render | all
import json
import socket
import sys
import time

HOST, PORT = "localhost", 9876
BUILD = r"C:\Users\chris\AlbertaLidar\EmeralLake\blender\build_scene.py"


def mcp(code, timeout=600):
    cmd = json.dumps({"type": "execute_code", "params": {"code": code}}).encode()
    s = socket.create_connection((HOST, PORT), timeout=15)
    s.sendall(cmd)
    buf = b""
    deadline = time.time() + timeout
    try:
        while time.time() < deadline:
            try:
                chunk = s.recv(65536)
            except socket.timeout:
                continue
            if not chunk:
                break
            buf += chunk
            try:
                return json.loads(buf.decode())
            except json.JSONDecodeError:
                continue
        raise TimeoutError("no complete response from Blender MCP")
    finally:
        s.close()


def run_stage(name, code):
    t0 = time.time()
    resp = mcp(code)
    dt = time.time() - t0
    if resp.get("status") != "success":
        print(f"!! {name} FAILED after {dt:.1f}s")
        print(json.dumps(resp, indent=2)[:2000])
        sys.exit(1)
    inner = resp.get("result", {})
    out = inner.get("result", "") if isinstance(inner, dict) else str(inner)
    print(f"** {name} ok ({dt:.1f}s)")
    if out.strip():
        print(out.strip()[:1500])


def ns_call(expr):
    return f"import bpy\nns = bpy.app.driver_namespace['EM']\n{expr}"


def main(group):
    if group in ("load", "all"):
        run_stage("load module",
                  f"import runpy, bpy\nbpy.app.driver_namespace['EM'] = runpy.run_path(r'{BUILD}')\nprint('module loaded')")
    if group in ("base", "all"):
        run_stage("clean scene", ns_call("ns['clean_scene']()"))
        run_stage("terrain mesh", ns_call("ns['stage_terrain']()"))
        run_stage("water+markers", ns_call("ns['stage_water_markers']()"))
        run_stage("rig", ns_call("ns['stage_rig']()"))
    if group in ("points", "all"):
        run_stage("GN point cloud", ns_call("ns['stage_points']()"))
    if group in ("save", "all"):
        run_stage("save blend", ns_call("ns['stage_save']()"))
    if group in ("render", "all"):
        run_stage("render 3 stills", ns_call("print('\\n'.join(ns['stage_render']()))"))
    if group == "fixup2":
        run_stage("reload module",
                  f"import runpy, bpy\nbpy.app.driver_namespace['EM'] = runpy.run_path(r'{BUILD}')\nprint('reloaded')")
        run_stage("apply fixup2", ns_call("ns['stage_fixup2']()"))
        run_stage("re-render all", ns_call(
            "scene = bpy.context.scene\n"
            "import os\n"
            "for f, c in [('blender_postcard.png', 'Postcard'), ('blender_cirque.png', 'Cirque'), ('blender_map.png', 'Map')]:\n"
            "    scene.camera = bpy.data.objects[c]\n"
            "    scene.render.filepath = os.path.join(ns['RENDER_DIR'], f)\n"
            "    bpy.ops.render.render(write_still=True)\n"
            "    print('re-rendered', f)\n"
            "bpy.ops.wm.save_as_mainfile(filepath=ns['BLEND_PATH'])\n"
            "print('saved')"))
    if group == "fixup":
        run_stage("reload module",
                  f"import runpy, bpy\nbpy.app.driver_namespace['EM'] = runpy.run_path(r'{BUILD}')\nprint('reloaded')")
        run_stage("apply fixup", ns_call("ns['stage_fixup']()"))
        run_stage("re-render postcard+map", ns_call(
            "scene = bpy.context.scene\n"
            "import os\n"
            "for f, c in [('blender_postcard.png', 'Postcard'), ('blender_map.png', 'Map')]:\n"
            "    scene.camera = bpy.data.objects[c]\n"
            "    scene.render.filepath = os.path.join(ns['RENDER_DIR'], f)\n"
            "    bpy.ops.render.render(write_still=True)\n"
            "    print('re-rendered', f)\n"
            "bpy.ops.wm.save_as_mainfile(filepath=ns['BLEND_PATH'])\n"
            "print('saved')"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
