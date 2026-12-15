"""
Editing markers (Dec 2026): pam/markers.py records a scene's headings,
shots, cues and lines with their frames; pam_markers.py joins scene
videos and writes chapters, a subtitle track, a Final Cut Pro timeline
and a copy with a slate burned in.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from pam import markers as mk
import pam_markers as pm


def _scene_steps():
    return [
        {"_comment": "# Compiled by fountain2pam.py"},
        {"_comment": "# SCENE: EXT. VINEYARD ROAD - DAY"},
        {"_subscene_marker": "scene1_shot01",
         "_shot_meta": {"framing": "wide", "subject": "ensemble",
                        "move": "static"}},
        {"_comment": "# CUE s00_plod (1 step): The Donkey plods in."},
        {"action": "parallel", "id": "p", "do": [
            {"action": "say", "who": "donkey", "text": "Hello.", "at": 6},
            {"action": "walk_to", "who": "x", "x": 1}]},
        {"_subscene_marker": "scene1_shot02",
         "_shot_meta": {"framing": "pov", "subject": "Angel",
                        "pov_from": "Donkey", "move": "static"}},
        {"action": "say", "who": "angel", "text": "Taxi?"},
    ]


def _record(frames=(0, 0, 10, 10, 10, 40, 41), name="scene1"):
    rec = mk.Recorder(scene=name, fps=15)
    for step, f in zip(_scene_steps(), frames):
        rec.observe(step, f)
    rec.frames = 60
    return rec


def test_the_recorder_notes_headings_shots_cues_and_lines():
    d = _record().to_dict()
    assert d["heading"] == "EXT. VINEYARD ROAD - DAY"
    got = [(m["frame"], m["kind"], m["label"]) for m in d["markers"]]
    assert got == [(0, "scene", "scene1"), (10, "shot", "shot 01"),
                   (10, "cue", "s00_plod"), (16, "line", "DONKEY"),
                   (40, "shot", "shot 02"), (41, "line", "ANGEL")]
    notes = {m["label"]: m["note"] for m in d["markers"]}
    assert notes["s00_plod"] == "The Donkey plods in."
    assert notes["shot 02"] == "pov on Angel (through the eyes of Donkey)"
    assert notes["ANGEL"] == "Taxi?"


def test_markers_are_off_unless_asked(monkeypatch):
    monkeypatch.delenv("PAM_MARKERS", raising=False)
    assert not mk.enabled()
    monkeypatch.setenv("PAM_MARKERS", "1")
    assert mk.enabled()
    monkeypatch.setenv("PAM_MARKERS", "0")
    assert not mk.enabled()


def test_the_file_goes_beside_the_video(tmp_path):
    p = _record().save(mk.path_for(tmp_path / "scene1.mp4"))
    assert p.name == "scene1.markers.json"
    assert mk.load(p)["frames"] == 60


def _two_scenes():
    a = _record(name="scene1").to_dict()
    b = _record(name="scene2").to_dict()
    return [{"frames": 60, "markers": a}, {"frames": 60, "markers": b}]


def test_film_markers_run_on_the_films_clock():
    marks = pm.film_markers(_two_scenes(), {"s00_plod": "Full note."})
    second = [m for m in marks if m["scene_index"] == 2]
    assert second[0]["film_frame"] == 60            # scene 2 starts at 60
    assert [m["film_frame"] for m in second][-1] == 101
    cue = next(m for m in marks if m["kind"] == "cue")
    assert cue["note"] == "Full note."             # from the cues file


def test_states_and_the_slate():
    marks = pm.film_markers(_two_scenes())
    spans = pm.states(marks, 120, 15)
    assert spans[0][0] == 0 and spans[-1][1] == 120
    at = {a: st for a, b, st in spans}
    top, low = pm.slate_lines(at[16])
    assert top == "Scene 1 · shot 01 · s00_plod" and low == "DONKEY: Hello."
    top, low = pm.slate_lines(at[60])
    assert top == "Scene 2" and low == "EXT. VINEYARD ROAD - DAY"
    # a line leaves the slate after LINE_FRAMES_MAX seconds at most
    one = [{"film_frame": 0, "kind": "line", "label": "A", "note": "Hi.",
            "scene_index": 1, "scene": "scene1"}]
    sp = pm.states(one, 200, 15)
    end = int(pm.LINE_FRAMES_MAX * 15)
    assert sp[0][2]["text"] == "Hi." and sp[0][1] == end
    assert sp[1][0] == end and sp[1][2]["text"] == ""


def test_clocks():
    assert pm.timecode(15 * 222 + 5, 15) == "00:03:42:05"
    assert pm.srt_time(15 * 61 + 3, 15) == "00:01:01,200"


def test_chapters_and_subtitles():
    marks = pm.film_markers(_two_scenes())
    meta = pm.ffmetadata(marks, 120, 15, "A Film")
    assert meta.startswith(";FFMETADATA1")
    assert meta.count("[CHAPTER]") == 4           # 2 scenes, 2 cues
    assert "title=Scene 1 · s00_plod" in meta
    subs = pm.srt(pm.states(marks, 120, 15), 15)
    assert "DONKEY: Hello." in subs and "-->" in subs


def test_final_cut_pro_markers_merge_a_shot_and_its_cue():
    marks = pm.film_markers(_two_scenes())
    fm = pm.fcp_markers(marks)
    kinds = [k for _, _, k, _, _ in fm]
    assert kinds.count("chapter") == 2
    first = next(x for x in fm if x[2] == "marker")
    assert first[3] == "shot 01 · s00_plod"
    assert first[4] == "The Donkey plods in.  [wide on ensemble]"


def test_the_fcpxml_is_a_timeline_with_markers(tmp_path):
    marks = pm.film_markers(_two_scenes())
    info = {"width": 1920, "height": 1080, "fps": 15.0, "frames": 120,
            "audio": False}
    doc = pm.fcpxml(marks, info, tmp_path / "Film.mp4", "A Film")
    root = ET.fromstring(doc.split("\n", 2)[2])     # after the doctype
    assert root.tag == "fcpxml" and root.get("version") == "1.10"
    fmt = root.find("resources/format[@id='r1']")
    assert fmt.get("name") == "FFVideoFormat1080p30"
    assert fmt.get("frameDuration") == "1/30s"
    assert root.find("resources/format[@id='r3']").get(
        "frameDuration") == "1/15s"
    clip = root.find(".//asset-clip")
    assert clip.get("duration") == "240/30s"       # 120 frames at 15 fps
    ms = clip.findall("marker")
    assert ms[0].get("start") == "20/30s"           # film frame 10
    assert len(clip.findall("chapter-marker")) == 2
    src = root.find(".//media-rep").get("src")
    assert src.startswith("file:///") and src.endswith("Film.mp4")


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="no ffmpeg")
def test_joining_two_scene_videos(tmp_path):
    vids = []
    for i in (1, 2):
        v = tmp_path / f"scene{i}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                        "testsrc=size=320x180:rate=15", "-t", "4",
                        "-pix_fmt", "yuv420p", str(v)], check=True)
        _record(name=f"scene{i}").save(mk.path_for(v))
        vids.append(str(v))
    out = tmp_path / "Film.mp4"
    assert pm.main([str(out), *vids, "--title", "A Film"]) == 0
    info = pm.probe(out)
    assert info["frames"] == 120
    ch = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_chapters", "-of", "json",
         str(out)], capture_output=True, text=True).stdout)["chapters"]
    assert len(ch) == 4
    assert ch[2]["tags"]["title"].startswith("Scene 2")
    subs = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "s", "-show_streams",
         "-of", "json", str(out)], capture_output=True,
        text=True).stdout)["streams"]
    assert subs and subs[0]["codec_name"] == "mov_text"
    assert (tmp_path / "Film.fcpxml").exists()
    assert (tmp_path / "Film.srt").exists()
    review = tmp_path / "Film_review.mp4"
    assert pm.probe(review)["frames"] == 120


def test_joining_with_the_studio_opening_in_front(tmp_path):
    """--presenter: the 8-second opening (30 fps, 1280 x 720) goes in
    front of 15 fps scenes of another size; it is letterboxed to their
    size and played at their rate, and every chapter, subtitle and
    marker moves 8 seconds (120 frames) later."""
    root = Path(pm.__file__).resolve().parent
    pres = root / "library/title_cards/pose_and_motion/PAM-presenter.mp4"
    vids = []
    for i in (1, 2):
        v = tmp_path / f"scene{i}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                        "testsrc=size=320x180:rate=15", "-f", "lavfi", "-i",
                        "sine=frequency=440:sample_rate=48000", "-t", "4",
                        "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
                        str(v)], check=True)
        _record(name=f"scene{i}").save(mk.path_for(v))
        vids.append(str(v))
    out = tmp_path / "Film.mp4"
    assert pm.main([str(out), *vids, "--title", "A Film",
                    "--presenter", str(pres)]) == 0
    info = pm.probe(out)
    assert (info["width"], info["height"]) == (320, 180)
    assert info["fps"] == pytest.approx(15)
    assert info["frames"] == 120 + 120
    assert info["audio"]
    ch = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_chapters", "-of", "json",
         str(out)], capture_output=True, text=True).stdout)["chapters"]
    assert len(ch) == 5
    assert ch[0]["tags"]["title"] == "Pose and Motion Pictures presents"
    assert float(ch[0]["start_time"]) == pytest.approx(0)
    assert float(ch[1]["start_time"]) == pytest.approx(8.0)
    assert ch[1]["tags"]["title"].startswith("Scene 1")
    assert float(ch[3]["start_time"]) == pytest.approx(12.0)
    # the first subtitle comes after the opening
    srt_text = (tmp_path / "Film.srt").read_text()
    assert srt_text.splitlines()[1].startswith("00:00:08,000")
    fx = ET.parse(tmp_path / "Film.fcpxml").getroot()
    chaps = fx.findall(".//chapter-marker")
    assert chaps[0].get("start") == "0s"
    assert chaps[0].get("value") == "Pose and Motion Pictures presents"
    assert chaps[1].get("start") == "240/30s"   # 8 s in a 30 fps project
    # the opening is not slated: the review copy matches the film there
    review = tmp_path / "Film_review.mp4"
    assert pm.probe(review)["frames"] == 240

    def frame(path, n):
        return subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(path), "-vf",
             f"select=eq(n\\,{n})", "-vframes", "1", "-f", "rawvideo",
             "-pix_fmt", "gray", "-"], capture_output=True,
            check=True).stdout
    a, b = frame(out, 60), frame(review, 60)
    bottom = len(a) // 4                       # the slate's band and more
    diff = sum(abs(x - y) for x, y in zip(a[-bottom:], b[-bottom:]))
    assert diff / bottom < 8                   # only re-encoding noise
    a, b = frame(out, 180), frame(review, 180)
    diff = sum(abs(x - y) for x, y in zip(a[-bottom:], b[-bottom:]))
    assert diff / bottom > 8                   # the slate is there


_FOUNTAIN = """Title: A Film

EXT. VINEYARD ROAD - DAY

[[ CAMERA: FRAMING=wide | SUBJECT=ensemble | MOVE=static ]]

The Donkey plods in. [[beat: s00_plod]]

DONKEY
Hello.

[[ CAMERA: FRAMING=pov | SUBJECT=Angel | FROM=Donkey ]]

ANGEL
*Taxi?*
"""


def test_each_marker_finds_its_line_in_the_script():
    marks = pm.film_markers([{"frames": 60,
                              "markers": _record().to_dict()}])
    pm.locate(_FOUNTAIN, marks)
    got = {(m["kind"], m["label"]): m.get("src_line") for m in marks}
    assert got[("scene", "scene1")] == 3
    assert got[("shot", "shot 01")] == 5
    assert got[("cue", "s00_plod")] == 7
    assert got[("line", "DONKEY")] == 10
    assert got[("shot", "shot 02")] == 12
    assert got[("line", "ANGEL")] == 15          # emphasis ignored
    spans = pm.states(marks, 60, 15)
    at = {a: st for a, b, st in spans}
    top, low = pm.slate_lines(at[16])
    assert top == "Scene 1 · shot 01 · s00_plod · line 10"
    assert low == "DONKEY: Hello."
    top, low = pm.slate_lines(at[10])
    assert top.endswith("· line 7")             # the cue, before the line
    assert low == "The Donkey plods in."        # the script's own words
    fm = pm.fcp_markers(marks)
    assert any(v.endswith("s00_plod · line 7") for _, _, k, v, _ in fm
               if k == "marker")
