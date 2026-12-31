"""Put the voice clips into a finished film.

    python library/voices/add_sound.py PROJECT RECORDINGS SILENT.mp4 OUT.mp4 \\
        SCENE.mp4 [SCENE.mp4 ...]

SCENE.mp4 are the film's scenes in order (scene1-15.mp4, ...); how long each
of them is says where the next one starts.  Each clip starts when its line's
speech bubble would have opened, which the recording (sceneN.trace.json)
knows.  A sound that comes before a line (a bark) and the film's sound words
(THUD!) are in library/voices/sounds; voices.json says which.  Also writes OUT.srt, captions that can be turned on or off.
Needs ffmpeg.
"""
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lines import SOUNDS, before, lead, scene_lines, seconds   # noqa: E402

SR, FPS = 24000, 15


def length(video):
    return float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
         "csv=p=0", str(video)], check=True, capture_output=True,
        text=True).stdout)


def words(text):
    return " ".join(text.split())


def clip(path):
    with wave.open(str(path)) as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) \
                != (SR, 1, 2):
            sys.exit(f"{path} should be 16-bit mono at {SR} Hz: "
                     f"ffmpeg -i YOURS -ac 1 -ar {SR} {path.name}")
        return np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768


def placed(project, recordings, n):
    """[(start, end, line id, words), ...] of scene *n*, in seconds."""
    steps = json.loads((project / f"scene{n}.json").read_text(
        encoding="utf-8"))
    trace = json.loads((recordings / f"scene{n}.trace.json").read_text())
    left = list(trace["bubbles"])
    out = []
    for lid, s in scene_lines(steps, n):
        b = next((b for b in left if b["owner"] == s["who"]
                  and words(b["text"]) == words(s["text"])), None)
        if b is None:
            sys.exit(f"{lid} is not in the recording: {s['text']!r}")
        left.remove(b)
        on = [t for t, v in b["visibility"] if v]
        off = [t for t, v in b["visibility"] if not v]
        out.append((on[0], off[-1] if off else trace["duration"], lid,
                    words(s["text"])))
    return out


def moments(trace, n, cfg):
    """[(when, sound), ...]: what voices.json has "at" a moment of scene
    *n*: some frames after a block or a beat starts, at the next change of
    shot ("cut"), or over and over until then ("until_cut")."""
    starts = {b["id"]: b["f0"] for b in trace["blocks"]}
    for e in trace["events"]:
        if e.get("beat"):
            starts.setdefault(e["beat"], e["frame"])
    cuts = sorted(c["t0"] for c in trace["camera"])
    out = []
    for m in cfg.get("at", {}).get(n, []):
        if m["start"] not in starts:
            sys.exit(f"voices.json: scene {n} has no {m['start']!r}")
        t = (starts[m["start"]] + m.get("frames", 0)) / FPS
        cut = next((c for c in cuts if c > t + 0.1), trace["duration"])
        if m.get("cut"):
            t = cut
        out.append((t, m["sound"]))
        if m.get("until_cut"):
            step = seconds(SOUNDS / f"{m['sound']}.wav")
            out += [(t + i * step, m["sound"])
                    for i in range(1, int((cut - t) / step))]
    return out


def cues(project, recordings, n, cfg):
    """[(when, sound), ...]: the sound words of scene *n*, its other
    sounds, and what comes before its lines."""
    steps = json.loads((project / f"scene{n}.json").read_text(
        encoding="utf-8"))
    trace = json.loads((recordings / f"scene{n}.trace.json").read_text())
    out = []
    for e in trace["events"]:
        if e["event"] == "sound":
            if e["label"] in cfg.get("sounds", {}):
                out.append((e["frame"] / FPS, cfg["sounds"][e["label"]]))
            else:
                print(f"scene {n}: no sound for {e['label']!r} in "
                      "voices.json")
    out += moments(trace, n, cfg)
    first = before(steps, n, cfg)
    return out + [(a, first[lid]["sound"]) for a, _, lid, _ in
                  placed(project, recordings, n) if lid in first]


def stamp(t):
    ms = round(t * 1000)
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60,
                                    ms // 1000 % 60, ms % 1000)


def main(argv):
    project, recordings, silent, out = map(Path, argv[:4])
    cfg = json.loads((project / "voices.json").read_text(encoding="utf-8"))
    at, rows, clips = 0.0, [], []
    for video in argv[4:]:
        n = re.match(r"scene(\d+)", Path(video).name)[1]
        first = before(json.loads((project / f"scene{n}.json").read_text(
            encoding="utf-8")), n, cfg)
        for a, b, lid, text in placed(project, recordings, n):
            sound = first.get(lid)
            rows.append((at + a, at + b,
                         f"({sound['caption']}) {text}" if sound else text))
            clips.append((at + a + lead(sound),
                          project / "voices" / f"{lid}.wav"))
        clips += [(at + t, SOUNDS / f"{s}.wav")
                  for t, s in cues(project, recordings, n, cfg)]
        at += length(video)
    sound = np.zeros(int(at * SR) + SR)
    for a, path in clips:
        x = clip(path)
        i = round(a * SR)
        x = x[:max(len(sound) - i, 0)]
        sound[i:i + len(x)] += x
    wav = out.with_suffix(".wav")
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(sound[:int(at * SR)], -1, 1) * 32767)
                      .astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-i",
                    str(silent), "-i", str(wav), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar",
                    "48000", str(out)], check=True)
    wav.unlink()
    out.with_suffix(".srt").write_text("".join(
        f"{i}\n{stamp(a)} --> {stamp(max(b, a + 1.2))}\n{text}\n\n"
        for i, (a, b, text) in enumerate(rows, 1)), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
