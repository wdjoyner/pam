#!/usr/bin/env python3
"""
pam_markers.py — join a film's scene videos and add editing markers
(Dec 2026).

Render each scene with ``PAM_MARKERS=1`` (see ``pam/markers.py``): next
to each ``sceneN.mp4`` the player writes ``sceneN.markers.json``, the
frame of every scene heading, shot, cue and line of dialogue.  Then::

    python3 pam_markers.py The_Donkey_and_Balaam.mp4 scene1.mp4 ... scene6.mp4 \\
        --title "The Donkey and Balaam" --project projects/balak-balaam

writes, beside the first argument:

``The_Donkey_and_Balaam.mp4``
    the scenes joined (no re-encoding), with a **chapter** at each scene
    and each cue, and a **subtitle track** (off unless switched on in the
    player) showing the scene, shot, cue and line of each moment;
``The_Donkey_and_Balaam_review.mp4``
    the same film with a **slate burned in** along the bottom: scene,
    shot, cue, the **line number in the Fountain+ file** and the film's
    timecode, and under them the line being spoken or the script's words
    on the cue's line (``--no-review`` to skip; it is re-encoded, so it
    takes a few minutes);
``The_Donkey_and_Balaam.fcpxml``
    a **Final Cut Pro** timeline (FCPXML 1.10): the film as one clip,
    with a chapter marker at each scene and a marker at each cue and shot
    whose name is the cue id (or shot) and whose note is the cue's note
    (or the shot's framing).  In Final Cut Pro: File > Import > XML...
    (``--no-fcpxml`` to skip);
``The_Donkey_and_Balaam.srt``
    the subtitle track as a file, for an editor that wants it separately.

``--presenter`` puts a studio opening in front of the film (for
example ``library/title_cards/pose_and_motion/PAM-presenter.mp4``, "Pose
and Motion Pictures presents"): it is scaled and letterboxed to the
film's size and played at the film's frame rate, given its own chapter
(``--presenter-title``) and a chapter marker in the Final Cut Pro
timeline, and kept silent; every chapter, subtitle, slate and marker
after it moves later by its length, so they still fall on their frames.
The slate is not drawn over it.  The film is then re-encoded once
(H.264, CRF 18) instead of joined without re-encoding, since the
opening and Manim's renders are not encoded alike.

``--project`` (the PAM project folder) fills in each cue's full note
from ``cues/animation_cues.json`` and reads the project's copy of the
screenplay, ``source/script.fountain`` (``--script`` names another), for
the line numbers; without them the notes are the compiled scene's
(shortened) ones and there are no line numbers.  A scene without a markers file is
joined all the same, with no markers.

Needs ``ffmpeg`` and ``ffprobe``; the slate is drawn with Pillow (which
Manim installs).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pam import markers as _markers          # noqa: E402


# ── probing ─────────────────────────────────────────────────────────────

def probe(path) -> dict:
    """Duration, size, frame rate and audio of a video (ffprobe)."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format",
         "-of", "json", str(path)], capture_output=True, text=True,
        check=True).stdout
    info = json.loads(out)
    v = next(s for s in info["streams"] if s.get("codec_type") == "video")
    num, den = (v.get("avg_frame_rate") or v.get("r_frame_rate")
                or "15/1").split("/")
    fps = float(num) / float(den or 1)
    dur = float(info["format"].get("duration") or v.get("duration") or 0)
    frames = v.get("nb_frames")
    frames = int(frames) if frames and frames.isdigit() \
        else int(round(dur * fps))
    return {"width": int(v["width"]), "height": int(v["height"]),
            "fps": fps, "rate": v.get("r_frame_rate") or f"{fps:g}",
            "duration": dur, "frames": frames,
            "audio": any(s.get("codec_type") == "audio"
                         for s in info["streams"])}


def soundtrack(scenes: list, fps: float, path: Path):
    """The film's sound as one WAV (``None`` when no scene has sound).

    Each scene's sound is padded with silence, or cut, to exactly the
    length of its picture (its frames at *fps*); a scene with no sound
    is silence of that length.  Joining the scenes' own sound tracks end
    to end would let the sound run ahead of the picture at every scene
    whose sound ends before its picture does, and voiced dialogue would
    drift out of sync over a film."""
    if not any(s["info"].get("audio") for s in scenes):
        return None
    inputs, chains, labels = [], [], []
    k = 0
    for i, sc in enumerate(scenes):
        dur = sc["frames"] / fps
        if sc["info"].get("audio"):
            inputs += ["-i", str(sc["path"])]
            chains.append(f"[{k}:a]aresample=48000,aformat=sample_fmts=s16:"
                          f"channel_layouts=stereo,apad,"
                          f"atrim=duration={dur:.6f},asetpts=N/SR/TB[a{i}]")
            k += 1
        else:
            chains.append(f"anullsrc=r=48000:cl=stereo,"
                          f"atrim=duration={dur:.6f},aformat=sample_fmts=s16,"
                          f"asetpts=N/SR/TB[a{i}]")
        labels.append(f"[a{i}]")
    graph = ";".join(chains) + ";" + "".join(labels) \
        + f"concat=n={len(scenes)}:v=0:a=1[a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs,
                    "-filter_complex", graph, "-map", "[a]",
                    "-c:a", "pcm_s16le", str(path)], check=True)
    return path


# ── the film's markers ──────────────────────────────────────────────────

def scene_title(name: str) -> str:
    m = re.fullmatch(r"scene(\d+)", name or "")
    return f"Scene {int(m.group(1))}" if m else (name or "Scene")


def full_cue_notes(project) -> dict:
    """{cue id: note} from a PAM project's cues file."""
    if not project:
        return {}
    p = Path(project) / "cues" / "animation_cues.json"
    if not p.exists():
        return {}
    cues = json.loads(p.read_text()).get("cues", {})
    return {k: v.get("note", "") for k, v in cues.items()
            if isinstance(v, dict)}


def film_markers(scenes: list[dict], notes: dict | None = None,
                 start: int = 0) -> list:
    """The markers of every scene on the film's clock.

    *scenes*: one dict per scene video, in order, with ``frames`` (its
    length) and ``markers`` (its markers file, or None).  Each marker
    gets ``film_frame``, ``scene_index`` (from 1) and ``scene``.  The
    first scene starts on film frame *start* (the length of an opening
    put in front of it, 0 if none)."""
    notes = notes or {}
    out, offset = [], int(start)
    for i, sc in enumerate(scenes, 1):
        data = sc.get("markers") or {}
        name = data.get("scene") or sc.get("name") or f"scene{i}"
        for m in data.get("markers", []):
            if m["frame"] >= sc["frames"]:
                continue                 # past the end of its video
            m = dict(m)
            if m["kind"] == "cue" and notes.get(m["label"]):
                m["note"] = notes[m["label"]]
            m.update(film_frame=offset + int(m["frame"]), scene_index=i,
                     scene=name)
            out.append(m)
        offset += int(sc["frames"])
    order = {k: n for n, k in enumerate(_markers.KINDS)}
    out.sort(key=lambda m: (m["film_frame"], order.get(m["kind"], 9)))
    return out


_HEADING = re.compile(r"^\s*\.?(INT|EXT|EST|INT\./EXT|I/E)[ .]", re.I)


def _norm(text: str) -> str:
    """Text as a bubble shows it: no Fountain emphasis, spaces folded."""
    return " ".join(re.sub(r"[*_]", "", str(text)).split()).lower()


def locate(script: str, marks: list) -> None:
    """Give each marker the line of the Fountain+ file it comes from
    (``src_line``, counted from 1): a scene its heading, a shot its
    CAMERA note (the n-th of the scene), a cue its ``[[beat: id]]``, a
    line of dialogue the first line of the script, after the cue or shot
    it plays in, that holds its words.  A marker that can't be found is
    left without one."""
    lines = script.splitlines()
    heads = [i for i, ln in enumerate(lines) if _HEADING.match(ln)]
    if not heads:
        return
    bounds = {n: (h, heads[n] if n < len(heads) else len(lines))
              for n, h in enumerate(heads, 1)}
    cams = {n: [i for i in range(a, b) if "[[" in lines[i]
                and re.search(r"\[\[\s*CAMERA\s*:", lines[i], re.I)]
            for n, (a, b) in bounds.items()}
    cursor: dict[int, int] = {}
    for m in marks:
        # "scene3" is the script's third heading, wherever it falls in
        # this join (a film can be joined from some of its scenes)
        num = re.fullmatch(r"scene(\d+)", str(m.get("scene") or ""))
        n = int(num.group(1)) if num else m.get("scene_index")
        if n not in bounds:
            continue
        a, b = bounds[n]
        at = None
        if m["kind"] == "scene":
            at = a
        elif m["kind"] == "shot":
            k = re.search(r"(\d+)", m["label"])
            k = int(k.group(1)) if k else 0
            if 1 <= k <= len(cams[n]):
                at = cams[n][k - 1]
        elif m["kind"] == "cue":
            tag = re.compile(r"\[\[\s*beat\s*:\s*" + re.escape(m["label"])
                             + r"\s*\]\]")
            at = next((i for i in range(a, b) if tag.search(lines[i])), None)
        elif m["kind"] == "line":
            want = _norm(m["note"])[:28]
            start = cursor.get((n, m.get("scene_index")), a)
            for lo in (start, a):
                at = next((i for i in range(lo, b)
                           if want and want in _norm(lines[i])), None)
                if at is not None:
                    break
        if at is not None:
            m["src_line"] = at + 1
            if m["kind"] == "cue":
                # the script's own words on that line, its notes taken out
                m["src_text"] = " ".join(
                    re.sub(r"\[\[.*?\]\]", "", lines[at]).split())
            if m["kind"] in ("cue", "shot", "line"):
                key = (n, m.get("scene_index"))
                cursor[key] = max(cursor.get(key, a),
                                  at if m["kind"] != "line" else at + 1)


LINE_FRAMES_MAX = 4.0   # seconds a line stays in the slate at most


def states(marks: list, total: int, fps: float) -> list[tuple]:
    """The film cut into stretches where nothing in the slate changes:
    ``(first frame, last frame + 1, state)``, state a dict with scene,
    heading, shot, shot note, cue, cue note and the line being spoken
    (``who``, ``text``) if any."""
    cuts = sorted({0, total} | {m["film_frame"] for m in marks}
                  | {min(total, m["film_frame"] + int(LINE_FRAMES_MAX * fps))
                     for m in marks if m["kind"] == "line"})
    st = {"scene": "", "scene_index": 0, "heading": "", "shot": "",
          "shot_note": "", "cue": "", "cue_note": "", "who": "",
          "text": "", "line_end": -1, "scene_src": 0, "shot_src": 0,
          "cue_src": 0, "text_src": 0, "cue_text": ""}
    by_frame: dict[int, list] = {}
    for m in marks:
        by_frame.setdefault(m["film_frame"], []).append(m)
    out = []
    for a, b in zip(cuts, cuts[1:]):
        if a >= b:
            continue
        for m in by_frame.get(a, []):
            if m["kind"] == "scene" or m["scene_index"] != st["scene_index"]:
                st.update(scene=m["scene"], scene_index=m["scene_index"],
                          shot="", shot_note="", cue="", cue_note="",
                          who="", text="", line_end=-1, scene_src=0,
                          shot_src=0, cue_src=0, text_src=0, cue_text="")
                if m["kind"] == "scene":
                    st.update(heading=m["note"],
                              scene_src=m.get("src_line", 0))
            if m["kind"] == "shot":
                st.update(shot=m["label"], shot_note=m["note"],
                          shot_src=m.get("src_line", 0))
            elif m["kind"] == "cue":
                st.update(cue=m["label"], cue_note=m["note"],
                          cue_src=m.get("src_line", 0),
                          cue_text=m.get("src_text", ""),
                          who="", text="", line_end=-1, text_src=0)
            elif m["kind"] == "line":
                st.update(who=m["label"], text=m["note"],
                          text_src=m.get("src_line", 0),
                          line_end=a + int(LINE_FRAMES_MAX * fps))
        if st["line_end"] >= 0 and a >= st["line_end"]:
            st.update(who="", text="", line_end=-1, text_src=0)
        out.append((a, b, dict(st)))
    return out


# ── clocks ──────────────────────────────────────────────────────────────

def timecode(frame: int, fps: float) -> str:
    """HH:MM:SS:FF."""
    f = int(round(fps))
    s, ff = divmod(int(frame), f)
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    return f"{h:02d}:{m:02d}:{s:02d}:{ff:02d}"


def srt_time(frame: int, fps: float) -> str:
    ms = int(round(frame * 1000.0 / fps))
    s, ms = divmod(ms, 1000)
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def source_line(st: dict) -> int:
    """The script line of the most particular thing on screen: the line
    being spoken, else the cue, else the shot's CAMERA note, else the
    scene heading (0 if not known)."""
    if st.get("text"):
        return st.get("text_src") or st.get("cue_src") or 0
    return (st.get("cue_src") or st.get("shot_src")
            or st.get("scene_src") or 0)


def slate_lines(st: dict) -> tuple[str, str]:
    """The slate's two lines for a state: ``Scene 3 · shot 07 ·
    s02_splinter · line 312`` (the line of the Fountain+ file that the
    lower line comes from), and under it the line being spoken, or the
    script's words on the cue's line (the cue's note if the script was
    not given)."""
    top = scene_title(st["scene"])
    if st["shot"]:
        top += f" · {st['shot']}"
    if st["cue"]:
        top += f" · {st['cue']}"
    src = source_line(st)
    if src:
        top += f" · line {src}"
    if st["text"]:
        low = f"{st['who']}: {st['text']}" if st["who"] else st["text"]
    else:
        low = (st.get("cue_text") or st["cue_note"] or st["shot_note"]
               or st["heading"])
    return top, low


# ── chapters and subtitles ──────────────────────────────────────────────

def ffmetadata(marks: list, total: int, fps: float, title: str,
               opening: tuple | None = None) -> str:
    """Chapters (one per scene and cue) as an FFMETADATA file;
    *opening*, ``(frames, title)``, a first chapter for a studio opening
    in front of the film."""
    num = int(round(fps))
    chaps = [m for m in marks if m["kind"] in ("scene", "cue")]
    lines = [";FFMETADATA1", f"title={_ffesc(title)}", ""]
    if opening and opening[0] > 0:
        lines += ["[CHAPTER]", f"TIMEBASE=1/{num}", "START=0",
                  f"END={int(opening[0])}", f"title={_ffesc(opening[1])}",
                  ""]
    starts = sorted({m["film_frame"] for m in chaps})
    for m in chaps:
        nxt = [s for s in starts if s > m["film_frame"]]
        end = nxt[0] if nxt else total
        if end <= m["film_frame"]:
            continue
        if m["kind"] == "scene":
            name = f"{scene_title(m['scene'])} — {m['note']}"
        else:
            name = f"{scene_title(m['scene'])} · {m['label']}"
        lines += ["[CHAPTER]", f"TIMEBASE=1/{num}",
                  f"START={m['film_frame']}", f"END={end}",
                  f"title={_ffesc(name)}", ""]
    return "\n".join(lines)


def _ffesc(s: str) -> str:
    return re.sub(r"([=;#\\\n])", r"\\\1", str(s))


def srt(spans: list, fps: float) -> str:
    out, n = [], 0
    for a, b, st in spans:
        if not st["scene"]:
            continue
        top, low = slate_lines(st)
        n += 1
        out += [str(n), f"{srt_time(a, fps)} --> {srt_time(b, fps)}",
                top] + ([low] if low else []) + [""]
    return "\n".join(out)


# ── Final Cut Pro ───────────────────────────────────────────────────────

FCP_RATES = (24, 25, 30, 50, 60)


def _fcp_rate(fps: float) -> int:
    """A sequence rate Final Cut Pro offers that is a whole multiple of
    the film's (15 fps goes in a 30 fps project, each frame twice)."""
    for r in FCP_RATES:
        if r >= fps and abs(r / fps - round(r / fps)) < 1e-6:
            return r
    return 30


def _rational(seconds: float) -> str:
    from fractions import Fraction
    f = Fraction(seconds).limit_denominator(100000)
    return f"{f.numerator}/{f.denominator}s"


def fcp_markers(marks: list) -> list[tuple]:
    """``(film frame, scene title, kind, value, note)`` for Final Cut
    Pro: a chapter marker at each scene; one marker at each cue and each
    shot, a shot and a cue that start on the same frame made one
    ("shot 03 · s02_stops · line 212": the cue's note, then the shot's
    framing; the script line is the cue's, else the shot's)."""
    out, at = [], {}
    for m in marks:
        sc = scene_title(m["scene"])
        if m["kind"] == "scene":
            out.append([m["film_frame"], sc, "chapter", m["note"], "",
                        m.get("src_line", 0), "scene"])
        elif m["kind"] in ("shot", "cue"):
            key = (m["film_frame"], m["scene_index"])
            if key in at:
                e = out[at[key]]
                if m["kind"] == "cue":
                    e[3] = f"{e[3]} · {m['label']}"
                    e[4] = (f"{m['note']}  [{e[4]}]" if e[4] else m["note"])
                    e[5] = m.get("src_line") or e[5]
                else:
                    e[3] = f"{m['label']} · {e[3]}"
                    e[4] = f"{e[4]}  [{m['note']}]"
                    e[5] = e[5] or m.get("src_line", 0)
            else:
                at[key] = len(out)
                out.append([m["film_frame"], sc, "marker", m["label"],
                            m["note"], m.get("src_line", 0), m["kind"]])
    res = []
    for f, sc, kind, value, note, src, _ in out:
        if src and kind == "marker":
            value = f"{value} · line {src}"
        res.append((f, sc, kind, value, note))
    return res


def fcpxml(marks: list, info: dict, film: Path, title: str,
           opening: tuple | None = None) -> str:
    """An FCPXML 1.10 document: a library event with one project whose
    timeline is the film, markers on its clip (*opening*, ``(frames,
    title)``: a chapter marker at frame 0 for a studio opening)."""
    rate = _fcp_rate(info["fps"])
    per = rate / info["fps"]                # sequence frames a film frame

    def t(frame):                           # rational seconds
        return f"{int(round(frame * per))}/{rate}s"

    total = info["frames"]
    w, h = info["width"], info["height"]
    fmt_name = f' name="FFVideoFormat{h}p{rate}"' if (w, h) in (
        (1920, 1080), (1280, 720), (3840, 2160)) else ""
    audio = (' hasAudio="1" audioSources="1" audioChannels="2" '
             'audioRate="48000"') if info["audio"] else ' hasAudio="0"'
    src = film.resolve().as_uri()
    xml = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<!DOCTYPE fcpxml>',
        '<fcpxml version="1.10">',
        '  <resources>',
        f'    <format id="r1"{fmt_name} frameDuration="1/{rate}s" '
        f'width="{w}" height="{h}"/>',
        f'    <format id="r3" frameDuration="{_rational(1 / info["fps"])}" '
        f'width="{w}" height="{h}"/>',
        f'    <asset id="r2" name={quoteattr(film.stem)} start="0s" '
        f'duration="{t(total)}" hasVideo="1" format="r3"{audio}>',
        f'      <media-rep kind="original-media" src={quoteattr(src)}/>',
        '    </asset>',
        '  </resources>',
        '  <library>',
        f'    <event name={quoteattr(title)}>',
        f'      <project name={quoteattr(title + " (PAM markers)")}>',
        f'        <sequence format="r1" duration="{t(total)}" '
        'tcStart="0s" tcFormat="NDF">',
        '          <spine>',
        f'            <asset-clip ref="r2" name={quoteattr(film.stem)} '
        f'offset="0s" start="0s" duration="{t(total)}">',
    ]
    one = f"1/{rate}s"
    if opening and opening[0] > 0:
        xml.append(f'              <chapter-marker start="0s" '
                   f'duration="{one}" value={quoteattr(opening[1])} '
                   f'posterOffset="0s"/>')
    for frame, sc, kind, value, note in fcp_markers(marks):
        start = t(frame)
        if kind == "chapter":
            xml.append(f'              <chapter-marker start="{start}" '
                       f'duration="{one}" '
                       f'value={quoteattr(sc + " — " + value)} '
                       f'posterOffset="0s"/>')
        else:
            xml.append(f'              <marker start="{start}" '
                       f'duration="{one}" '
                       f'value={quoteattr(sc + " · " + value)} '
                       f'note={quoteattr(note)}/>')
    xml += ['            </asset-clip>', '          </spine>',
            '        </sequence>', '      </project>', '    </event>',
            '  </library>', '</fcpxml>', '']
    return "\n".join(xml)


# ── the burned-in slate ─────────────────────────────────────────────────

SLATE_FONTS = ("DejaVuSansMono.ttf", "/System/Library/Fonts/Menlo.ttc",
               "/System/Library/Fonts/Monaco.ttf",
               "/Library/Fonts/Courier New.ttf", "Courier New.ttf")


def _font(size):
    from PIL import ImageFont
    for name in SLATE_FONTS:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:                       # an old Pillow
        return ImageFont.load_default()


def _fit(draw, text, font, width):
    if draw.textlength(text, font=font) <= width:
        return text
    while text and draw.textlength(text + "…", font=font) > width:
        text = text[:-1]
    return text + "…"


def burn_slate(film: Path, out: Path, spans: list, info: dict) -> None:
    """Re-encode *film* to *out* with the slate drawn along the bottom."""
    import numpy as np
    from PIL import Image, ImageDraw
    w, h, fps = info["width"], info["height"], info["fps"]
    band = max(44, int(round(h * 0.11)))
    big, small = _font(max(12, band * 2 // 5)), _font(max(10, band * 3 // 10))
    pad = band // 9
    dec = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", str(film), "-f", "rawvideo",
         "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc_cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo",
               "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", f"{fps:g}",
               "-i", "-"]
    if info["audio"]:
        enc_cmd += ["-i", str(film), "-map", "0:v", "-map", "1:a",
                    "-c:a", "copy"]
    enc_cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
    enc = subprocess.Popen(enc_cmd, stdin=subprocess.PIPE)
    size = w * h * 3
    span_i, cache = 0, {}
    frame = 0
    try:
        while True:
            buf = dec.stdout.read(size)
            if len(buf) < size:
                break
            img = np.frombuffer(buf, np.uint8).reshape(h, w, 3).copy()
            while span_i + 1 < len(spans) and frame >= spans[span_i][1]:
                span_i += 1
            st = spans[span_i][2] if spans else None
            if st and st["scene"]:
                top, low = slate_lines(st)
                ck = (span_i,)
                if ck not in cache:
                    cache.clear()
                    strip = Image.new("RGBA", (w, band), (0, 0, 0, 0))
                    d = ImageDraw.Draw(strip)
                    tc_w = d.textlength("00:00:00:00", font=big)
                    d.text((pad * 2, pad), _fit(d, top, big,
                                                w - tc_w - pad * 6),
                           font=big, fill=(255, 255, 255, 255))
                    if low:
                        d.text((pad * 2, pad + band // 2),
                               _fit(d, low, small, w - pad * 4),
                               font=small, fill=(255, 228, 160, 255))
                    cache[ck] = (np.array(strip), tc_w)
                strip, tc_w = cache[ck]
                region = img[h - band:h].astype(np.float32)
                region *= 0.35                      # darken the band
                a = strip[:, :, 3:4].astype(np.float32) / 255.0
                region = region * (1 - a) + strip[:, :, :3] * a
                img[h - band:h] = region.astype(np.uint8)
                tc = Image.fromarray(img[h - band:h])
                d = ImageDraw.Draw(tc)
                d.text((w - tc_w - pad * 2, pad), timecode(frame, fps),
                       font=big, fill=(255, 255, 255))
                img[h - band:h] = np.array(tc)
            enc.stdin.write(img.tobytes())
            frame += 1
    finally:
        enc.stdin.close()
        enc.wait()
        dec.wait()


# ── the command ─────────────────────────────────────────────────────────

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Join scene videos and add editing markers "
                    "(chapters, subtitles, a slate, an FCPXML).")
    ap.add_argument("out", help="the film to write, e.g. film.mp4")
    ap.add_argument("scenes", nargs="+", help="scene videos, in order")
    ap.add_argument("--title", help="the film's title (default: the "
                    "output's name)")
    ap.add_argument("--project", help="PAM project folder, for the "
                    "cues' full notes")
    ap.add_argument("--script", help="the Fountain+ file, for its line "
                    "numbers on the slate and markers (default: the "
                    "project's source/script.fountain)")
    ap.add_argument("--presenter", help="a studio opening to put in "
                    "front of the film (e.g. library/title_cards/"
                    "pose_and_motion/PAM-presenter.mp4)")
    ap.add_argument("--presenter-title",
                    default="Pose and Motion Pictures presents",
                    help="the opening's chapter title")
    ap.add_argument("--no-review", action="store_true",
                    help="skip the copy with the slate burned in")
    ap.add_argument("--no-fcpxml", action="store_true",
                    help="skip the Final Cut Pro timeline")
    a = ap.parse_args(argv)

    for tool in ("ffmpeg", "ffprobe"):
        if shutil.which(tool) is None:
            ap.error(f"{tool} is not installed")
    out = Path(a.out)
    title = a.title or out.stem.replace("_", " ")
    scenes = []
    for p in map(Path, a.scenes):
        if not p.exists():
            ap.error(f"no such video: {p}")
        info = probe(p)
        mk = _markers.load(_markers.path_for(p))
        if mk is None:
            print(f"pam_markers: no markers for {p} "
                  f"(render it with PAM_MARKERS=1); joined without",
                  file=sys.stderr)
        scenes.append({"path": p, "name": p.stem, "frames": info["frames"],
                       "markers": mk, "info": info})
    fps = scenes[0]["info"]["fps"]
    width, height = scenes[0]["info"]["width"], scenes[0]["info"]["height"]
    rate = scenes[0]["info"]["rate"]        # the nominal rate, e.g. 15/1
    opening = None
    if a.presenter:
        pres = Path(a.presenter)
        if not pres.exists():
            ap.error(f"no such video: {pres}")
        pinfo = probe(pres)
        # its length at the film's frame rate
        opening = (int(round(pinfo["duration"] * fps)), a.presenter_title)
        if opening[0] <= 0:
            ap.error(f"{pres} has no length")
    start = opening[0] if opening else 0
    total = start + sum(s["frames"] for s in scenes)
    marks = film_markers(scenes, full_cue_notes(a.project), start)
    script = Path(a.script) if a.script else (
        Path(a.project) / "source" / "script.fountain" if a.project
        else None)
    if script and script.exists():
        locate(script.read_text(), marks)
        found = sum(1 for m in marks if m.get("src_line"))
        print(f"pam_markers: {found} of {len(marks)} markers found in "
              f"{script}")
    elif script:
        print(f"pam_markers: no script at {script}; no line numbers",
              file=sys.stderr)
    spans = states(marks, total, fps)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        lst = tmp / "scenes.txt"
        lst.write_text("".join(
            "file " + "'" + str(s["path"].resolve()).replace("'", r"'\''")
            + "'\n" for s in scenes))
        meta = tmp / "chapters.txt"
        meta.write_text(ffmetadata(marks, total, fps, title, opening))
        subs = out.with_suffix(".srt")
        subs.write_text(srt(spans, fps))
        # the opening is silent: silence of its length before the scenes
        lead = ([{"info": {"audio": False}, "frames": opening[0],
                  "path": None}] if opening else [])
        sound = soundtrack(lead + scenes, fps, tmp / "soundtrack.wav")
        if opening:
            # the opening scaled and letterboxed to the film's size, at
            # its frame rate, then the scenes; re-encoded once
            g = (f"[0:v]fps={rate},scale={width}:{height}:"
                 f"force_original_aspect_ratio=decrease,"
                 f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black,"
                 f"setsar=1,format=yuv420p,trim=end_frame={opening[0]},"
                 f"setpts=PTS-STARTPTS[p];"
                 f"[1:v]setsar=1,format=yuv420p,setpts=PTS-STARTPTS[f];"
                 f"[p][f]concat=n=2:v=1:a=0[v]")
            pic_in = ["-i", str(Path(a.presenter).resolve()),
                      "-f", "concat", "-safe", "0", "-i", str(lst)]
            k = 2
            pic_map = ["-filter_complex", g, "-map", "[v]"]
            pic_codec = ["-c:v", "libx264", "-preset", "medium",
                         "-crf", "18", "-pix_fmt", "yuv420p",
                         "-r", rate]
        else:
            pic_in = ["-f", "concat", "-safe", "0", "-i", str(lst)]
            k = 1
            pic_map = ["-map", "0:v"]
            pic_codec = ["-c:v", "copy"]
        audio_in = ["-i", str(sound)] if sound else []
        audio_map = (["-map", f"{k + 2}:a", "-c:a", "aac", "-b:a", "192k"]
                     if sound else [])
        if opening:
            print(f"pam_markers: putting {a.presenter} in front "
                  f"({opening[0]} frames) and re-encoding the film ...")
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", *pic_in,
             "-f", "ffmetadata", "-i", str(meta),
             "-i", str(subs), *audio_in, *pic_map,
             "-map", f"{k + 1}:s", *audio_map,
             "-map_metadata", str(k), "-map_chapters", str(k),
             *pic_codec, "-c:s", "mov_text",
             "-metadata:s:s:0", "language=eng",
             "-metadata:s:s:0", "handler_name=PAM markers",
             *(["-movflags", "+faststart"] if opening else []),
             str(out)], check=True)
    print(f"pam_markers: {out}  ({len(scenes)} scenes, {total} frames, "
          f"{sum(m['kind'] == 'cue' for m in marks)} cues, "
          f"{sum(m['kind'] == 'shot' for m in marks)} shots, "
          f"{sum(m['kind'] == 'line' for m in marks)} lines)")
    print(f"pam_markers: {subs}")
    info = probe(out)
    if info["frames"] != total:
        print(f"pam_markers: warning: {out} has {info['frames']} frames, "
              f"expected {total}; markers may be off by the difference",
              file=sys.stderr)
    if not a.no_fcpxml:
        fx = out.with_suffix(".fcpxml")
        fx.write_text(fcpxml(marks, info, out, title, opening))
        print(f"pam_markers: {fx}  (Final Cut Pro: File > Import > XML...)")
    if not a.no_review:
        rv = out.with_name(out.stem + "_review" + out.suffix)
        print(f"pam_markers: burning in the slate -> {rv} ...")
        burn_slate(out, rv, spans, info)
        print(f"pam_markers: {rv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
