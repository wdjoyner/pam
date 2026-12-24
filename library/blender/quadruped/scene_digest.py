"""PAM 11b.2. A digest of a saved scene, to show that a build is what it
was: without --quadrupeds altogether, and with it for everything that
is not an animal, its rider or what they carry.

    python library/blender/quadruped/scene_digest.py SCENE.blend
        [--step N] [--skip NAME,...] [--json OUT]

One SHA-256 over every object's name, type, parent, data name, mesh
size and constraints, and (on every Nth frame, default 10) its world
matrix and whether it renders, rounded to 1e-6.

--skip leaves out the objects of the named owners (a cast name, or the
start of a prop's name: "prop.meter"), and the armatures and proxies of
--quadrupeds ("NAME.quad...").  For each skipped cast name the result
counts the frames sampled on which any of its rigid meshes renders
("rendered"), and how many armature objects were left out.
"""
import hashlib
import json
import sys

import bpy


def digest(path, step=10, skip=()):
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    h = hashlib.sha256()

    def owner(o):
        for s in skip:
            if o.name == s or o.name.startswith(s + "."):
                return s
        return None

    every = sorted(bpy.data.objects, key=lambda o: o.name)
    objs = [o for o in every if owner(o) is None]
    quad = [o for o in every if owner(o) and ".quad" in o.name]
    rigid = {s: [o for o in every if owner(o) == s and ".quad" not in o.name
                 and o.type in ("MESH", "CURVE", "FONT")] for s in skip}
    rendered = {s: 0 for s in skip}
    for o in objs:
        size = len(o.data.vertices) if o.type == "MESH" else 0
        cons = [(con.type, con.target.name if getattr(con, "target", None)
                 else "", con.mute) for con in o.constraints]
        h.update(repr((o.name, o.type, o.parent.name if o.parent else "",
                       o.data.name if o.data else "", size, cons)).encode())
    for f in range(1, sc.frame_end + 1, step):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for o in objs:
            e = o.evaluated_get(dg)
            row = [round(v, 6) + 0.0 for r in e.matrix_world for v in r]
            h.update(repr((f, o.name, row, e.hide_render)).encode())
        for s, group in rigid.items():
            if any(not o.evaluated_get(dg).hide_render for o in group):
                rendered[s] += 1
    return dict(digest=h.hexdigest(), objects=len(objs),
                frames=sc.frame_end, rendered=rendered,
                skipped=dict(quad=len(quad),
                             other=len(every) - len(objs) - len(quad)))


def main(argv):
    step, skip, dest = 10, (), None
    if "--step" in argv:
        step = int(argv[argv.index("--step") + 1])
    if "--skip" in argv:
        skip = tuple(argv[argv.index("--skip") + 1].split(","))
    if "--json" in argv:
        dest = argv[argv.index("--json") + 1]
    out = digest([a for a in argv if a.endswith(".blend")][0], step, skip)
    text = json.dumps(out, indent=1)
    print(text)
    if dest:
        with open(dest, "w") as fh:
            fh.write(text + "\n")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv
         else sys.argv[1:])
