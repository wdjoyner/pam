"""
Read the Phase C4a props of a built .blend (test_macros.py).

    python blender_c4a_probe.py scene.blend

Prints one line, ``PROBE {...}``: the kind of every prop root's model,
the height of each vessel's drink and the turn of each box lid, book
page and swinging door on every keyed frame, and the socket empties.
"""
import json
import sys

import bpy


def main(blend):
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene
    kinds, drink, turn, sockets = set(), {}, {}, []
    for ob in bpy.data.objects:
        n = ob.name
        if n.startswith("socket."):
            sockets.append(n)
            continue
        if not n.startswith("prop."):
            continue
        name = n.split(".")[1]
        if n.endswith(".drink"):
            drink[name] = ob
            kinds.add("cup" if name == "cup" else "jug")
        elif n.endswith(".hinge"):
            turn[name] = (ob, 1 if name == "box" else 2)
            kinds.add("box" if name == "box" else "door")
        elif n.endswith(".spine"):
            turn[name] = (ob, 2)
            kinds.add("book")
    out = {"kinds": sorted(kinds), "drink": {}, "turn": {},
           "sockets": sorted(sockets)}
    for f in range(sc.frame_start, sc.frame_end + 1, 2):
        sc.frame_set(f)
        for name, ob in drink.items():
            out["drink"].setdefault(name, []).append(round(ob.scale[2], 5))
        for name, (ob, i) in turn.items():
            out["turn"].setdefault(name, []).append(
                round(abs(ob.rotation_euler[i]), 5))
    print("PROBE " + json.dumps(out))


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv \
        else sys.argv[1:]
    main(*argv)
