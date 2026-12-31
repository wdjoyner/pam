"""The voiced version of a film (library/voices)."""

import json
import re
import sys
import wave
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "library" / "voices"))
import add_sound  # noqa: E402
import lines  # noqa: E402
import speak                                    # noqa: E402


def write(path, seconds):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(b"\0\0" * int(24000 * seconds))


def test_a_line_lasts_as_long_as_its_clip(tmp_path):
    write(tmp_path / "s1.l01.wav", 2.01)
    write(tmp_path / "s1.l02.wav", 1.0)
    steps = [{"action": "say", "who": "a", "text": "One.", "hold": 0.9},
             {"action": "parallel", "id": "p", "do": [
                 {"action": "say", "who": "b", "text": "Two.", "frames": 9}]}]
    assert lines.retime(steps, "1", tmp_path, 4) == ["s1.l02"]
    assert steps[0]["frames"] == 31 and "hold" not in steps[0]
    assert steps[1] == {"action": "wait", "frames": 4}
    assert steps[2]["do"][0]["frames"] == 15
    assert steps[3] == {"action": "wait", "frames": 4}


def test_what_starts_during_a_line_still_does(tmp_path):
    write(tmp_path / "s1.l01.wav", 4.0)
    steps = [{"action": "parallel", "id": "p", "do": [
        {"action": "say", "who": "a", "text": "Run!", "at": 0, "frames": 30},
        {"action": "run_to", "who": "a", "x": 9, "at": 15, "frames": 20}]}]
    assert lines.retime(steps, "1", tmp_path, 4) == ["s1.l01"]
    assert steps[0]["do"][1]["at"] == 30


def test_a_gag_stretches_with_its_lines(tmp_path):
    write(tmp_path / "s1.l01.wav", 2.0)         # 30 frames, and 4 of silence
    write(tmp_path / "s1.l02.wav", 0.4)         # shorter than it had
    act = {"phase": "action"}
    steps = [{"action": "perform", "id": "p",
              "phases": {"anticipation": 5, "action": 40, "recovery": 6},
              "do": [
        {"action": "say", "who": "a", "text": "Long.", "frames": 17, **act},
        {"action": "say", "who": "a", "text": "Hm.", "at": 17, "frames": 20,
         **act},
        {"action": "react", "who": "a", "at": 17, "frames": 6, **act},
        {"action": "sequence", "at": 0, **act, "do": [
            {"action": "wait", "frames": 17},
            {"action": "walk_to", "who": "b", "x": 1, "frames": 23}]}]}]
    assert lines.retime(steps, "1", tmp_path, 4) == []
    p = steps[0]
    # 17 frames became 34; the short line kept its 20, and the 3 after it
    assert p["phases"] == {"anticipation": 5, "action": 57, "recovery": 6}
    assert [s.get("at", 0) for s in p["do"]] == [0, 34, 34, 0]
    assert [s.get("frames") for s in p["do"][:3]] == [30, 6, 6]
    assert [s["frames"] for s in p["do"][3]["do"]] == [34, 23]


def test_only_the_hiss_after_a_line_is_cut():
    t = np.arange(speak.SR) / speak.SR
    x = np.sin(2 * np.pi * 150 * t) * (t < 0.8)
    x += 0.3 * np.sin(2 * np.pi * 7000 * t) * (t > 0.85) * (t < 0.95)
    cut = speak.without_hiss(x, "m")
    assert 0.79 < len(cut) / speak.SR < 0.85
    assert np.allclose(cut[:int(0.75 * speak.SR)], x[:int(0.75 * speak.SR)])
    assert speak.without_hiss(x, "s") is x


def test_a_dog_barks_before_it_talks(tmp_path):
    write(tmp_path / "s1.l01.wav", 1.0)
    write(tmp_path / "s1.l02.wav", 1.0)
    cfg = {"cast": {"dog": {"before": {"sound": "ruff", "caption": "Ruff!"}}}}
    steps = [{"action": "say", "who": "dog", "text": t} for t in ("A.", "B.")]
    first = lines.before(steps, "1", cfg)
    assert list(first) == ["s1.l01"]            # once, for the two lines
    lines.retime(steps, "1", tmp_path, 4, first)
    said = [s["frames"] for s in steps if s["action"] == "say"]
    assert said[1] == 15 and 20 <= said[0] <= 24


def test_every_sound_word_has_its_sound():
    P = ROOT / "projects" / "abe-isaac"
    sounds = json.loads((P / "voices.json").read_text("utf-8"))["sounds"]
    words = set()
    for path in P.glob("scene[0-9]*.json"):
        words |= set(re.findall(r'"label": "([^"]+)"', path.read_text("utf-8")))
    assert words == set(sounds)
    for name in [*sounds.values(), "ruff"]:
        assert lines.seconds(lines.SOUNDS / f"{name}.wav") < 1


def test_sounds_at_a_moment():
    trace = {"blocks": [{"id": "stop", "f0": 30}], "duration": 9.0,
             "events": [{"beat": "ding", "frame": 60}, {"frame": 1}],
             "camera": [{"t0": 0.0}, {"t0": 6.0}]}
    cfg = {"at": {"1": [{"start": "stop", "frames": 3, "sound": "pop"},
                        {"start": "ding", "cut": True, "sound": "slap"},
                        {"start": "stop", "until_cut": True,
                         "sound": "tick"}]}}
    out = add_sound.moments(trace, "1", cfg)
    assert out[:2] == [(2.2, "pop"), (6.0, "slap")]
    ticks = [t for t, _ in out[2:]]
    assert ticks[0] == 2.0 and len(ticks) == 5
    assert ticks[-1] + lines.seconds(lines.SOUNDS / "tick.wav") <= 6.0
    cfg["at"]["1"][0]["start"] = "gone"
    with pytest.raises(SystemExit):
        add_sound.moments(trace, "1", cfg)


def test_a_finished_film_gets_new_sounds_and_nothing_else(tmp_path):
    film = ROOT / "projects" / "balak-balaam"
    now = json.loads((film / "voices.json").read_text("utf-8"))
    (tmp_path / "project").mkdir()
    path = tmp_path / "project" / "voices.json"
    path.write_text(json.dumps({"gap": 9, "cast": {}}))
    lines.main(["--sounds", str(film), str(tmp_path)])
    assert json.loads(path.read_text("utf-8")) == {
        "gap": 9, "cast": {}, "at": now["at"]}
    for scene in now["at"].values():
        assert all((lines.SOUNDS / f"{m['sound']}.wav").exists()
                   for m in scene)


def test_a_sentence_cut_for_its_bubbles_is_one_line():
    say = {"action": "say", "who": "a"}
    steps = [{**say, "text": "Your Balaam"}, {**say, "text": "Buddies card."},
             {**say, "text": "Yes."}, {**say, "who": "b", "text": "No"}]
    lines.join(steps)
    assert [s["text"] for s in steps] == ["Your Balaam Buddies card.", "Yes.",
                                          "No"]


def test_a_missing_clip_stops_it(tmp_path):
    with pytest.raises(SystemExit):
        lines.retime([{"action": "say", "who": "a", "text": "One."}], "1",
                     tmp_path, 4)


@pytest.mark.parametrize("film", ["balak-balaam", "abe-isaac"])
def test_every_line_has_the_clip_of_its_words(film):
    P = ROOT / "projects" / film
    book = json.loads((P / "voices" / "lines.json").read_text())
    seen = set()
    for n in "123456":
        steps = lines.join(json.loads((P / f"scene{n}.json").read_text()))
        for lid, s in lines.scene_lines(steps, n):
            assert book[lid]["text"] == " ".join(s["text"].split()), lid
            assert (P / "voices" / f"{lid}.wav").exists()
            seen.add(lid)
    assert seen == set(book) == {
        p.stem for p in (P / "voices").glob("*.wav")}
