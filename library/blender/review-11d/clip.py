"""Frames of the Review B clip: the default trot over the planted walk,
Shepard's coat and the donkey's proxy, a red dot under each planted paw.

    python library/blender/review-11d/clip.py OUT.blend TRACE FRAMES_DIR
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

import bpy                                                  # noqa: E402

from library.blender.shepard.skin import dress              # noqa: E402

LEGS = ("fl", "fr", "rl", "rr")


def main(blend, trace, out):
    T = json.loads(Path(trace).read_text())
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene
    block = next(b for b in T["blocks"] if b["id"] == "w")
    first, last = 1 + 2 * block["f0"], 1 + 2 * block["f1"]
    rigs = {n: sc.objects[n + ".quad"] for n in T["cast"]}
    for n, rig in rigs.items():
        if T["cast"][n]["animal"]["build"] == "sheepdog":
            dress(rig)
    red = bpy.data.materials.new("contact")
    red.diffuse_color = (0.85, 0.05, 0.05, 1)
    dark = bpy.data.materials.new("ground")
    dark.diffuse_color = (0.25, 0.27, 0.3, 1)

    def soles(f):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        out = {}
        for n, rig in rigs.items():
            ev = rig.evaluated_get(dg)
            for leg in LEGS:
                out[n, leg] = ev.matrix_world @ ev.pose.bones[
                    leg + "_sole"].head
        return out

    seen = {f: soles(f) for f in range(first - 1, last + 2)}
    for n in rigs:
        z = seen[first][n, "fl"].z
        # behind the far paws, and as high as they appear from there
        y = seen[first][n, "fr"].y + 0.2
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, y, z - 0.03))
        bar = bpy.context.object
        bar.scale = (14, 0.02, 0.02)
        bar.data.materials.append(dark)
        for leg in LEGS:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05)
            dot = bpy.context.object
            dot.data.materials.append(red)
            for f in range(first, last + 1):
                a, b, c = (seen[g][n, leg] for g in (f - 1, f, f + 1))
                down = min((a - b).length, (b - c).length) < 0.0015 \
                    and abs(b.z - z) < 0.002
                dot.location = (b.x, b.y - 0.3, z - 0.09)
                dot.hide_render = not down
                dot.keyframe_insert("location", frame=f)
                dot.keyframe_insert("hide_render", frame=f)
    keep = {o.name for n in rigs for o in sc.objects
            if o.name.startswith(n + ".quad")}
    for o in list(sc.objects):
        big = o.type == "MESH" and max(o.dimensions) > 14.5
        if big and o.name not in keep:
            bpy.data.objects.remove(o)
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_cavity = "STUDIO", "MATERIAL", True
    sh.background_type = "VIEWPORT"
    sh.background_color = (0.72, 0.76, 0.8)
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "PNG"
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.resolution_percentage = 100
    for f in range(first, last + 1):
        sc.frame_set(f)
        sc.render.filepath = str(Path(out) / f"{f - first + 1:04d}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
