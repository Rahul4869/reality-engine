"""Words that our own code writes over a shot of a story (25 Dec 2026): a message that is typed and deleted letter by letter, read by the eye and told to the judge."""
import json, os, subprocess

import numpy as np
import pytest

from whatifs import storyfx as FX, storypics as SP, storyshort as ST

HERE = os.path.join(os.path.dirname(ST.__file__), "data", "story", "first")


def _story(name):
    with open(os.path.join(HERE, name + ".json"), encoding="utf-8") as f: return json.load(f)


def _clip(path, secs=2.0):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=0x303030:s=360x640:r=30:d={secs}", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)


def _bright(path, t):
    import cv2
    cap = cv2.VideoCapture(str(path)); cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * 30)); ok, f = cap.read(); cap.release(); assert ok
    return int((f.max(axis=2) > 180).sum())


def test_the_letters_come_and_go_one_by_one():
    n = len("I miss you")
    assert [FX.letters(n, "stands", u) for u in (0.0, 0.5, 1.0)] == [n, n, n]
    typed = [FX.letters(n, "typed", u / 20) for u in range(21)]; gone = [FX.letters(n, "deleted", u / 20) for u in range(21)]
    assert typed == sorted(typed) and typed[0] == 0 and typed[-1] == n
    assert gone == sorted(gone, reverse=True) and gone[0] == n and gone[-1] == 0 and len(set(gone)) > 5
    both = [FX.letters(n, "typed then deleted", u / 20) for u in range(21)]
    assert both[0] == 0 and max(both) == n and both[-1] == 0


def test_the_words_are_seen_on_the_clip_and_are_gone_at_its_end(tmp_path):
    src, out = tmp_path / "a.mp4", tmp_path / "b.mp4"; _clip(src)
    FX.written(str(src), {"words": "I miss you", "how": "deleted"}, str(out), 2.0)
    assert _bright(src, 0.1) == 0 and _bright(out, 0.1) > 300 and _bright(out, 1.95) == 0


@pytest.mark.parametrize("words", ["I miss you", "Mum's in hospital. I'm sorry.", "a" * 8 + " " + "b" * 12 + " " + "c" * 10])
def test_the_words_stay_in_the_strip_the_app_leaves_free(words):
    _ink, a, _dark = FX._plate(1920, 1080, words, len(words)); ys, xs = np.where(a[:, :, 0] > 0.5)
    assert 0.10 * 1920 < ys.min() and ys.max() < 0.27 * 1920 and 0.06 * 1080 < xs.min() and xs.max() < 0.94 * 1080      # under the app's bar, over the buttons and the captions, clear of both edges


def test_a_new_sentence_begins_on_a_line_of_its_own():
    rows = lambda words: int((np.diff((FX._plate(1920, 1080, words, len(words))[1][:, :, 0] > 0.5).any(axis=1).astype(int)) == 1).sum()); assert rows("Oh no") == 1 and rows("Oh. No") == 2


def test_a_shot_keeps_its_written_words_and_the_judge_reads_them():
    raw = _story("the-reply"); raw["beats"][0]["shots"][0]["written"] = {"words": "I miss you", "how": "deleted"}
    st = ST.read(raw); x = ST.shots(st)[0]
    assert x["written"] == {"words": "I miss you", "how": "deleted"}
    assert "written large over the picture by our code, deleted: I miss you" in ST.in_words(x)
    assert "(; " not in ST.in_words(dict(x, effect="", crowd="", bubble="", wears=""))
    for how in FX.WRITTEN: raw["beats"][0]["shots"][0]["written"] = {"words": "I miss you", "how": how}; assert ST.shots(ST.read(raw))[0]["written"]["how"] == how
    raw["beats"][0]["shots"][0]["written"] = {"words": "a" * 60, "how": "deleted"}
    with pytest.raises(ST.Unread): ST.read(raw)
    raw["beats"][0]["shots"][0]["written"] = {"words": "I miss you", "how": "burning"}
    with pytest.raises(ST.Unread): ST.read(raw)


def test_the_film_shows_them_and_a_fault_never_stops_it(tmp_path, monkeypatch):
    src = tmp_path / "c0.mp4"; _clip(src); st = {"beats": [{"shots": [{"written": {"words": "I miss you", "how": "stands"}}]}]}
    monkeypatch.setattr(ST, "shots", lambda s: s["beats"][0]["shots"])
    got = SP._dressed(st, 1, str(src), [], 2.0, False, str(tmp_path), "T", {}, {})
    assert got != str(src) and _bright(got, 1.0) > 300
    monkeypatch.setattr(FX, "written", lambda *a: 1 / 0)
    assert SP._dressed(st, 1, str(src), [], 2.0, False, str(tmp_path), "T", {}, {}) == str(src)


def test_a_red_word_stands_under_the_words_as_long_as_one_letter_stands():
    red = lambda n: int(((p := FX._plate(1920, 1080, "I miss you", n, "UNSENT"))[0][:, :, 2] - p[0][:, :, 0] > 100).sum()); assert red(1) == red(10) > 500 and red(0) == 0
    ink, a, _dark = FX._plate(1920, 1080, "I miss you", 10, "UNSENT"); rows = np.where((ink[:, :, 2] - ink[:, :, 0] > 100).any(axis=1))[0]; white = np.where((ink[:, :, 0] > 200).any(axis=1))[0]; assert white.max() < rows.min() and rows.max() < 0.27 * 1920


def test_the_word_under_it_is_kept_and_told_to_the_judge():
    raw = _story("the-reply"); raw["beats"][0]["shots"][0]["written"] = {"words": "I miss you", "how": "typed", "under": "UNSENT"}; x = ST.shots(ST.read(raw))[0]
    assert x["written"]["under"] == "UNSENT" and "typed: I miss you, and under it in red UNSENT" in ST.in_words(x)


def test_a_red_word_may_stand_alone_and_comes_in_the_first_half_of_the_shot(tmp_path):
    """The last picture of THE REPLY: the old photograph, and over it only UNSENT."""
    ink, a, _dark = FX._plate(1920, 1080, "", 1, "UNSENT"); rows = np.where((ink[:, :, 2] - ink[:, :, 0] > 100).any(axis=1))[0]; assert 0.10 * 1920 < rows.min() and rows.max() < 0.27 * 1920 and rows.max() - rows.min() > 60 and not FX._plate(1920, 1080, "", 0, "UNSENT")[1].any()
    raw = _story("the-reply"); x = ST.shots(ST.read(raw))[-1]; assert x["written"] == {"words": "", "how": "typed", "under": "UNSENT"} and "by our code, typed: in red UNSENT)" in ST.in_words(x)
    src, out = tmp_path / "a.mp4", tmp_path / "b.mp4"; _clip(src); FX.written(str(src), x["written"], str(out), 2.0); assert _bright(out, 0.1) == 0 and _bright(out, 1.9) > 100
    raw["beats"][0]["shots"][0]["written"] = {"words": "", "how": "typed"}
    with pytest.raises(ST.Unread): ST.read(raw)
