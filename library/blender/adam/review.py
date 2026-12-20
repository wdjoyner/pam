"""Render labeled comparison sheets from saved Adam studies (bpy + Pillow)."""
import argparse
from pathlib import Path
import sys

import bpy
from PIL import Image, ImageDraw, ImageFont

from build_adam import diagnostic_camera


def render(path, frame, view, name):
    if bpy.data.filepath != str(path):
        bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    scene.frame_set(frame)
    visible = [o for o in scene.objects if o.name.endswith("_trousers") and not o.hide_render]
    assert len(visible) == 1
    diagnostic_camera(scene, visible, view != "side")
    camera = scene.camera
    if view in ("hip", "knee"):
        rig = visible[0].parent
        bone = rig.pose.bones["rhip-rknee"]
        point = rig.matrix_world @ (bone.head if view == "hip" else bone.tail)
        camera.location = point + camera.rotation_euler.to_matrix().col[2]*8
        camera.data.ortho_scale = 1.15
    else:
        camera.data.ortho_scale *= .89
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24
    scene.render.filepath = str(name)
    bpy.ops.render.render(write_still=True)


def sheet(out, name, title, subtitle, rows):
    width, height = 480, 524
    image = Image.new("RGB", (width*len(rows[0]), 114+height*len(rows)), "#152032")
    draw = ImageDraw.Draw(image)
    label = ImageFont.truetype("DejaVuSans.ttf", 20)
    heading = ImageFont.truetype("DejaVuSans-Bold.ttf", 38)
    draw.text((22, 14), title, fill="white", font=heading)
    draw.text((24, 68), subtitle, fill="#91dacc", font=label)
    for j, row in enumerate(rows):
        for i, (path, frame, view, caption) in enumerate(row):
            x, y = width*i, 114+height*j
            png = out/f"{name}-{j}-{i}.png"
            render(path, frame, view, png)
            with Image.open(png) as im:
                image.paste(im.convert("RGB").resize((width-4, width-4), Image.Resampling.LANCZOS), (x+2, y))
            draw.text((x+15, y+485), caption, fill="white", font=label)
    image.save(out/f"{name}.jpg", quality=94, subsampling=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("study", type=Path)
    parser.add_argument("film", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    out = args.output.resolve()
    out.mkdir(exist_ok=True, parents=True)
    paint = args.study.resolve()/"paint/lift/adam.blend"
    fabric = args.study.resolve()/"fabric/lift/adam.blend"
    sheet(out, "review", "Adam   /   Silhouette and finish",
          "10d    •    Lifted study    /    Charcoal trousers    /    Cycles CPU    /    No shoes or torso",
          [[(path, f, view, f"{finish}   ·   {pose}   ·   {angle}") for path, finish in
            ((paint,"Paint"),(fabric,"Fabric")) for view, angle in (("side","Side"),("angle","¾"))]
           for f, pose in ((1,"Standing"), (11,"Right 90°"), (28,"Left 90°"))] +
          [[(path,11,view,f"{finish}   ·   {view}   ·   90°") for path,finish in
            ((paint,"Paint"),(fabric,"Fabric")) for view in ("hip","knee")]])
    sheet(out, "stress", "Adam   /   Bend and stretch",
          "10d    •    Lifted study    /    Matte paint    /    Requested angles before depth reconstruction",
          [[(paint,f,"side",f"Knee only   ·   {a}°") for f,a in ((3,52.5),(4,90),(5,120),(8,165))],
           [(paint,f,"angle",f"Hip + knee   ·   {a}°") for f,a in ((12,120),(13,135),(14,150),(15,165))],
           [(paint,f,"angle",f"{side}   ·   thigh ×{u}   /   shin ×{l}") for f,side,u,l in
            ((16,"R",.5,1.4),(33,"L",.5,1.4),(17,"R",.6,1.2),(34,"L",.6,1.2))]])
    sheet(out, "chair", "Pebble Trouble   /   Scene 1",
          "10d    •    Traced chair and joints    /    Blender frames    /    Matte paint    /    Diagnostic camera",
          [[(args.film.resolve()/f"paint/{mode}/adam.blend",f,view,f"{mode.title()}   ·   {label}   ·   F{f}")
            for f,view,label in ((35,"angle","Descent"),(45,"angle","Contact"),(241,"side","Hold"),(241,"angle","Hold"))]
           for mode in ("planar","lift")])
