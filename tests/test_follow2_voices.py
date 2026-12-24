"""FOLLOW2 row 5 (23 Dec 2026): a figure may speak with the narrator's own voice (the one whose story it is). A new kind of voice is one line in storyshort.VOICES and one in storysound.CAST. How many people and voices
a story may have stays as it was. Fake mode, no keys, no network."""
import pytest
from whatifs import eleven as EL, storyshort as ST, storysound as SS, storyvoice as SV
from tests.test_story_voice import first, seller      # noqa: F401 - fixture
from tests.test_story_write import codes, raw


def test_a_figure_may_speak_with_the_narrators_own_voice(setting):
    r = raw(); r["figures"][0]["voice"] = "narrator"; st = ST.read(r); me = st["figures"][0]; assert me["voice"] == ST.NARRATOR and "voice" not in codes(st)
    for cell, name in (("voice_el_v4|Darian", "Darian"), ("voice_el_v4|Sawyer", "Sawyer")): setting("SHORT_VOICE_D", cell); v = SV.voices(st); assert v[me["id"]] == v["NARRATOR"] == name      # whoever tells the Shorts, the two stay one


def test_it_is_spoken_so_and_when_the_seller_refuses_that_voice_both_take_the_same_one(seller, tmp_path, monkeypatch):
    st = first(); me = next(f for f in st["figures"] if f["id"] == "YOU"); me["voice"] = ST.NARRATOR; st["beats"][2]["lines"].append({"who": "YOU", "tone": "calm", "say": "Me too."})
    v = SV.speak(st, "SHV8", str(tmp_path)); who = v["timeline"]["eleven_voices"]; assert who["YOU"] == who["NARRATOR"] == "Darian"
    EL._GONE.clear(); real = EL._call
    def call(mid, args, usd=0.0):
        if args["voice"] == EL._voice_id("Darian"): raise RuntimeError("fal result 422: voice not found")
        return real(mid, args)
    from tests.test_lasting_voices_22dec import refused
    refused("Darian")      # ONE VOICE (24 Dec 2026, BY DESIGN): only after three days of refusing (tests/test_steady2_24dec.py)
    monkeypatch.setattr(EL, "_call", call); who = SV.speak(st, "SHV9", str(tmp_path))["timeline"]["eleven_voices"]; assert who["YOU"] == who["NARRATOR"] != "Darian"


def test_the_writer_reads_what_each_voice_is_and_no_more_people_or_voices_than_before():
    f = ST.form(); assert (ST.FIGURES, ST.SPEAKERS) == (6, 6) and "six voices with the narrator at the most" in f and all(f"{k} ({what})" in f for k, what in ST.VOICES.items()) and "@@" not in f


def test_a_new_kind_of_voice_is_one_line_here_and_one_there(monkeypatch):
    r = raw(); r["figures"][0]["voice"] = "OLD_DOG"
    with pytest.raises(ST.Unread, match="OLD_DOG"): ST.read(r)
    monkeypatch.setitem(ST.VOICES, "OLD_DOG", "a dog of fourteen"); monkeypatch.setitem(SS.CAST, "OLD_DOG", "Finley")
    st = ST.read(r); assert SV.voices(st)[st["figures"][0]["id"]] == "Finley" and "OLD_DOG (a dog of fourteen)" in ST.form()
