"""A film's spoken lines, and a copy of the film timed to its voice clips.

    python library/voices/lines.py projects/balak-balaam OUTDIR [SCENE ...]

copies the project to OUTDIR/project and makes every line in it last as long
as its clip in voices/ (see speak.py), with a short silence after it.  The
project itself, whose timing is for reading speech bubbles, is not changed.
"""
import json
import math
import shutil
import sys
import wave
from pathlib import Path

FPS = 15


def scene_lines(steps, n):
    """[(line id, say step), ...] of scene *n*, in the order written."""
    out = []

    def walk(o):
        if isinstance(o, dict):
            if o.get("action") == "say" and o.get("text"):
                out.append(o)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(steps)
    return [(f"s{n}.l{i:02d}", s) for i, s in enumerate(out, 1)]


def join(steps):
    """A sentence that was cut to fit two speech bubbles is one line again:
    the scene's *steps*, changed in place."""
    out = []
    for s in steps:
        last = out[-1] if out else {}
        if (s.get("action") == last.get("action") == "say"
                and s.get("who") == last.get("who")
                and last["text"].rstrip()[-1:].isalnum()):
            last["text"] = last["text"].rstrip() + " " + s["text"].lstrip()
        else:
            out.append(s)
    steps[:] = out
    return steps


def seconds(path):
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def retime(steps, n, clips, gap):
    """The scene with every line as long as its clip; returns the lines
    inside a timed block that became longer, which need a look.  In such a
    block, what started partway through the line still does."""
    look = []
    top = {id(s) for s in steps}
    beside = {id(s): b["do"] for b in steps
              if isinstance(b.get("do"), list) for s in b["do"]}
    after = {}
    for lid, s in scene_lines(steps, n):
        clip = clips / f"{lid}.wav"
        if not clip.exists():
            sys.exit(f"no clip for {lid}: {s['text']!r}; run speak.py")
        frames = math.ceil(seconds(clip) * FPS)
        if id(s) in top:
            after[id(s)] = gap
        elif frames > s.get("frames", 0):
            look.append(lid)
            at, longer = s.get("at", 0), frames / s.get("frames", frames)
            for other in beside.get(id(s), ()):
                if other is not s and other.get("at", 0) > at:
                    other["at"] = at + round((other["at"] - at) * longer)
        s["frames"] = frames
        s.pop("hold", None)
        if id(s) in beside:             # does the block end with the line?
            ends = [o.get("at", 0) + (o.get("frames") or 0)
                    for o in beside[id(s)]]
            if s.get("at", 0) + frames >= max(ends):
                block = next(b for b in steps if b.get("do") is beside[id(s)])
                after[id(block)] = gap
    out = []
    for s in steps:
        out.append(s)
        if after.get(id(s)):
            out.append({"action": "wait", "frames": after[id(s)]})
    steps[:] = out
    return look


def main(argv):
    src, out, scenes = Path(argv[0]), Path(argv[1]) / "project", argv[2:]
    cfg = json.loads((src / "voices.json").read_text(encoding="utf-8"))
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(src, out)
    for path in sorted(out.glob("scene[0-9]*.json")):
        n = path.stem[5:]
        if scenes and n not in scenes:
            continue
        steps = join(json.loads(path.read_text(encoding="utf-8")))
        look = retime(steps, n, src / "voices", cfg.get("gap", 4))
        path.write_text(json.dumps(steps, indent=1, ensure_ascii=False)
                        + "\n", encoding="utf-8")
        for lid in look:
            print(f"{lid} is inside a timed block and is longer now; "
                  "check what happens around it")


if __name__ == "__main__":
    main(sys.argv[1:])
