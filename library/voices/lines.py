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


SOUNDS = Path(__file__).resolve().parent / "sounds"
PAUSE = 0.2             # seconds from a bark to the words


def before(steps, n, cfg):
    """{line id: the sound that comes before it}, for a voice with a
    "before" in voices.json (a dog barks, then talks).  Only the first line
    of a turn has it, not one that follows the same voice's last."""
    out, last = {}, None
    for lid, s in scene_lines(steps, n):
        sound = cfg["cast"].get(s["who"], {}).get("before")
        if sound and s["who"] != last:
            out[lid] = sound
        last = s["who"]
    return out


def lead(sound):
    """Seconds from the start of a line to its words."""
    return seconds(SOUNDS / f"{sound['sound']}.wav") + PAUSE if sound else 0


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
            if "frames" in last and "frames" in s:
                last["frames"] += s["frames"]
        else:
            if isinstance(s.get("do"), list):
                join(s["do"])
            out.append(s)
    steps[:] = out
    return steps


def seconds(path):
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def stretched(says, gap):
    """How the clock of a phase runs when its lines take as long as their
    clips: a function from old frames to new.  *says* is [(start, old
    length, clip length, silence after it), ...].  A line never gets less
    time than it had, since what is done during it needs that."""
    knots = [(0, 0)]
    for at, old, clip, after in sorted(says):
        a, b = knots[-1]
        start = b + max(at - a, 0)
        knots += [(at, start), (at + old, start + max(old, clip + after))]

    def new(t):
        for (a, b), (c, d) in zip(knots, knots[1:]):
            if a <= t < c:
                return b + round((t - a) * (d - b) / (c - a))
        a, b = knots[-1]
        return b + t - a
    return new


LONG = 12       # a movement this long goes on through the line


def stretch(block, clip_frames, gap):
    """A `perform` block with its "action" phase stretched to its lines."""
    do = block["do"]
    says = []
    for s in do:
        if id(s) in clip_frames:
            assert s.get("phase") == "action", s
            cut = s.get("frames_out") == 0 or s["text"].rstrip()[-2:] == "--"
            says.append((s.get("at", 0), s["frames"], clip_frames[id(s)],
                         0 if cut else gap))
    new = stretched(says, gap)
    for s in do:
        if s.get("phase") != "action":
            continue
        at = s.get("at", 0)
        if "at" in s:
            s["at"] = new(at)
        if id(s) in clip_frames:
            s["frames"] = clip_frames[id(s)]
        elif s.get("frames", 0) >= LONG:
            s["frames"] = new(at + s["frames"]) - new(at)
        for step in s.get("do") or ():      # a sequence, one after another
            if step.get("frames"):
                end = at + step["frames"]
                step["frames"], at = new(end) - new(at), end
    block["phases"]["action"] = new(block["phases"]["action"])


def retime(steps, n, clips, gap, sounds=None):
    """The scene with every line as long as its clip; returns the lines
    inside a timed block that became longer, which need a look.  In such a
    block, what started partway through the line still does."""
    look = []
    top = {id(s) for s in steps}
    beside = {id(s): b["do"] for b in steps
              if isinstance(b.get("do"), list) and "phases" not in b
              for s in b["do"]}
    acted = {id(s): b for b in steps if "phases" in b for s in b["do"]}
    length = {}
    after = {}
    for lid, s in scene_lines(steps, n):
        clip = clips / f"{lid}.wav"
        if not clip.exists():
            sys.exit(f"no clip for {lid}: {s['text']!r}; run speak.py")
        frames = math.ceil(
            (lead((sounds or {}).get(lid)) + seconds(clip)) * FPS)
        if id(s) in acted:
            length[id(s)] = frames
            continue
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
                if "frames" in block:
                    block["frames"] = max(ends)
    for block in {id(b): b for b in acted.values()}.values():
        if any(id(s) in length for s in block["do"]):
            stretch(block, length, gap)
    out = []
    for s in steps:
        out.append(s)
        if after.get(id(s)):
            out.append({"action": "wait", "frames": after[id(s)]})
    steps[:] = out
    return look


def new_sounds(film, out):
    """Give a film that is already recorded today's sounds, which change
    nothing else."""
    path = out / "project" / "voices.json"
    cfg = json.loads(path.read_text(encoding="utf-8"))
    now = json.loads((film / "voices.json").read_text(encoding="utf-8"))
    cfg.update({k: now[k] for k in ("sounds", "at") if k in now})
    path.write_text(json.dumps(cfg, indent=1, ensure_ascii=False) + "\n",
                    encoding="utf-8")


def main(argv):
    if argv[0] == "--sounds":
        return new_sounds(Path(argv[1]), Path(argv[2]))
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
        look = retime(steps, n, src / "voices", cfg.get("gap", 4),
                      before(steps, n, cfg))
        path.write_text(json.dumps(steps, indent=1, ensure_ascii=False)
                        + "\n", encoding="utf-8")
        for lid in look:
            print(f"{lid} is inside a timed block and is longer now; "
                  "check what happens around it")


if __name__ == "__main__":
    main(sys.argv[1:])
