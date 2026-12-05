# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright"]
# ///
"""Make docs/readme/* from public Poly Haven assets (CC0).

Usage: uv run scripts/readme_media.py
Needs network access, Blender, rsvg-convert, jq, ImageMagick, ffmpeg with libwebp
and Chromium (CHROMIUM, default /usr/bin/chromium).
"""
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "docs" / "readme"
WORK = Path("/tmp/scene-assets-demo")
CHROMIUM = os.environ.get("CHROMIUM", "/usr/bin/chromium")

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


def colour(text):
    out = html.escape(text)
    out = re.sub(r'(&quot;[^&]*?&quot;)(:)', r'<span class="k">\1</span>\2', out)
    out = re.sub(r'(: )(&quot;.*?&quot;)', r'\1<span class="s">\2</span>', out)
    out = re.sub(r'(: )(\d+)', r'\1<span class="n">\2</span>', out)
    return out


def terminal(blocks, theme, title, height=None):
    """A terminal window. With a height, it shows the newest lines, like a scrolled terminal."""
    body = "".join(f'<div class="cmd"><span class="p">$</span> {html.escape(c)}</div><div class="out">{colour(o)}</div>' for c, o in blocks)
    dark = theme == "dark"
    box = f"height:{height}px;" if height else ""
    return f"""<!doctype html><meta charset="utf-8"><style>
    *{{margin:0;box-sizing:border-box}}
    html,body{{background:transparent}}
    body{{padding:28px;width:{960}px}}
    .win{{border-radius:{0 if height else 12}px;overflow:hidden;background:{'#16181d' if dark else '#ffffff'};
      border:1px solid {'#2c2f36' if dark else '#d9dbe0'};box-shadow:0 14px 36px rgba(0,0,0,{'.45' if dark else '.14'})}}
    .bar{{height:38px;display:flex;align-items:center;gap:8px;padding:0 14px;background:{'#1e2128' if dark else '#f3f4f6'};
      border-bottom:1px solid {'#2c2f36' if dark else '#e3e5e9'};font:500 13px 'Noto Sans','Liberation Sans',sans-serif;color:{'#8b919c' if dark else '#6b7280'}}}
    .d{{width:12px;height:12px;border-radius:50%}}.bar span.t{{margin-left:10px}}
    pre{{{box}overflow:hidden;padding:16px 20px 20px;font:13.5px/1.5 'JetBrains Mono','JetBrainsMono Nerd Font','DejaVu Sans Mono','Noto Sans Mono',monospace;
      color:{'#d7dae0' if dark else '#24292f'};white-space:pre-wrap;overflow-wrap:anywhere}}
    .cmd{{padding-left:2ch;text-indent:-2ch;color:{'#f5f5f7' if dark else '#111'};font-weight:600;margin-top:6px}}.cmd:first-child{{margin-top:0}}
    .p{{color:{'#3dd68c' if dark else '#1a7f37'}}}
    .out{{color:{'#aab0bb' if dark else '#4b5563'}}}
    .k{{color:{'#7cb7ff' if dark else '#0550ae'}}}.s{{color:{'#e6c07b' if dark else '#953800'}}}.n{{color:{'#d19afe' if dark else '#8250df'}}}
    </style><body><div class="win"><div class="bar"><i class="d" style="background:#ff5f57"></i><i class="d" style="background:#febc2e"></i>
    <i class="d" style="background:#28c840"></i><span class="t">{html.escape(title)}</span></div><pre>{body}</pre></div></body>"""


def capture(page, markup, path, width=1016):
    page.set_viewport_size({"width": width, "height": 400})
    page.set_content(markup)
    page.wait_for_timeout(150)
    page.locator("body").screenshot(path=str(path), omit_background=True)


def main():
    for tool in ("blender", "rsvg-convert", "jq", "magick", "ffmpeg"):
        if not shutil.which(tool):
            sys.exit(f"readme_media: {tool} is not on PATH")
    shutil.rmtree(WORK, ignore_errors=True)
    (WORK / "bin").mkdir(parents=True)
    OUT.mkdir(parents=True, exist_ok=True)
    shim = WORK / "bin" / "scene-assets"
    shim.write_text(f'#!/bin/sh\nPYTHONPATH="{REPO}" exec "{sys.executable}" -m scene_assets "$@"\n')
    shim.chmod(0o755)
    env = {**os.environ, "PATH": f"{shim.parent}:{os.environ['PATH']}"}

    find = session(FIND, env)
    session(SETUP, env)
    compare = session([COMPARE], env)
    (WORK / "room.py").write_text(ROOM)
    (WORK / "render.py").write_text(RENDER)
    run(["blender", "-b", "--factory-startup", "--python-exit-code", "1", "-P", "room.py", "--", str(WORK / "room.blend")], cwd=WORK, capture_output=True)
    imports = session(IMPORT, env)
    run(["blender", "-b", "--factory-startup", "--disable-autoexec", "room-3.blend", "--python-exit-code", "1", "-P", "render.py", "--",
         str(WORK / "render.png")], cwd=WORK, capture_output=True)

    # The real sheet and render, at README size.
    run(["rsvg-convert", "-z", "2", "-o", str(WORK / "sheet.png"), str(WORK / "chairs.svg")])
    run(["magick", str(WORK / "sheet.png"), "-strip", "-define", "png:compression-level=9", str(OUT / "sheet.png")])
    run(["magick", str(WORK / "render.png"), "-strip", "-quality", "88", str(OUT / "render.jpg")])

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROMIUM)
        page = browser.new_page(device_scale_factor=2)
        for theme in ("light", "dark"):
            capture(page, terminal(find, theme, "Find and pin"), OUT / f"find-{theme}.png")
            capture(page, terminal(compare + imports, theme, "Compare and import"), OUT / f"import-{theme}.png")

        # Demo: the same session typed out in the dark terminal, then the render.
        frames, blocks = [], find + compare + imports
        frame_dir = WORK / "frames"
        frame_dir.mkdir()
        page = browser.new_page(device_scale_factor=1)

        def snap(shown, hold=1):
            page.set_viewport_size({"width": 1016, "height": 600})
            page.set_content(terminal(shown, "dark", "scene-assets", height=444))
            page.evaluate("document.fonts.ready.then(() => { const p = document.querySelector('pre'); p.scrollTop = p.scrollHeight; })")
            path = frame_dir / f"{len(frames):04d}.png"
            page.locator(".win").screenshot(path=str(path))
            frames.append((path, hold))

        shown = []
        for command, output in blocks:
            for n in range(0, len(command) + 1, 4):
                snap(shown + [(command[:n], "")])
            lines = output.splitlines(keepends=True)
            for n in range(1, len(lines) + 1, max(1, len(lines) // 6)):
                snap(shown + [(command, "".join(lines[:n]))])
            shown.append((command, output))
            snap(shown, hold=14)
        # Show the render of the saved scene.
        page.set_content(f"""<body style="margin:0;padding:28px;width:960px;background:#0e0f11">
          <img src="data:image/jpeg;base64,{__import__('base64').b64encode((OUT / 'render.jpg').read_bytes()).decode()}"
          style="display:block;width:960px;height:483px;object-fit:cover"></body>""")
        page.wait_for_timeout(200)
        path = frame_dir / f"{len(frames):04d}.png"
        page.locator("img").screenshot(path=str(path))
        size = run(["magick", "identify", "-format", "%wx%h", str(frames[0][0])], capture_output=True).stdout
        run(["magick", str(path), "-resize", f"{size}^", "-gravity", "center", "-extent", size, str(path)])
        frames.append((path, 60))
        listing = "".join(f"file '{f}'\nduration {hold / 20:.2f}\n" for f, hold in frames) + f"file '{frames[-1][0]}'\n"
        (WORK / "frames.txt").write_text(listing)
        run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(WORK / "frames.txt"),
             "-vf", "fps=20,scale=880:-1:flags=lanczos", "-c:v", "libwebp_anim", "-lossless", "0", "-quality", "82",
             "-loop", "0", str(OUT / "demo.webp")])

        # Banner: name, claim, the render and the compare sheet.
        def data(path, mime):
            return f"data:{mime};base64,{__import__('base64').b64encode(path.read_bytes()).decode()}"
        page = browser.new_page(device_scale_factor=2, viewport={"width": 1280, "height": 560})
        page.set_content(f"""<!doctype html><style>*{{margin:0;box-sizing:border-box}}
          body{{width:1280px;height:560px;overflow:hidden;background:#0e0f11;color:#f5f5f7;position:relative;font-family:'Noto Sans','Liberation Sans',sans-serif}}
          .glow{{position:absolute;inset:0;background:radial-gradient(700px 420px at 80% 35%,rgba(222,140,60,.20),transparent 70%),radial-gradient(600px 400px at 8% 100%,rgba(70,110,230,.16),transparent 70%)}}
          .copy{{position:absolute;left:80px;top:150px;width:470px}}
          .mark{{font:600 22px 'JetBrains Mono','JetBrainsMono Nerd Font',monospace;color:#c9c9ce}}.mark b{{color:#3dd68c}}
          h1{{font-size:54px;line-height:1.06;font-weight:700;letter-spacing:-.03em;margin:24px 0 18px}}h1 span{{color:#f0a35e}}
          p{{font-size:20px;line-height:1.45;color:#a1a1aa}}
          img{{position:absolute;border-radius:10px;box-shadow:0 30px 60px rgba(0,0,0,.55)}}
          .r{{left:600px;top:58px;width:600px}}.s{{left:560px;top:352px;width:420px;border:1px solid #333}}</style>
          <div class="glow"></div><div class="copy"><div class="mark"><b>$</b> scene-assets</div>
          <h1>Library assets,<br><span>pinned into Blender.</span></h1>
          <p>Find, pin, compare and import models, materials and HDRIs. Each scene keeps its sources and checksums.</p></div>
          <img class="r" src="{data(OUT / 'render.jpg', 'image/jpeg')}"><img class="s" src="{data(OUT / 'sheet.png', 'image/png')}">""")
        page.wait_for_timeout(300)
        page.screenshot(path=str(WORK / "banner.png"))
        browser.close()
    run(["magick", str(WORK / "banner.png"), "(", "+clone", "-alpha", "extract", "-fill", "black", "-colorize", "100", "-fill", "white",
         "-draw", "roundrectangle 0,0 %[fx:w-1],%[fx:h-1] 36,36", ")", "-alpha", "off", "-compose", "CopyOpacity", "-composite",
         "-strip", str(OUT / "banner.png")])
    print(json.dumps({p.name: p.stat().st_size for p in sorted(OUT.iterdir())}, indent=2))


if __name__ == "__main__":
    main()
