"""24 Dec 2026: rulings that stood on paper only (RULINGS_VS_CODE_24DEC.md, section 1), each held by the code. Offline, fake mode."""
import json, os
import pytest
from whatifs import storyshort as ST, storysound as SS
from tests.test_story_write import raw
from whatifs.storyshort import cast, first_list      # as they ship (tests/conftest.py)

def shipped(monkeypatch): monkeypatch.setattr(ST, "cast", cast); monkeypatch.setattr(ST, "first_list", first_list); return first_list()


# ------------------------------------------------------------------ 1: a directed paper wins over the try of where the music begins
def test_film_two_and_a_directed_film_keep_the_music_of_their_paper():
    assert SS.music_try(2, {}) == "" and [SS.music_try(n, {}) for n in (3, 4, 5)] == ["turn", "first beat", "turn"]
    assert [SS.music_try(n, {"directed": "by hand"}) for n in range(1, 7)] == [""] * 6

@pytest.mark.parametrize("n", [2, 4])
def test_the_road_gives_a_directed_film_no_try(n, monkeypatch):
    st = dict(ST.read(raw()), id="by-hand", directed="by hand, 24 Dec 2026"); monkeypatch.setattr(ST, "films_n", lambda: n - 1); monkeypatch.setattr(ST, "untold", lambda now=None: dict(st)); monkeypatch.setattr(ST, "first_list", lambda: [dict(st)])
    sc = ST.story("SH1"); assert sc["story"].get("directed") and "music_from" not in sc["story"] and not any(x.startswith("music:") for x in sc["story_notes"])


# ------------------------------------------------------------------ 2: FLOAT is film 2, STOP TIME film 3
def test_float_is_told_second_and_stop_time_third(): assert json.loads(ST._file("first.json"))["stories"][:4] == ["shoes.json", "float.json", "stop-time.json", "invisible.json"]

def test_shoes_keeps_its_recordings_and_float_has_others_and_none_twice():
    kin = {x["of"] for x in SS.library().values() if x.get("of")}; assert {"gasp", "breath_in", "breath_out", "sigh"} <= kin
    assert all(SS.recording(k, "shoes") == k for k in kin)      # its film was made with the first of each
    assert all(SS.recording(k, "float") == f"{k}_2" for k in kin) and all(SS.recording(k, "stop-time") == f"{k}_3" for k in kin)
    heard = {h["what"] for b in json.loads(ST._file("first/float.json"))["beats"] for h in b["sound"]["hits"]}; got = [SS.recording(n, "float") for n in sorted(heard)]; assert len(got) == len(set(got))
