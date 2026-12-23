"""
Milestone 11a: render chosen Blender frames of a saved scene as PNG.

    python render_frames.py scene.blend outdir FRAMES [--res WxH]
        [--shift NAME=dy[,NAME=dy]] [--border x0,y0,x1,y1]
        [--name TEXT] [--meta FILE.json] [--trace-sha256 HEX]

FRAMES is a comma list of Blender frames.  --shift moves a figure in
depth for the render only (a staging study; Blender y, negative toward
the camera).  --border renders only that part of the frame (fractions of
the frame from the lower left) and crops to it.  The saved scene is not
changed.  A frame is written as outdir/NAME_FFFF.png (NAME defaults to
"b"); with "{f}" in NAME the frame number goes there instead.

--meta adds one record per frame to FILE.json (made if missing), keyed by
the PNG's name: the scene file and its SHA-256, the trace digest given by
--trace-sha256, the Blender and PAM frame (Blender 1 + 2f is PAM f; an
even Blender frame lies between two), the size, the engine and its
samples, the color management (view transform, look, exposure, gamma,
display), the camera at that frame (type, orthographic scale or lens,
position, rotation in degrees), the world color, the shift and border,
the seconds the render took, the SHA-256 of the file and of its decoded
RGBA pixels, and the Blender version.  Needs Pillow for the pixel digest.
"""
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy


def pixel_sha(path):
    from PIL import Image
    px = Image.open(path).convert("RGBA").tobytes()
    return hashlib.sha256(px).hexdigest()


def main(argv):
    blend, out, frames = argv[0], argv[1], [int(x) for x in argv[2].split(",")]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default

    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene
    res = opt("--res")
    if res:
        w, h = res.split("x")
        sc.render.resolution_x, sc.render.resolution_y = int(w), int(h)
    sc.render.resolution_percentage = 100
    shifts = {}
    for item in (opt("--shift") or "").split(","):
        if item:
            nm, dy = item.split("=")
            shifts[nm] = float(dy)
            bpy.data.objects[nm].delta_location.y = float(dy)
    border = opt("--border")
    if border:
        x0, y0, x1, y1 = (float(v) for v in border.split(","))
        sc.render.use_border = True
        sc.render.use_crop_to_border = True
        sc.render.border_min_x, sc.render.border_min_y = x0, y0
        sc.render.border_max_x, sc.render.border_max_y = x1, y1
    sc.render.image_settings.file_format = "PNG"
    name = opt("--name", "b")
    meta_path = opt("--meta")
    meta = {}
    if meta_path and Path(meta_path).exists():
        meta = json.loads(Path(meta_path).read_text())
    blend_sha = hashlib.sha256(Path(blend).read_bytes()).hexdigest()
    eevee = getattr(sc, "eevee", None)
    vs, ds = sc.view_settings, sc.display_settings
    world = sc.world
    print("engine", sc.render.engine, sc.render.resolution_x,
          sc.render.resolution_y)
    for f in frames:
        t = time.time()
        sc.frame_set(f)
        stem = name.replace("{f}", f"{f:04d}") if "{f}" in name \
            else f"{name}_{f:04d}"
        path = Path(out) / f"{stem}.png"
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        secs = round(time.time() - t, 1)
        print("frame", f, secs, "s", flush=True)
        if not meta_path:
            continue
        cam = sc.camera
        mw = cam.matrix_world
        rot = mw.to_euler("XYZ")
        bg = None
        if world and world.use_nodes:
            node = world.node_tree.nodes.get("Background")
            if node:
                bg = [round(v, 4) for v in node.inputs[0].default_value]
        meta[path.name] = {
            "scene_file": Path(blend).name, "scene_sha256": blend_sha,
            "trace_sha256": opt("--trace-sha256"),
            "blender_frame": f,
            "pam_frame": (f - 1) / 2 if (f - 1) % 2 == 0 else None,
            "between_pam_frames": None if (f - 1) % 2 == 0
            else [(f - 2) // 2, f // 2],
            "size": [sc.render.resolution_x, sc.render.resolution_y],
            "border": border,
            "engine": sc.render.engine,
            "samples": getattr(eevee, "taa_render_samples", None),
            "film_transparent": sc.render.film_transparent,
            "color": {"view_transform": vs.view_transform, "look": vs.look,
                      "exposure": round(vs.exposure, 4),
                      "gamma": round(vs.gamma, 4),
                      "display": ds.display_device},
            "camera": {
                "type": cam.data.type,
                "ortho_scale": round(cam.data.ortho_scale, 4)
                if cam.data.type == "ORTHO" else None,
                "lens": round(cam.data.lens, 3)
                if cam.data.type != "ORTHO" else None,
                "location": [round(v, 4) for v in mw.translation],
                "rotation_deg": [round(math.degrees(v), 3) for v in rot]},
            "world_color": bg,
            "shift": shifts or None,
            "seconds": secs,
            "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "pixels_sha256": pixel_sha(path),
            "blender": bpy.app.version_string}
        Path(meta_path).write_text(json.dumps(meta, indent=1, sort_keys=True))


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv
         else sys.argv[1:])
