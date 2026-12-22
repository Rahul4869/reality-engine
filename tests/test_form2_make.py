"""FORM E "THE COUNTED EVENT" (22 Dec 2026), task 2: nobody on screen, one place in one light - the Short's FIRST picture is the reference every later picture is bought with, and each
clip is asked for the same place, the same light and what goes on from the clip before. Offline: the sellers' door is a stand-in that keeps what it was asked."""
import os, re
import pytest
from whatifs import core, looks as LK, sellers as SL

PLACE = "an empty street 300 miles away, seen over its rooftops, in clear daylight"
def shot(i, picture="a flat-topped grey ash column over the far rooftops", **kw): return dict({"i": i, "picture": picture, "nobody": True, "figure": False, "place": PLACE}, **kw)

@pytest.fixture
def desk(monkeypatch, tmp_path):
    got = []
    def buy(kind, text, episode, path, refs=(), start=None, voice="", seed=None, **kw):
        got.append({"kind": kind, "text": text, "refs": [os.path.basename(r) for r in refs], "start": start}); open(path, "wb").write(b"x"); return path
    monkeypatch.setattr(SL, "buy", buy); return got, str(tmp_path)

def setting(monkeypatch, **kw):
    was = core.S; monkeypatch.setattr(core, "S", was)
    for k, v in kw.items(): core.set_setting(k, v)


def test_nobody_is_on_screen_even_where_the_words_say_your_street():
    s = shot(3, picture="your street, and a man's hat on the road")
    assert LK.shows_figure(s) is False and LK.shows_figure({"picture": s["picture"], "figure": False}) is True      # the form says it, not the words; a form-D shot is read as before
    w = LK.words(s); assert "No people anywhere." in w and LK.card()["figure"][:40] not in w and w.startswith(LK.card()["looks"][LK.look()]) and len(w) <= 900 and w.isascii()


def test_every_later_picture_is_bought_with_the_first_one_as_its_reference(desk):
    got, wd = desk; first = LK.anchor("E", wd); assert first == os.path.join(wd, "f0.png")      # no sheet is read, asked for or needed
    a = shot(0); LK.buyer(a, first)(LK.words(a), first, "SHx", seed="s")
    b = shot(1, picture="the same column, seen closer"); LK.buyer(b, first)(LK.words(b), os.path.join(wd, "f1.png"), "SHx", seed="s")
    assert [g["refs"] for g in got] == [[], ["f0.png"]] and {g["kind"] for g in got} == {LK.FIGURE_KIND}, "the maker that takes a reference makes every picture, whatever SHORT_PLAIN_KIND says"
    assert PLACE in got[0]["text"] and PLACE in got[1]["text"] and "reference picture" in got[1]["text"] and "reference picture" not in got[0]["text"]


def test_a_first_picture_made_again_after_the_others_takes_the_second_as_its_reference(desk):
    got, wd = desk; first = LK.anchor("E", wd); a = shot(0)
    LK.buyer(a, first)(LK.words(a), first, "SHx"); open(os.path.join(wd, "f1.png"), "wb").write(b"x")
    LK.buyer(a, first)(LK.words(a) + " Softer light.", first, "SHx")
    assert [g["refs"] for g in got] == [[], ["f1.png"]] and got[1]["text"].endswith("Softer light.") and "reference picture" in got[1]["text"]


def test_a_picture_written_anew_keeps_the_place_and_the_reference(desk):
    got, wd = desk; first = LK.anchor("E", wd); LK.buyer(shot(4), first).anew("one bright ring on the land")(LK.words(shot(4, picture="one bright ring on the land")), os.path.join(wd, "f4.png"), "SHx")
    assert got[0]["refs"] == ["f0.png"] and "one bright ring on the land" in got[0]["text"] and PLACE in got[0]["text"]


def test_the_clip_is_asked_for_the_same_place_the_same_light_and_what_goes_on():
    w = LK.clip_words(shot(2, doing="dust jumps from the shaking road", before="the ring keeps widening over the land"))
    assert w.startswith("Dust jumps from the shaking road.") and "goes on from the clip before: the ring keeps widening over the land." in w and LK.CLIP_BEGUN in w
    assert "the same place and the same light" in w.lower() and PLACE in w and "no people" in w and "fingers" not in w and "lip movement" not in w and len(w) <= 900
    first = LK.clip_words(shot(0, doing="the grey column climbs")); assert "clip before" not in first and PLACE in first
    long_ = LK.clip_words(shot(2, picture="ash " * 300, doing="dust jumps", before="the ring widens")); assert len(long_) <= 900 and long_.endswith("no camera cuts.") and PLACE in long_      # the picture's words give way, never the place or the list


def test_a_kind_that_takes_references_gets_the_first_picture_with_every_clip(desk, monkeypatch):
    from whatifs import clips as CL
    got, wd = desk; monkeypatch.setattr(CL, "shape_ok", lambda *a: (True, "")); monkeypatch.setattr(LK, "clip_kind", lambda: "clip_omni_720_3s")
    LK.clip(os.path.join(wd, "f2.png"), "words", os.path.join(wd, "c2.mp4"), "SHx", LK.anchor("E", wd)); assert got[0]["refs"] == ["f0.png"]
    monkeypatch.setattr(LK, "clip_kind", lambda: "clip_heygen_768_5s")
    LK.clip(os.path.join(wd, "f2.png"), "words", os.path.join(wd, "c3.mp4"), "SHx", LK.anchor("E", wd)); assert got[1]["refs"] == [] and got[1]["start"].endswith("f2.png")      # it takes a start picture only: the place reaches it through that picture


def test_form_e_is_ready_without_the_figures_sheet_and_form_d_is_not():
    assert "SHORT_SHEET_FILE" in LK.ready() and LK.ready() == LK.ready("D") and LK.ready("E") == ""


@pytest.mark.parametrize("cell,value", [("SHORT_LOOK", "C"), ("SHORT_CLIP_KIND", "clip_x"), ("SHORT_VOICE_D", "George")])
def test_form_e_is_not_started_on_a_cell_that_cannot_be_read(cell, value, monkeypatch):
    real = LK.S; monkeypatch.setattr(LK, "S", lambda k, *a: value if k == cell else real(k, *a)); assert cell in LK.ready("E")


def test_form_e_speaks_with_the_shorts_voice_cell_as_form_d_does(monkeypatch):
    from whatifs import eleven as EL, shortvoice as SV
    seen = []; monkeypatch.setattr(EL, "forcing", lambda *a: seen.append(a) or __import__("contextlib").nullcontext())
    for f in ("D", "E", "A"):
        with LK.voice_force(f): pass
    kind, name = LK.voice_pick(); want = LK.VOICE_KINDS[kind] + (name,)
    assert seen == [want, want] and SV.guide("E") == SV.guide("D")      # one cell, one voice: no name stands in the code
    e, d = (SV.plan(["If it falls, it lands.", "It rolls.", "It stops."], fmt=f) for f in ("E", "D")); assert [x["pace"] for x in e] == [x["pace"] for x in d] and "last count" in e[-1]["feel"]


def test_the_look_of_a_price_counts_every_picture_of_e_at_the_maker_that_takes_references():
    assert LK.usd(True) == 0.06 and LK.plan_usd(True) == LK.MEASURED_USD["pic_google"]


def test_the_last_try_of_a_faulty_picture_never_asks_for_a_figure_where_nobody_is_on_screen(monkeypatch, tmp_path):
    from whatifs import shorts2 as SH
    said = []; monkeypatch.setattr(SH, "_picture_eye", lambda *a: {"ok": False, "shows": True, "clean": False, "why": "letters", "show": ""}); monkeypatch.setattr(SH, "_picture_road", lambda *a, **k: {"ok": True, "bought": 0})
    def still(words, path, ep, seed=None, w=None, h=None, tail=""): said.append(words)
    for s in (shot(3), {"i": 3, "picture": "a bent road sign", "said": "x"}):
        said.clear(); SH._picture_mend({"beats": [{"line": "x"}]}, s, str(tmp_path / "f3.png"), "WORDS.", "SHx", 720, 1280, {"open": True, "looked": 0, "remade": 0, "faulty": 0}, still)
        assert len(said) == SH.PICTURE_FIX_TRIES + SH.PICTURE_LAST_TRIES
        if s.get("nobody"): assert not any(re.search(r"\b(figure|hand|face)s?\b", w.lower()) for w in said) and said[-1].endswith("plain surfaces without lettering.") and "No text, no letters" in said[0], said
        else: assert said[0].endswith(SH.PICTURE_NOT_CLEAN) and said[-1].endswith(SH.PICTURE_SIMPLE)               # every other form: the words of today
