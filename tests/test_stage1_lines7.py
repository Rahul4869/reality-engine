"""SET ONE, VERSION 7 (24 Dec 2026): what is said and read is American, every film still fits its length and its makers, and a thing can fall and fly up again in ONE clip: a shot with "same" and "reverse" shows the earlier shot's own clip
run the other way, so nothing is bought and no seam is seen. The words of a story live in its file alone: nothing here repeats one. Fake mode, no keys."""
import json, os, re, subprocess
import pytest
from whatifs import core, storypics as SP, storyshort as ST
from tests.test_story_pics import eye, first, road      # noqa: F401 - fixtures
from tests.test_stage1_reverse import turned      # noqa: F401
from whatifs.storyshort import cast, first_list      # as they ship: tests/conftest.py gives the older tests the stories and people they were written for

@pytest.fixture
def shipped(monkeypatch): monkeypatch.setattr(ST, "cast", cast); monkeypatch.setattr(ST, "first_list", first_list); return first_list()


def test_what_is_said_and_read_is_american(shipped):
    for st in shipped:
        text = " ".join([ST.text(st), st["title"], st["other_title"], st["screen"], st["own_question"], st["send_to"], ST.cast.__name__])
        assert not re.search(r"pyjama|ladybird|neighbour|colour|\bgrey|favourite|turns round\b|whilst|\bmum\b|metre", text, re.I), (st["id"], text)


def test_every_film_fits_its_length_and_its_makers_and_no_sound_lies_behind_its_shot(shipped):
    for st in shipped:
        assert ST.LEN_S[0] <= ST.seconds(st) <= 52.0 and len(ST.pictures(st)) <= ST.PICTURES and len(ST.filmed(st)) <= int(core.DEFAULTS["STORY_CLIPS"][0]) and ST.shots(st)[0]["seconds"] >= ST.FIRST_S, st["id"]
        assert all(h["at"] < b["shots"][h["shot"] - 1]["seconds"] for b in st["beats"] for h in b["sound"]["hits"]), st["id"]


def test_a_clip_that_runs_back_is_no_new_picture_and_no_new_clip():
    st = first(); shots = ST.shots(st); k = next(k for k in range(3, len(shots)) if k in ST.filmed(st)); n, p = len(ST.filmed(st)), len(ST.pictures(st)); own = ST.base(st, k) == k
    shots[k - 1].update(same=1, reverse=True); assert ST.turned(st, k) == 1 and k not in ST.filmed(st) and k not in ST.pictures(st) and (len(ST.filmed(st)), len(ST.pictures(st))) == (n - 1, p - own)
    shots[0]["reverse"] = True; assert ST.turned(st, k) == 0 and k in ST.filmed(st)      # what ran back already is not turned again: that shot is filmed anew


def test_the_earlier_shots_clip_is_turned_and_none_is_asked_for(road, turned):
    st = first(); shots = ST.shots(st); k = next(k for k in range(3, len(shots)) if k in ST.filmed(st) and ST.base(st, k) == k); m = k - 1 if k - 1 in ST.filmed(st) else 1
    shots[k - 1].update(same=m, reverse=True); assert ST.turned(st, k) == m; by, go = road(st); r = go()
    assert len(turned) == 1 and os.path.basename(turned[0]) == f"c{m - 1}.mp4" and open(r["clips"][k - 1], "rb").read() == b"back:" + open(r["clips"][m - 1], "rb").read() and k not in r["by_code"]


def test_a_shot_that_runs_back_faster_than_it_fell_still_ends_whole(tmp_path):
    src = str(tmp_path / "c0.mp4"); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=64x112:r=30:d=2.4", "-pix_fmt", "yuv420p", src], check=True)
    out = SP._replay(src, str(tmp_path / "c1.mp4"), 2.0, 1.4); d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out], capture_output=True, text=True).stdout); assert abs(d - 1.4) < 0.12
    d = SP._replay(src, str(tmp_path / "c2.mp4"), 2.0, 2.6); assert abs(float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", d], capture_output=True, text=True).stdout) - 2.0) < 0.12      # the film slows it to its seconds


def test_the_writer_may_ask_for_it(): assert 'together with "same"' in ST.form()


def test_whoever_reads_the_story_is_told_what_is_in_a_bubble_far_behind_and_worn(monkeypatch, setting):
    from whatifs import models as M
    st = first(); x = ST.shots(st)[1]; assert ST.in_words(x) == ST.seen(x) or any(x.get(c) for c in ("bubble", "crowd", "wears")); x.update(bubble="a dog as a king", crowd="ten small dancers", wears="a yellow raincoat")
    line = ST.in_words(x); assert line.startswith(ST.seen(x)) and all(w in line for w in ("in the thought bubble: a dog as a king", "far behind, small: ten small dancers", "worn here: a yellow raincoat"))
    assert line in ST._plain(st); got = []; setting("STORY_RETELL_ON", "TRUE"); monkeypatch.setattr(M, "ask", lambda role, system, prompt, **k: got.append(prompt) or "five sentences"); ST.retell(st, "SHST"); assert line in got[0]

def test_the_invisible_man_is_seen_once_behind_a_thin_tree_while_we_hear_what_he_never_dared():
    st = ST.read(json.loads(ST._file("first/invisible.json"))); seen = [k for k, x in enumerate(ST.shots(st), 1) if "YOU" in x["figures"]]; x = ST.shots(st)[3]
    assert seen == [4] and x["place"] == "PARK" and "broomstick" in x["start"] and x["figures"] == ["YOU", "MAYA"] and 4 in ST.filmed(st)
    b = st["beats"][2]; words = b["lines"][0]["say"].split(); before = words[:words.index("you", 2)]; assert len(before) / len(words) == pytest.approx(b["shots"][0]["seconds"] / sum(y["seconds"] for y in b["shots"][:2]), abs=0.06) and b["lines"][1]["shot"] == 3
