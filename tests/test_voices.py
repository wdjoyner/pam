"""The voiced version of a film (library/voices)."""

import json
import sys
import wave
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "library" / "voices"))
import lines  # noqa: E402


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


def test_every_line_has_the_clip_of_its_words():
    P = ROOT / "projects" / "balak-balaam"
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
