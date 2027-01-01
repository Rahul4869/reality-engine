"""K96 points 1, 3 and 4: the captions' lesson leaves again, clothes / missing / extra person / wrong number are told apart, a voice's lesson goes to its own writer. Fake mode, no keys, no network."""
from types import SimpleNamespace

import numpy as np
import pytest

from whatifs import comicwrite as CW, core, firsttry as FT, flowplan as FP, models as M, ownshort as OWN, paintbuy as PB, scenecut as SC, storyshort as SS, storyvoice as SV
from tests.test_job96_question import _painted_script
from tests.test_k83_firstgo import _sheet


@pytest.fixture(autouse=True)
def _on(setting):
    setting("FIRST_GO_ON", "TRUE"); core.set_setting("FIRST_GO_ON", "TRUE")


# ------------------------------------------------------------------ 1 captions
class _Joined(Exception):
    pass


def _words_file(monkeypatch, tmp_path, script, voice, p):
    """SC._finish run as a job runs it up to its join(): the words file it hands to join(). Sound and Drive are stood in for."""
    from whatifs import filmteaser as TEASE, voiceheard as VH
    got = {}
    monkeypatch.setattr(SC.SF, "_back", lambda *a, **k: {}); monkeypatch.setattr(SC, "cut_sound", lambda src, parts, out, **k: out)
    monkeypatch.setattr(VH, "duck_file", lambda *a, **k: None); monkeypatch.setattr(VH, "check_file", lambda *a, **k: None); monkeypatch.setattr(SC, "small_writing", lambda *a, **k: [])
    monkeypatch.setattr(TEASE, "add", lambda lid, st, p, long_, script, voice, wd, src, silent, mix, voices, said, parts, total, **k: (silent, mix, voices, said, total))
    def join(silent, sound, ass, out, seconds, **k):
        got["ass"] = open(ass, encoding="utf-8").read(); raise _Joined
    monkeypatch.setattr(SC, "join", join)
    wd = tmp_path / p["ep"]; wd.mkdir()
    with pytest.raises(_Joined): SC._finish("SC20261228090000", {}, p, {"title": "What if every lie turned into a brick?"}, script, voice, str(wd), str(wd), str(wd / "silent.mp4"), None)
    return got["ass"]


def test_the_captions_lesson_stands_in_the_first_making_and_leaves_again(setting, monkeypatch, tmp_path):
    script, voice, c, _said = _painted_script(setting)
    units = SC.units; monkeypatch.setattr(SC, "units", lambda *a: [dict(u, words=[dict(w, w="CLOCKSPELT") for w in u["words"]]) for u in units(*a)])      # the clock spells it its own way
    made = []; real = SC.captions; monkeypatch.setattr(SC, "captions", lambda *a, **k: made.append(1) or real(*a, **k))
    ep = lambda n: f"SH202701020000{n:02d}"

    def short(n):
        """SC._finish up to its join(): (does its words file carry the clock's own spelling, how often its captions were written)."""
        made.clear(); ass = _words_file(monkeypatch, tmp_path, script, voice, dict(c, ep=ep(n), question="", hook=""))
        return "CLOCKSPELT" in ass.upper(), len(made)
    assert short(1) == (True, 1)
    FT.learn("captions", "captions", ep(1))      # what scenemend.again writes when the film judge says no to its captions
    assert short(2) == (False, 1)      # the script's spelling in the first making, written once
    for n in range(3, 21): short(n)
    assert short(21) == (False, 1)      # 1 of 20 came back: 5 of 100, it stays
    assert short(22) == (True, 1)       # 1 of 21: under 5 of 100, it is out
    FT.learn("captions", "captions", ep(22))
    assert short(23) == (False, 1)      # and it comes back when a Short comes back for it


# ------------------------------------------------------------------ 3 kinds
TEN = (("Tom is not in the red jacket.", "the clothes are wrong"),
       ("Mira is not in her blue coat.", "the clothes are wrong"),
       ("Tom wears a green shirt instead of the red jacket.", "the clothes are wrong"),
       ("Mira's blue coat is missing in the second field.", "the clothes are wrong"),
       ("Mira is missing from the first field.", "somebody is missing"),
       ("The man in the red jacket is missing.", "somebody is missing"),
       ("An unnamed woman stands behind them.", "something came in that was not told"),
       ("An extra old man stands at the door.", "something came in that was not told"),
       ("Three men stand there instead of two.", "the number is wrong"),
       ("Mira appears twice in the third field.", "the number is wrong"))


def test_ten_refusals_are_told_apart_through_the_sheets_book():
    for n, (why, _kind) in enumerate(TEN): FT.sheet("F1", f"flow_{n:02d}", [why], names=["Mira", "Tom"])
    rows = {r["id"].split("|")[1]: FT._json(r).get("kinds") for r in core.store().rows("Stories") if r.get("kind") == "sheetkind"}
    assert [rows[f"flow_{n:02d}"] for n in range(len(TEN))] == [[kind] for _why, kind in TEN]
    said = dict((k, s) for k, _w, s in FT.KINDS)
    for kind in {k for _why, k in TEN}: assert said[kind].endswith(".") and ". " not in said[kind], kind      # one whole sentence: a long order drops it whole


def test_a_coat_that_is_wrong_puts_the_clothes_sentence_into_the_next_order(tmp_path, monkeypatch):
    answers = []
    def buy(kind, text, ep, path, refs=()):
        open(path, "wb").write(b"x"); return path
    monkeypatch.setattr(PB, "cut", lambda path, sheet, out, **k: {"faults": [], "fields": [{"file": path, "ok": True, "name": f["name"]} for f in sheet["fields"]], "pic": path})
    monkeypatch.setattr(PB, "_check_moment", lambda files, sheet, look, ep: answers.pop(0))
    for n in ("_first", "_changed", "_remember"): monkeypatch.setattr(PB, n, lambda *a, **k: None)
    sh = dict(_sheet(), text="ORDER")
    for k, why in enumerate(("Tom is not in the red jacket.", "Mira is not in her blue coat.")):
        answers[:] = [(False, why), (True, "")]; PB.sheet_ready("F1", dict(sh, id=f"flow_{k:02d}"), str(tmp_path / str(k)), buy=buy, pays=lambda need: True)
    FT.record({"id": "F1", "closed": "2026-12-29T10:00:00Z"}, ended=True)
    said = dict((k, s) for k, _w, s in FT.KINDS); order = FP.order(_sheet())
    assert said["the clothes are wrong"] in order and said["somebody is missing"] not in order and len(order) <= FP.ORDER_MOST


# ------------------------------------------------------------------ 4 the voice's lesson
class _Heard:
    """A voice's backend as storyvoice._said_once takes it: one line, and no second take comes."""
    words, guessed = {0: [1]}, set()
    def again(self, run, units): return None


def _voice_came_back(monkeypatch, ep):
    """storyvoice._said_once with three places of speech nobody wrote: what it keeps for the writer."""
    monkeypatch.setattr(SV, "unworded", lambda *a, **k: [(0.1, 0.11, 0.01), (0.2, 0.21, 0.01), (0.3, 0.31, 0.01)])
    SV._said_once(_Heard(), [SimpleNamespace(text="a line", mark="", passage=0)], [0], lambda: (np.zeros(SV.SR, np.float32), [("a", 0.4, 0.6)], [0.0, 1.0]), ep)


def _orders(monkeypatch):
    """The order text that leaves for each writer: {who: text}."""
    monkeypatch.setattr(OWN, "month_inr_cell", lambda *a: 300.0)      # the own Shorts' writer is asked only inside their own money line
    got = {}
    def model(role, system, prompt, **k): got["short"] = prompt; raise ValueError("stop here")
    monkeypatch.setattr(M, "ask", model); SS._draft("THE ORDER", "SH202701030000")
    def own(role, prompt, **k): got["own"] = prompt; raise RuntimeError("stop here")
    monkeypatch.setattr(OWN, "_six", lambda now: [{"title": "a door that answers", "idea": "I1", "tell_kind": ""}])      # K97: one call writes the stock
    with pytest.raises(Exception): OWN.fill(ask=own)
    for step in ("telling", "words"):      # the long film's two writers: its telling and its paper
        def ask(role, prompt, **k): got[step] = prompt; return {"ok": 1}
        CW.ask_read(CW.Purse("SP202701030000", spent=lambda ep: 0.0, keep=0, stop=1e9), ask, step, "s", "P", lambda d: d)
    return got


@pytest.mark.parametrize("ep, hears", [("SH202701020000", ("short", "own")), ("BRK202701020000", ("short", "own")), ("OS20270102000000", ("short", "own")),
                                       ("SP202701020000", ("telling", "words")), ("CF202701020000", ("telling", "words"))])
def test_a_voices_lesson_goes_to_the_writer_of_its_own_kind_of_film(monkeypatch, ep, hears):
    _voice_came_back(monkeypatch, ep)
    said = FT.SAY["voice"][0][1]; got = _orders(monkeypatch)
    assert {who for who, text in got.items() if said in text} == set(hears)
