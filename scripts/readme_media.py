"""Make the README sheet and render in docs/readme/ from public Poly Haven assets (CC0).

Usage: python3 scripts/readme_media.py
Needs network access, Blender, rsvg-convert, jq and ImageMagick.
The banner comes from docs/readme/hero (design media).
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "docs" / "readme"
WORK = Path("/tmp/scene-assets-demo")

# The sample room: a 6 m floor with 2 m texture repeats and one camera. Assets come from the CLI.
ROOM = """
import bpy, sys
from mathutils import Vector
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
bpy.ops.mesh.primitive_plane_add(size=6)
floor = bpy.context.object
floor.name = "Floor"
for loop in floor.data.uv_layers.active.data:
    loop.uv *= 3
bpy.ops.object.camera_add(location=(2.3, -2.6, 1.35))
cam = bpy.context.object
cam.rotation_euler = (Vector((0, 0, 0.45)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 40
bpy.context.scene.camera = cam
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
"""
RENDER = """
import bpy, sys
s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.samples = 48
s.cycles.use_denoising = True
s.render.resolution_x, s.render.resolution_y = 1200, 800
s.render.filepath = sys.argv[-1]
bpy.ops.render.render(write_still=True)
"""

FIND = [
    "scene-assets search 'arm chair' --type models | jq -r '.assets[].asset_id'",
    "scene-assets fetch --asset-id modern_arm_chair_01 --resolution 1k --dest chairs/modern_arm_chair_01",
]
SETUP = [
    "scene-assets fetch --asset-id ArmChair_01 --resolution 1k --dest chairs/ArmChair_01",
    "scene-assets fetch --asset-id painted_wooden_chair_01 --resolution 1k --dest chairs/painted_wooden_chair_01",
    "scene-assets fetch --asset-id diagonal_parquet --resolution 1k --dest assets/floor",
    "scene-assets fetch --asset-id brown_photostudio_02 --resolution 1k --dest assets/studio",
]
COMPARE = "scene-assets sheet chairs/* --output chairs.svg | jq -r '.candidates[] | [.asset_id, .license, .bytes] | @tsv'"
IMPORT = [
    "scene-assets import assets/floor/manifest.json --scene room.blend --object Floor --output room-1.blend 2>>log",
    "scene-assets import chairs/modern_arm_chair_01/manifest.json --scene room-1.blend --output room-2.blend 2>>log",
    "scene-assets import assets/studio/manifest.json --scene room-2.blend --output room-3.blend 2>>log",
    "jq -r '.[] | [.asset_id, .license, .source_url] | @tsv' room-3.blend.assets.json",
]


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, text=True, **kw)


def shell(line, env):
    """Run one shown command line exactly as written and return its stdout."""
    print("$ " + line, file=sys.stderr)
    return run(["bash", "-o", "pipefail", "-c", line], cwd=WORK, env=env, capture_output=True).stdout


def session(lines, env):
    return [(line, shell(line, env)) for line in lines]


def main():
    for tool in ("blender", "rsvg-convert", "jq", "magick"):
        if not shutil.which(tool):
            sys.exit(f"readme_media: {tool} is not on PATH")
    shutil.rmtree(WORK, ignore_errors=True)
    (WORK / "bin").mkdir(parents=True)
    OUT.mkdir(parents=True, exist_ok=True)
    shim = WORK / "bin" / "scene-assets"
    shim.write_text(f'#!/bin/sh\nPYTHONPATH="{REPO}" exec "{sys.executable}" -m scene_assets "$@"\n')
    shim.chmod(0o755)
    env = {**os.environ, "PATH": f"{shim.parent}:{os.environ['PATH']}"}

    session(FIND + SETUP + [COMPARE], env)
    (WORK / "room.py").write_text(ROOM)
    (WORK / "render.py").write_text(RENDER)
    run(["blender", "-b", "--factory-startup", "--python-exit-code", "1", "-P", "room.py", "--", str(WORK / "room.blend")], cwd=WORK, capture_output=True)
    receipt = session(IMPORT, env)[-1][1]
    run(["blender", "-b", "--factory-startup", "--disable-autoexec", "room-3.blend", "--python-exit-code", "1", "-P", "render.py", "--",
         str(WORK / "render.png")], cwd=WORK, capture_output=True)

    # The real sheet and render, at README size.
    run(["rsvg-convert", "-z", "2", "-o", str(WORK / "sheet.png"), str(WORK / "chairs.svg")])
    run(["magick", str(WORK / "sheet.png"), "-strip", "-define", "png:compression-level=9", str(OUT / "sheet.png")])
    run(["magick", str(WORK / "render.png"), "-strip", "-quality", "88", str(OUT / "render.jpg")])

    print(receipt, file=sys.stderr)
    print(json.dumps({p.name: p.stat().st_size for p in sorted(OUT.iterdir())}, indent=2))


if __name__ == "__main__":
    main()
