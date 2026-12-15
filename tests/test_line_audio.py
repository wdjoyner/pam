"""
Voiced dialogue in a project (Dec 2026): a line note, [[line: s01.b01.l01]],
names a line of dialogue, and a project whose project.json names a
line-audio file compiles each such line to one say step as long as its
recorded clip, with the clip as its sound.  pam_markers.py joins scenes
with each scene's sound padded to its picture, so voiced dialogue stays
in sync over a whole film.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

pytest.importorskip("screenplain", reason="fountain2pam.py needs screenplain")

import fountain2pam as f2p                                  # noqa: E402
import pam_markers as pm                                    # noqa: E402
from pam import markers as mk                               # noqa: E402

SCRIPT = """Title: Voiced

INT. DESK - DAY

Adam sits at the desk. [[beat: s01.b01]]

EVE
Adam! Look at this. [[line: s01.b01.l01]]

EVE
Twenty cards. [[line: s01.b01.l02]]

ADAM
Is this a furniture problem? [[line: s01.b01.l03]] [[beat: s01.b02]]

ADAM
Both. [[line: s01.b01.l04]]
"""


def make_project(tmp_path, script=SCRIPT, lines=None, cues=None):
    (tmp_path / "source").mkdir()
    (tmp_path / "cues").mkdir()
    (tmp_path / "source" / "script.fountain").write_text(script)
    (tmp_path / "cues" / "animation_cues.json").write_text(json.dumps(
        cues if cues is not None else {
            "cue_format": 1,
            "scenes": {"scene1": {"before": [], "after": []}},
            "cues": {"s01.b01": [{"action": "wait", "frames": 6}]}}))
    (tmp_path / "pam_sidecar.json").write_text(json.dumps([
        {"action": "cast", "characters": {
            "adam": {"figure_type": "human"},
            "eve": {"figure_type": "human"}}}]))
    if lines is None:
        lines = {"s01.b01.l01": {"audio": "audio/a.wav", "frames": 20,
                                 "pause_before": 0},
                 "s01.b01.l02": {"audio": "audio/b.wav", "frames": 12,
                                 "pause_before": 4},
                 "s01.b01.l03": {"audio": "audio/c.wav", "frames": 30,
                                 "pause_before": 5},
                 "s01.b01.l04": {"audio": "audio/d.wav", "frames": 9,
                                 "pause_before": 4}}
    (tmp_path / "voices").mkdir()
    (tmp_path / "voices" / "line_audio.json").write_text(json.dumps(
        {"line_audio_format": 1, "fps": 15, "lines": lines}))
    (tmp_path / "project.json").write_text(json.dumps({
        "source": "source/script.fountain",
        "cues": "cues/animation_cues.json",
        "sidecar": "pam_sidecar.json",
        "line_audio": "voices/line_audio.json",
        "scenes": ["scene1.json"]}))
    return tmp_path


def says(scene):
    return [a for a in f2p._walk_steps(scene) if a.get("action") == "say"]


def test_each_voiced_line_is_one_say_as_long_as_its_clip(tmp_path):
    c = f2p.compile_project(make_project(tmp_path))
    s = says(c["scenes"][0])
    assert [a["text"] for a in s] == ["Adam! Look at this.", "Twenty cards.",
                                      "Is this a furniture problem?", "Both."]
    assert [a["frames"] for a in s] == [20, 12, 30, 9]
    # the clip is the say's sound, relative to the scene files' folder
    assert s[0]["sfx"] == "voices/audio/a.wav"
    assert all(a["sfx_trigger"] == "start" and "hold" not in a for a in s)


def test_the_pause_before_a_line_is_a_wait(tmp_path):
    scene = f2p.compile_project(make_project(tmp_path))["scenes"][0]
    steps = [a for a in scene if a.get("action") in ("say", "wait")]
    kinds = [(a["action"], a.get("frames")) for a in steps]
    assert kinds == [("wait", 6), ("say", 20), ("wait", 4), ("say", 12),
                     ("wait", 5), ("say", 30), ("wait", 4), ("say", 9)]


def test_back_to_back_lines_by_one_speaker_keep_their_notes(tmp_path):
    # EVE speaks twice in a row, and so does ADAM; the second speech of
    # each must find its own line note, not the first one's
    rep = f2p.compile_project(make_project(tmp_path))["report"]
    assert rep["counts"]["lines_voiced"] == 4
    assert rep["misplaced_lines"] == [] and rep["lines_without_audio"] == []


def test_a_cue_can_speak_a_line_with_its_audio(tmp_path):
    cues = {"cue_format": 1, "scenes": {"scene1": {"before": [], "after": []}},
            "cues": {"s01.b01": [],
                     "s01.b02": [{"action": "say", "who": "adam",
                                  "text": "Is this a furniture problem?",
                                  "line": "s01.b01.l03"}]}}
    c = f2p.compile_project(make_project(tmp_path, cues=cues))
    cued = [a for a in says(c["scenes"][0])
            if a["text"].startswith("Is this")]
    assert len(cued) == 1 and cued[0]["frames"] == 30 \
        and cued[0]["sfx"] == "voices/audio/c.wav" and "line" not in cued[0]
    assert {"id": "s01.b01.l03", "scene": "scene1", "line": None,
            "by": "s01.b02"} in c["report"]["lines_voiced"]


def test_a_cue_that_does_not_speak_its_line_is_reported(tmp_path):
    cues = {"cue_format": 1, "scenes": {"scene1": {"before": [], "after": []}},
            "cues": {"s01.b01": [],
                     "s01.b02": [{"action": "say", "who": "adam",
                                  "text": "Is this a furniture problem?"}]}}
    rep = f2p.compile_project(make_project(tmp_path, cues=cues))["report"]
    assert [n["id"] for n in rep["unvoiced_cued_lines"]] == ["s01.b01.l03"]


def test_the_report_names_lines_without_audio_and_orphaned_audio(tmp_path):
    lines = {"s01.b01.l01": {"audio": "a.wav", "frames": 20},
             "s01.b09.l01": {"audio": "z.wav", "frames": 5}}
    script = SCRIPT.replace("Adam sits at the desk. [[beat: s01.b01]]",
                            "Adam sits. [[beat: s01.b01]] [[line: s01.b00.l01]]")
    rep = f2p.compile_project(make_project(tmp_path, script=script,
                                           lines=lines))["report"]
    assert [n["id"] for n in rep["lines_without_audio"]] == \
        ["s01.b01.l02", "s01.b01.l03", "s01.b01.l04"]
    assert rep["orphaned_line_audio"] == ["s01.b00.l01", "s01.b09.l01"] \
        or rep["orphaned_line_audio"] == ["s01.b09.l01"]
    assert [n["id"] for n in rep["misplaced_lines"]] == ["s01.b00.l01"]
    text = "\n".join(f2p.format_cue_report(rep))
    assert "Lines:" in text and "s01.b09.l01" in text


def test_an_unvoiced_line_compiles_as_before(tmp_path):
    lines = {"s01.b01.l01": {"audio": "a.wav", "frames": 20}}
    s = says(f2p.compile_project(make_project(tmp_path, lines=lines))
             ["scenes"][0])
    # (an uncued, unvoiced line is split into sentences, each with a hold)
    assert any("hold" in a and "frames" not in a for a in s)


@pytest.mark.parametrize("bad, message", [
    ({"line_audio_format": 2, "lines": {}}, "not supported"),
    ({"fps": 30, "lines": {}}, "fps must be 15"),
    ({"lines": {"s01": {"frames": 4}}}, "needs an 'audio' path"),
    ({"lines": {"s01": {"audio": "a.wav", "frames": 0}}}, "positive"),
    ({"lines": {"s01": {"audio": "a.wav", "frames": 3,
                        "pause_before": -1}}}, "0 or more"),
    ({"lines": {"1bad": {"audio": "a.wav", "frames": 3}}}, "identifier"),
])
def test_a_malformed_line_audio_file_is_refused(tmp_path, bad, message):
    p = tmp_path / "line_audio.json"
    p.write_text(json.dumps(bad))
    with pytest.raises(ValueError, match=message):
        f2p.load_line_audio(p, tmp_path)


def test_without_line_audio_line_notes_change_nothing(tmp_path):
    proj = make_project(tmp_path)
    pj = json.loads((proj / "project.json").read_text())
    del pj["line_audio"]
    (proj / "project.json").write_text(json.dumps(pj))
    c = f2p.compile_project(proj)
    assert all("sfx" not in a for a in says(c["scenes"][0]))
    assert "lines_voiced" not in c["report"]


# ── joining scenes whose sound is shorter than their picture ────────────

ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None,
                            reason="needs ffmpeg")


def _video(path, seconds, tone=None):
    args = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
            f"testsrc=size=160x90:rate=15:duration={seconds}"]
    if tone is not None:
        args += ["-f", "lavfi", "-i", f"sine=frequency=440:duration={tone}",
                 "-c:a", "aac"]
    subprocess.run(args + ["-pix_fmt", "yuv420p", str(path)], check=True)
    rec = mk.Recorder(scene=path.stem, fps=15)
    rec.observe({"_comment": "# SCENE: INT. DESK - DAY"}, 0)
    rec.observe({"action": "say", "who": "eve", "text": "Hello."}, 0)
    rec.frames = int(seconds * 15)
    rec.save(mk.path_for(path))


@ffmpeg
def test_the_joined_sound_stays_with_the_picture(tmp_path):
    # scene 1: 4 s of picture, 2.5 s of sound; scene 2: no sound;
    # scene 3: 2 s of picture, 2 s of sound
    v = [tmp_path / f"scene{i}.mp4" for i in (1, 2, 3)]
    _video(v[0], 4, tone=2.5)
    _video(v[1], 3)
    _video(v[2], 2, tone=2)
    out = tmp_path / "Film.mp4"
    assert pm.main([str(out), *map(str, v), "--no-review",
                    "--no-fcpxml"]) == 0
    dur = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(out)],
        capture_output=True, text=True).stdout)["streams"]
    audio = next(s for s in dur if s["codec_type"] == "audio")
    assert abs(float(audio["duration"]) - 9.0) < 0.05
    # scene 3's tone starts at 7 s, where its picture starts
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-ac", "1",
                          "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    import numpy as np
    a = np.abs(np.frombuffer(raw, dtype="<i2").astype(float))
    loud = [i for i in range(0, len(a), 80) if a[i:i + 80].mean() > 500]
    starts = [i / 8000 for k, i in enumerate(loud)
              if k == 0 or i - loud[k - 1] > 800]
    assert len(starts) == 2
    assert starts[0] < 0.1 and abs(starts[1] - 7.0) < 0.1
