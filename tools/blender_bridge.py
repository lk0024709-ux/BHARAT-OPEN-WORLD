#!/usr/bin/env python3
"""
Blender MCP Bridge Client for BHARAT: OPEN WORLD.
Connects to the user's running blender_mcp_addon.py TCP server (127.0.0.1:9876),
runs bpy modeling/PBR scripts, and streams exported .glb models directly back
into the repository over the local TCP socket (Android sandbox safe).
"""
import argparse
import base64
import json
import pathlib
import socket
import sys


def send_command(host: str, port: int, payload: dict, timeout: float = 35.0) -> dict:
    raw = (json.dumps(payload) + "\n").encode("utf-8")
    with socket.create_connection((host, port), timeout=timeout) as sock:
        sock.settimeout(timeout)
        sock.sendall(raw)
        buf = b""
        while b"\n" not in buf:
            chunk = sock.recv(65536)
            if not chunk:
                break
            buf += chunk
    line = buf.split(b"\n", 1)[0].decode("utf-8", errors="replace").strip()
    if not line:
        return {"ok": False, "error": "Empty response from Blender MCP Bridge"}
    return json.loads(line)


def upload_bytes_to_blender(host: str, port: int, remote_name: str, data: bytes, chunk_size: int = 384 * 1024) -> bool:
    init_code = f"""
import os, tempfile
p = os.path.join(tempfile.gettempdir(), {remote_name!r})
if os.path.exists(p): os.remove(p)
print("READY:" + p)
"""
    r = send_command(host, port, {"action": "execute_blender_code", "params": {"code": init_code}}, timeout=30.0)
    if not r.get("ok"):
        print("Upload init failed:", json.dumps(r, indent=2), file=sys.stderr)
        return False
    for off in range(0, len(data), chunk_size):
        b64 = base64.b64encode(data[off:off + chunk_size]).decode("ascii")
        append_code = f"""
import base64, os, tempfile
p = os.path.join(tempfile.gettempdir(), {remote_name!r})
with open(p, "ab") as f:
    f.write(base64.b64decode({b64!r}))
"""
        r = send_command(host, port, {"action": "execute_blender_code", "params": {"code": append_code}}, timeout=30.0)
        if not r.get("ok"):
            print("Upload chunk failed:", json.dumps(r, indent=2), file=sys.stderr)
            return False
    return True


def cmd_import_glb(host: str, port: int, in_path: pathlib.Path, clear_scene: bool) -> int:
    data = in_path.read_bytes()
    remote_name = f"antigem_import_{in_path.name}"
    if not upload_bytes_to_blender(host, port, remote_name, data):
        return 1
    imp_code = f"""
import os, tempfile, bpy
if {bool(clear_scene)}:
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
p = os.path.join(tempfile.gettempdir(), {remote_name!r})
bpy.ops.import_scene.gltf(filepath=p)
if os.path.exists(p):
    os.remove(p)
for win in bpy.context.window_manager.windows:
    for area in win.screen.areas:
        if area.type == 'VIEW_3D':
            for sp in area.spaces:
                if sp.type == 'VIEW_3D':
                    sp.shading.type = 'MATERIAL'
print("IMPORTED:", [o.name for o in bpy.context.scene.objects])
"""
    r = send_command(host, port, {"action": "execute_blender_code", "params": {"code": imp_code}}, timeout=45.0)
    print(json.dumps(r, indent=2))
    return 0 if r.get("ok") else 1


def cmd_export_glb(host: str, port: int, out_path: pathlib.Path, selected_only: bool) -> int:
    code = f"""
import base64, os, tempfile, bpy
fd, tmp_glb = tempfile.mkstemp(suffix=".glb")
os.close(fd)
bpy.ops.export_scene.gltf(
    filepath=tmp_glb,
    export_format="GLB",
    use_selection={bool(selected_only)},
    export_apply=True,
    export_materials="EXPORT",
    export_texcoords=True,
    export_normals=True,
)
with open(tmp_glb, "rb") as f:
    b64 = base64.b64encode(f.read()).decode("ascii")
os.remove(tmp_glb)
print("GLB_B64_START:" + b64 + ":GLB_B64_END")
"""
    resp = send_command(host, port, {"action": "execute_blender_code", "params": {"code": code}}, timeout=45.0)
    if not resp.get("ok"):
        print("Export failed:", json.dumps(resp, indent=2), file=sys.stderr)
        return 1
    stdout = resp.get("result", {}).get("stdout", "")
    start_marker = "GLB_B64_START:"
    end_marker = ":GLB_B64_END"
    if start_marker not in stdout or end_marker not in stdout:
        print("Missing GLB payload in Blender stdout:", stdout, file=sys.stderr)
        return 1
    b64_data = stdout.split(start_marker, 1)[1].split(end_marker, 1)[0]
    glb_bytes = base64.b64decode(b64_data)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(glb_bytes)
    print(f"Exported {out_path} ({len(glb_bytes)} bytes) directly from Blender!")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="BHARAT: OPEN WORLD Blender MCP Bridge Client")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9876)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("ping")
    sub.add_parser("scene")

    p_exec = sub.add_parser("exec")
    p_exec.add_argument("script", type=pathlib.Path)

    p_imp = sub.add_parser("import")
    p_imp.add_argument("input", type=pathlib.Path)
    p_imp.add_argument("--clear", action="store_true")

    p_exp = sub.add_parser("export")
    p_exp.add_argument("output", type=pathlib.Path)
    p_exp.add_argument("--selected", action="store_true")

    args = parser.parse_args()
    if args.cmd == "ping":
        resp = send_command(args.host, args.port, {"action": "ping"})
        print(json.dumps(resp, indent=2))
        return 0 if resp.get("ok") else 1
    if args.cmd == "scene":
        resp = send_command(args.host, args.port, {"action": "get_scene_info"})
        print(json.dumps(resp, indent=2))
        return 0 if resp.get("ok") else 1
    if args.cmd == "exec":
        code = args.script.read_text(encoding="utf-8")
        resp = send_command(args.host, args.port, {"action": "execute_blender_code", "params": {"code": code}}, timeout=45.0)
        print(json.dumps(resp, indent=2))
        return 0 if resp.get("ok") else 1
    if args.cmd == "import":
        return cmd_import_glb(args.host, args.port, args.input, args.clear)
    if args.cmd == "export":
        return cmd_export_glb(args.host, args.port, args.output, args.selected)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
