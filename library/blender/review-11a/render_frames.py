"""
Milestone 11a: render chosen Blender frames of a saved scene as PNG.

    python render_frames.py scene.blend outdir FRAMES [--res WxH]
        [--shift NAME=dy[,NAME=dy]] [--border x0,y0,x1,y1] [--tag TEXT]

FRAMES is a comma list of Blender frames.  --shift moves a figure in
depth for the render only (a staging study; Blender y, negative toward
the camera).  --border renders only that part of the frame (fractions of
the frame from the lower left) and crops to it.  The saved scene is not
changed.  Prints the seconds each frame took.
"""
import sys
import time

import bpy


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
    for item in (opt("--shift") or "").split(","):
        if item:
            nm, dy = item.split("=")
            bpy.data.objects[nm].delta_location.y = float(dy)
    border = opt("--border")
    if border:
        x0, y0, x1, y1 = (float(v) for v in border.split(","))
        sc.render.use_border = True
        sc.render.use_crop_to_border = True
        sc.render.border_min_x, sc.render.border_min_y = x0, y0
        sc.render.border_max_x, sc.render.border_max_y = x1, y1
    sc.render.image_settings.file_format = "PNG"
    tag = opt("--tag", "")
    print("engine", sc.render.engine, sc.render.resolution_x,
          sc.render.resolution_y)
    for f in frames:
        t = time.time()
        sc.frame_set(f)
        sc.render.filepath = f"{out}/b{f:05d}{tag}.png"
        bpy.ops.render.render(write_still=True)
        print("frame", f, round(time.time() - t, 1), "s", flush=True)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv
         else sys.argv[1:])
