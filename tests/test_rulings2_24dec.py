"""24 Dec 2026: rulings that stood on paper only (RULINGS_VS_CODE_24DEC.md, section 1), each held by the code. Offline, fake mode."""
import json, os
import pytest
from whatifs import storyshort as ST, storysound as SS
from tests.test_story_write import raw
from whatifs.storyshort import cast, first_list      # as they ship (tests/conftest.py)

def shipped(monkeypatch): monkeypatch.setattr(ST, "cast", cast); monkeypatch.setattr(ST, "first_list", first_list); return first_list()


# ------------------------------------------------------------------ 1: a directed paper wins over the try of where the music begins
def test_film_two_and_a_directed_film_keep_the_music_of_their_paper():
    assert SS.music_try(2, {}) == SS.music_try(3, {}) == "" and [SS.music_try(n, {}) for n in (4, 5, 6)] == ["turn", "first beat", "turn"]
    assert [SS.music_try(n, {"directed": "by hand"}) for n in range(1, 7)] == [""] * 6

@pytest.mark.parametrize("n", [2, 4])
def test_the_road_gives_a_directed_film_no_try(n, monkeypatch):
    st = dict(ST.read(raw()), id="by-hand", directed="by hand, 24 Dec 2026"); monkeypatch.setattr(ST, "films_n", lambda: n - 1); monkeypatch.setattr(ST, "untold", lambda now=None: dict(st)); monkeypatch.setattr(ST, "first_list", lambda: [dict(st)])
    sc = ST.story("SH1"); assert sc["story"].get("directed") and "music_from" not in sc["story"] and not any(x.startswith("music:") for x in sc["story_notes"])


# ------------------------------------------------------------------ 2: INVISIBLE is film 1, FLOAT film 2, SHOES film 3 (help desk 4, 25 Dec 2026)
def test_invisible_float_and_shoes_are_the_first_three(): assert json.loads(ST._file("first.json"))["stories"][:3] == ["invisible.json", "float.json", "shoes.json"]

def test_shoes_keeps_its_recordings_and_float_has_others_and_none_twice():
    kin = {x["of"] for x in SS.library().values() if x.get("of")}; assert {"gasp", "breath_in", "breath_out", "sigh"} <= kin
    assert all(SS.recording(k, "shoes") == k for k in kin)      # its film was made with the first of each
    assert all(SS.recording(k, "float") != k for k in kin) and len(kin) > 3
    told = [n[:-5] for n in json.loads(ST._file("first.json"))["stories"]]; assert all(SS.recording(k, a) != SS.recording(k, b) for k in ("gasp", "breath_in", "sigh") for a, b in zip(told, told[1:]))      # never the same breath in two films one after the other
    heard = {h["what"] for b in json.loads(ST._file("first/float.json"))["beats"] for h in b["sound"]["hits"]}; got = [SS.recording(n, "float") for n in sorted(heard)]; assert len(got) == len(set(got))


# ------------------------------------------------------------------ 3: every mood of our stories has a recording; the tune made by code is heard in none
def test_no_story_of_ours_reaches_the_tune_made_by_code(tmp_path, monkeypatch):
    def tune(mood, n, rng): raise AssertionError(f"{mood}: the tune made by code")
    monkeypatch.setattr(SS, "tune", tune); SS.pieces.cache_clear(); told = shipped(monkeypatch); assert len(told) >= 17
    for st in told:
        for how in ("", "first beat", "turn"):      # whichever try its film falls on
            x = dict(st, music_from=how) if how else st; ck = SS.plain_clock(x); SS.track(x, ck, ck[-1]["end"], "SHR", str(tmp_path / "t.wav"), music=lambda mood, n: SS.piece(mood, n, "SHR", st["id"]))

@pytest.mark.parametrize("mood", ST.MOODS)
def test_every_mood_has_a_recording_that_lasts_our_longest_film(mood):
    SS.pieces.cache_clear(); assert all(SS.piece(mood, 60 * SS._SR, f"SH{k}") is not None and SS.choice(mood, f"SH{k}")["name"] for k in range(8))
    if mood == "EPIC": assert {SS.choice(mood, f"SH{k}")["name"] for k in range(20)} <= {x["name"] for x in SS.pieces() if "EPIC" in x["moods"]} and len({SS.choice(mood, f"SH{k}")["name"] for k in range(20)}) >= 2      # RULES 39: the shelf grew, a good piece heard again takes turns


# ------------------------------------------------------------------ 5: his other orange sock lies hidden in one picture of each story
SOCK = "the-reply repair double take-back deleted read-minds three-wishes photo-of-tomorrow one-day-back hundred-feet-tall invisible boss the-powers shadow fly-unseen".split()      # not float, stop-time, shoes: written anew elsewhere tonight

@pytest.mark.parametrize("n", SOCK)
def test_the_picture_that_hides_his_other_sock_says_so(n):
    f = json.loads(ST._file(f"first/{n}.json")); flat = [s for b in f["beats"] for s in b["shots"]]; k = f["other_sock"]["shot"] - 1; assert "ORANGE sock" in flat[k]["start"] or n == "the-powers" and "orange light leaks from one of her boots" in flat[k]["start"]
    assert sum(s["seconds"] for s in flat[:k]) >= 3.0 and flat[k]["seconds"] >= 1.5 or n == "fly-unseen"      # seen at 1.6 s there, as version 10 has it


# ------------------------------------------------------------------ 7: search terms go into the tags, never as a list under the film
FILM = {"id": "SHSTOP", "kind": "short", "slate": "story:time", "title": "What If You Could Stop Time For A Day?", "script": "You can stop time. Your tea hangs in the air."}

def test_the_description_holds_no_list_of_search_terms():
    from whatifs import core, publicdoor as DOOR, release as REL
    DOOR.LEGACY, was = True, DOOR.LEGACY
    try:
        base = REL.texts(FILM)["youtube"]["description"]; terms = ["how to stop time", "stop time story", "stop time animation"]
        core.store().replace("Search_Terms", [{"ts": "2026-12-24T00:00:00Z", "since": "2026-11-26", "term": t, "views": 90 - k, "engaged": 0} for k, t in enumerate(terms)])
        yt = REL.texts(FILM)["youtube"]; assert yt["description"] == base and "People also search" not in base and set(terms) <= set(yt["tags"]) and sum(t in base.lower() for t in terms) <= 2
    finally: DOOR.LEGACY = was


# ------------------------------------------------------------------ 8: whose story and characters they are, in the channel's own name from its cell
def test_the_text_beside_a_story_says_whose_it_is(setting):
    from whatifs import release as REL
    for name in (None, "A Name For This Test"):
        if name: setting("CHANNEL_NAME", name)
        from whatifs.core import channel_name
        line = f"Original story and characters by {channel_name()}."; assert name is None or name in line
        tx = REL.texts(FILM); all3 = (tx["youtube"]["description"], tx["instagram"]["caption"], tx["facebook"]["description"]); assert all(t.split("\n").count(line) == 1 and REL.HOW not in t for t in all3)
    science = REL.texts({"id": "SHSCI", "kind": "short", "title": "The Day the Moon Left", "format": "S1", "script": "The Moon just left. You felt it in your knees."}); assert "Original story" not in str(science)


# ------------------------------------------------------------------ 9: the gesture one knows him by stands in the writer's book
def test_the_writer_reads_the_habit_of_our_man():
    line = next(x for x in ST.book().splitlines() if x.startswith("- OUR MAN")); assert "once or twice a film he pulls his cardigan straight" in line
