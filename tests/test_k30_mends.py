"""K30 mends found by two attack reviews: who is I, the second take, cut speech, retold orders, a film over its stop, the closed machine, bought clips. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json
from types import SimpleNamespace as NS

import numpy as np
import pytest
from tests.test_comicfilm import bought_drawings, road      # noqa: F401  the offline road of a comic film


def _cf():
    from whatifs import comicfilm as CF
    return CF


def _told(paper, say, narrator="Darian"):
    from whatifs import comicfilm as CF
    return {q["name"]: (q["sex"], q["i"]) for q in CF.paper_people(paper, [{"who": "", "say": say}], narrator)}


# 1 -------------------------------------------------------------- the first person is not always the I who tells
def test_a_mans_voice_does_not_make_the_sister_the_i():
    paper = {"people": [{"name": "Lena", "sex": "she"}, {"name": "Tom", "sex": "he"}]}
    assert _told(paper, "My sister never told anyone what she saw.") == {"Lena": ("she", False), "Tom": ("he", True)}
    two = {"people": [{"name": "Lena", "sex": "she"}, {"name": "Tom", "sex": "he"}, {"name": "Ben", "sex": "he"}]}
    assert [i for _, i in _told(two, "My sister never told anyone.").values()] == [False, False, False]      # not known: nobody, never a guess
    assert _told({"people": [{"name": "Lena", "sex": "she"}]}, "I never told anyone.") == {"Lena": ("she", True)}      # the story says otherwise


def test_the_writers_own_mark_is_read_first():
    paper = {"people": [{"name": "Anton", "sex": "he", "child": False}, {"name": "Mia", "sex": "she", "child": True}, {"name": "Leo", "sex": "he", "child": True, "i": True}]}
    assert _told(paper, "I was eight when Anton came.") == {"Anton": ("he", False), "Mia": ("she", False), "Leo": ("he", True)}


def test_the_writers_people_shape_asks_for_the_mark():
    from whatifs import comicwrite as CW
    shape = CW.SPINE.split('"people": [{')[1].split("}]")[0]
    assert '"i":' in shape, shape


def test_a_grandmother_without_a_sex_does_not_become_he():
    paper = {"people": [{"name": "Grandmother"}]}
    assert _told(paper, "My grandmother kept one key.") == {"Grandmother": ("", False)}
    assert _told({"people": [{"name": "hero"}]}, "I kept one key.") == {"hero": ("he", True)}


# 2 to 4 --------------------------------------------------------- speech no word covers. A tone is a voice
def _voice(secs, *spans):
    from whatifs import voice as V
    x = np.zeros(int(secs * V.SR), np.float32)
    for a, b in spans:
        i, j = int(a * V.SR), int(b * V.SR)
        x[i:j] = .3 * np.sin(2 * np.pi * 180 * np.arange(j - i) / V.SR)
    return x


def _loud(x):
    from whatifs import voice as V
    step = V.SR // 100; n = len(x) // step
    return float(np.sum(np.sqrt(np.mean(x[:n * step].reshape(n, step).astype(np.float64) ** 2, 1)) > .05)) / 100


def _w(*rows): return [{"w": w, "s": s, "e": e} for w, s, e in rows]


class Be:
    def __init__(self, parts, words, anew=None): self.parts, self.words, self.anew, self.asked = dict(enumerate(parts)), dict(enumerate(words)), anew, 0
    def take(self, i, u): return self.parts[i], self.words[i]
    def again(self, g, units): self.asked += 1; return self.anew


def _spoken(be, *marks):
    from whatifs import storyvoice as SV
    units = [NS(passage=0, mark=m, text="Words.", direction="") for m in marks]
    return SV._passages(be, units)[1][0]


def test_a_second_take_that_says_fewer_words_does_not_win():
    first = _voice(15.2, *[(.1 + 1.5 * k, .5 + 1.5 * k) for k in range(10)], *[(.6 + 1.5 * k, 1.4 + 1.5 * k) for k in range(3)])
    said = _w(*[(f"w{k}", .1 + 1.5 * k, .5 + 1.5 * k) for k in range(10)])
    short = _voice(4.3, *[(.1 + .5 * k, .5 + .5 * k) for k in range(8)])      # the last two words were never said
    heard = _w(*[(f"w{k}", .1 + .5 * k, .5 + .5 * k) for k in range(8)], ("w8", 4.1, 4.12), ("w9", 4.13, 4.15))
    be = Be([first], [said], {0: (short, heard)})
    assert _loud(_spoken(be, "[calmly]")) == pytest.approx(4.0, abs=.15) and be.asked == 1      # the first one, its other speech cut out


def test_an_ordered_laugh_that_opens_the_second_line_stays():
    one, two = _voice(3.0, (.1, .5), (.6, 1.0), (1.3, 2.4)), _voice(1.2, (.6, 1.1))      # the line border falls after the laugh
    be = Be([one, two], [_w(("We", .1, .5), ("ran.", .6, 1.0)), _w(("Home.", .6, 1.1))])
    assert _loud(_spoken(be, "[calmly]", "[laughs]")) == pytest.approx(.4 + .4 + 1.1 + .5, abs=.1)


def test_an_ordered_laugh_that_opens_the_second_line_of_a_kept_voice_stays():
    from whatifs import storyvoice as SV, voice as V
    x = _voice(4.2, (.1, .5), (.6, 1.0), (1.3, 2.4), (3.6, 4.1))
    units = [{"start": 0.0, "end": 3.0, "passage": 0, "words": _w(("We", .1, .5), ("ran.", .6, 1.0))}, {"start": 3.0, "end": 4.2, "passage": 0, "words": _w(("Home.", 3.6, 4.1))}]
    y = SV.written_only(x, V.SR, units, [{"say": "We ran.", "tone": ""}, {"say": "Home.", "tone": "laughing"}])[0]
    assert _loud(y) == pytest.approx(.4 + .4 + 1.1 + .5, abs=.1)


def test_a_kept_voice_is_never_cut_after_a_guessed_last_word():
    from whatifs import storyvoice as SV, voice as V
    guessed = _w(("We", .1, .5), ("ran", .6, 1.0), ("home", 1.0, 1.3), ("now.", 1.3, 1.6))      # the seller timed two words: the rest were laid end to end, 0.3 s each
    x = _voice(2.75, (.1, .5), (.6, 2.7))
    assert SV.written_only(x, V.SR, [{"start": 0.0, "end": 2.75, "passage": 0, "words": guessed}], [{"say": "We ran home now."}])[2] == 0.0
    two = [{"start": 0.0, "end": 2.75, "passage": 0, "words": guessed}, {"start": 2.75, "end": 3.75, "passage": 1, "words": _w(("Then.", 2.9, 3.4))}]      # a take's end inside the piece
    assert SV.written_only(_voice(3.75, (.1, .5), (.6, 2.7), (2.9, 3.4)), V.SR, two, [{"say": "We ran home now."}, {"say": "Then."}])[2] == 0.0
    timed = _w(("We", .1, .5), ("ran", .6, 1.0), ("home.", 1.1, 1.6))      # the seller's own last word: what follows it is still nobody's
    assert SV.written_only(_voice(2.75, (.1, .5), (.6, 1.0), (1.1, 1.6), (1.9, 2.7)), V.SR, [{"start": 0.0, "end": 2.75, "passage": 0, "words": timed}], [{"say": "We ran home."}])[2] > .7


# 5 -------------------------------------------------------------- a retold film asks under new names, never for its old orders
def _named(monkeypatch, tmp_path, **p):
    """The name under which the writing of this film orders at half price (comicwrite.Purse._slot)."""
    from whatifs import comicfilm as CF, comicwrite as CW, models as M
    got = []
    def run(*a, **k): got.append(CW.LATER["paper"]); raise M.BatchLater("an order is out")
    monkeypatch.setattr(CW, "run", run); monkeypatch.setattr(CF, "_back_in", lambda *a: None); monkeypatch.setattr(CF.SF, "_store", lambda *a: None)
    with pytest.raises(M.BatchLater): CF._write(dict({"id": "F", "title": "t", "plan": {}}, **p), str(tmp_path), set(), how={"urgent": False})
    return got[0]


def test_a_retold_film_does_not_read_its_old_writing_orders(monkeypatch, tmp_path):
    assert _named(monkeypatch, tmp_path) == "F"
    assert _named(monkeypatch, tmp_path, retold=1) != "F"


def test_what_the_credit_reads_of_a_retold_order_is_still_booked_on_its_film(monkeypatch, tmp_path):
    from whatifs import comicwrite as CW, models as M
    from whatifs.org import finance as FIN
    booked = []
    monkeypatch.setattr(M, "ask_batch", lambda *a, **k: booked.append(k["episode"]) or {})
    book = NS(tag="", file=lambda key, end: str(tmp_path / f"{key}{end}"))
    purse = CW.Purse(FIN.WIDE_PREFIX + "x", spent=lambda ep: 0.0, keep=0.0, stop=1e6); purse.at = (book, "spine")
    with CW.half_price("F|retold"): purse._later(None, "spine", "s", "p", "story_writer", str(tmp_path / "o.json"), {"system": "s", "prompt": "p", "max_tokens": 100, "batch_id": "b"})
    assert booked == ["F"]


# 6 -------------------------------------------------------------- a film over its own stop never gets money back: it holds the others once, not for good
def _two_waits(monkeypatch, stop):
    """One paid film meets `stop` at its pictures, waits, is given up, is taken up again and waits again; then the day after."""
    from whatifs import comicfilm as CF, notify as NT
    from tests.test_comicfilm import NOW, paper
    pays, told, first, day = CF._pays, [], [], dt.timedelta(days=1)
    def no_money(p, what, need, after):
        first.append(p["id"])
        if after == "pictures" and p["id"] == first[0]: raise stop
        return pays(p, what, need, after)
    monkeypatch.setattr(CF, "_pays", no_money); send = NT.send
    monkeypatch.setattr(NT, "send", lambda kind, line, *a, **k: (told.append(line), send(kind, line, *a, **k))[1])
    fid = CF.run(NOW)["id"]; CF.run(NOW + (CF.WAIT_D + 1) * day)
    assert CF.run(NOW + (CF.WAIT_D + 3) * day).get("id") == fid      # once more, first
    CF.run(NOW + (2 * CF.WAIT_D + 5) * day)
    after = CF.run(NOW + (2 * CF.WAIT_D + 7) * day)
    return CF, fid, after, told, {r["id"]: json.loads(r["json"]) for r in CF.ST.rows("comicidea")}


def test_a_film_over_its_own_stop_stops_holding_the_others_after_its_second_wait(road, monkeypatch):
    CF, fid, after, told, ideas = _two_waits(monkeypatch, _cf().Held("money: Rs 400 are spent or out, a picture costs Rs 20 at most; short by Rs 10"))
    assert after.get("id") not in (None, fid) and not CF._owed(), after      # a new film began
    assert ideas["idea-kettle"]["state"] == "not ready" and ideas["idea-kettle"]["kept"] == fid      # what is paid stays
    cards = [t for t in told if "given up" in t]
    assert len(cards) == 2 and "new month" in cards[1] and "finished first" not in cards[0] + cards[1], cards


def test_a_film_that_waits_for_the_months_money_is_still_finished_first(road, monkeypatch):
    CF, fid, after, told, ideas = _two_waits(monkeypatch, _cf().Waits("money: Rs 3 are left for films once what is begun keeps its money, Rs 9 are needed"))
    assert after.get("id") == fid, (after, ideas["idea-kettle"])      # taken up again, no new idea


# 7 -------------------------------------------------------------- a shut film machine begins no film: he hears it, once a month
def test_a_refused_machine_key_that_lets_no_film_begin_is_told_once_a_month(monkeypatch, setting):
    from tests.test_comicfilm import NOW
    from whatifs import comicfilm as CF, freemotion as FM, paintalive as PA
    setting("PAINTED_ON", "TRUE"); setting("COMIC_ON", "TRUE")
    monkeypatch.setattr(PA, "on", lambda: True); monkeypatch.setattr(PA, "ready", lambda: True); monkeypatch.setattr(CF, "due", lambda *a: "")
    month = ["2026-12"]; monkeypatch.setattr(FM, "month", lambda: month[0]); monkeypatch.setattr(FM, "_meter", lambda: None)
    monkeypatch.setattr(FM, "_rows", lambda: [{"ep": "F", "why": "refused", "used": 0, "month": "2026-12"}])
    cards = lambda: [r for r in CF.store().rows("Owner_Actions") if str(r.get("dedupe_key")).startswith("comic_machine|")]
    assert CF.run(NOW)["skipped"] and CF.run(NOW)["skipped"] and len(cards()) == 1 and "MODAL_TOKEN_ID" in cards()[0]["text"], cards()
    CF.store().update("Owner_Actions", "id", cards()[0]["id"], {"status": "ANSWERED"})
    CF.run(NOW); assert len(cards()) == 1      # seen: not said again this month
    month[0] = "2027-01"; CF.run(NOW); assert len(cards()) == 2
    monkeypatch.setattr(FM, "_meter", lambda: 0.0); month[0] = "2027-02"; CF.run(NOW); assert len(cards()) == 2      # the key works again


# 8 -------------------------------------------------------------- two clips are bought side by side: the first one home is kept at once
def test_a_job_killed_while_the_second_clip_is_made_keeps_the_first(tmp_path, monkeypatch):
    import os, threading
    from whatifs import paintalive as PA, sellers as SL, setfilm as SF
    from tests.test_paintalive_30dec import _clip
    home, calls, lock = threading.Event(), [], threading.Lock()
    class Killed(BaseException): pass
    def buy(kind, words, ep, path, **k):
        with lock: calls.append(path); first = len(calls) == 1
        if first: return _clip(path, w=640, h=360)
        home.wait(5); raise Killed      # the job ends while this one is still out
    monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(PA, "great_room", lambda *a, **k: True)
    os.makedirs(tmp_path / "fields"); kept = []
    jobs = [{"key": k, "kind": "", "buy": "it moves", "first": ""} for k in ("a", "b")]
    with pytest.raises(Killed): PA.great({"id": "F"}, jobs, str(tmp_path), kept=lambda got: (kept.append(dict(got)), home.set()))
    assert len(calls) == 2 and len(kept) == 1 and len(kept[0]) == 1 and os.path.isfile(list(kept[0].values())[0]), kept
