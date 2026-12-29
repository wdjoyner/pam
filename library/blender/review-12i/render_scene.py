"""Milestone 12i: render a saved scene to numbered pictures.

    blender -b SCENE.blend --python render_scene.py -- OUTDIR [--step N]
        [--res WxH] [--frames A-B]
or  python render_scene.py SCENE.blend OUTDIR [...]     (the bpy module)

Writes OUTDIR/00001.png and so on, numbered by Blender frame.  A picture that
is already there is kept, so a render that was stopped goes on where it left
off.  --step 2 renders every other frame, for a film at 15 frames a second.
The saved scene is not changed.
"""
import os
import sys
import time

import bpy

args = sys.argv[1:]
if "--" in args:
    args = args[args.index("--") + 1:]
else:
    bpy.ops.wm.open_mainfile(filepath=args.pop(0))


def option(name, default):
    return args[args.index(name) + 1] if name in args else default


out, step = os.path.abspath(args[0]), int(option("--step", 1))
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
if "--res" in args:
    sc.render.resolution_x, sc.render.resolution_y = (
        int(n) for n in option("--res", "").split("x"))
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
first, last = (int(n) for n in
               option("--frames", f"1-{sc.frame_end}").split("-"))
todo = [f for f in range(first, last + 1, step)
        if not os.path.exists(f"{out}/{f:05d}.png")]
start = time.time()
for i, f in enumerate(todo, 1):
    sc.frame_set(f)
    # Under another name until it is whole, so a stopped render leaves
    # no half-written picture behind.
    sc.render.filepath = f"{out}/unfinished.png"
    bpy.ops.render.render(write_still=True)
    os.replace(f"{out}/unfinished.png", f"{out}/{f:05d}.png")
    if i in (5, 20) or i % 100 == 0:
        each = (time.time() - start) / i
        print(f"{os.path.basename(out)}: {i} of {len(todo)} pictures, "
              f"{each:.1f} s each, about {each * (len(todo) - i) / 60:.0f} "
              "minutes to go in this scene", flush=True)
