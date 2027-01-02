"""READ3 part B (points 4 to 9): each test is red before its mend and green after. Made-up names, offline."""
import copy, json, os, shutil

import numpy as np
import pytest

from tests.test_k30_still import quiet      # noqa: F401 - a fixture
from tests.test_lookfirst_31dec import flowing, shot      # noqa: F401 - flowing is a fixture
from tests.test_ownfilm_2jan import READS, film      # noqa: F401 - film is a fixture
from tests.test_voiceear_1jan import film as ear, named, paper      # noqa: F401 - ear is a fixture
from whatifs import comicfilm as CF, comicwrite as CW, core, decided as D, lookfirst as LF, musicmade as MM, ownfilm as OF, ownmove as OM, paintalive as PA, sellers as SL, voiceear as VE


# ------------------------------------------------------------------ 4: a bought piece of music is kept before it is heard
class Killed(BaseException):
    """The runner dies."""


@pytest.fixture
def music(monkeypatch, setting, tmp_path):
    from whatifs import governor as G, shorts2 as SH
    setting("FILM_MUSIC_MAX_USD", "5"); core.set_setting("FILM_MUSIC_MAX_USD", "5")
    kept, bought = {}, []
    monkeypatch.setattr(CF, "_keep", lambda p: kept.update(p=copy.deepcopy(p)))      # the paper as the Sheet holds it
    monkeypatch.setattr(CF, "_fits", lambda *a: True); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); monkeypatch.setattr(SH, "time_left_min", lambda: None)
    def buy(kind, words, fid, path, refs=()):
        bought.append(fid); open(path, "wb").write(b"a piece of music")
    monkeypatch.setattr(SL, "buy", buy)
    def job(n):
        wd = tmp_path / f"job{n}"; wd.mkdir(); return str(wd)
    order = {"secs": 30, "words": "ORDER", "a": 0, "b": 30, "at": 1, "spans": []}
    return job, order, kept, bought, lambda fid: {"id": fid, "music": {"n": 1, "asked": {}, "usd": 0.0, "faults": [], "pieces": []}}


def test_4_a_runner_killed_while_the_piece_is_heard_buys_no_second_one(music, monkeypatch):
    job, order, kept, bought, new = music
    def dies(*a): raise Killed()
    monkeypatch.setattr(MM, "mended", dies)
    with pytest.raises(Killed): MM._buy(new("M1"), 0, order, job(1), None, None)
    heard = []; monkeypatch.setattr(MM, "mended", lambda path, *a: heard.append(open(path, "rb").read()) or ("", []))
    p = copy.deepcopy(kept["p"]); got = MM._buy(p, 0, order, job(2), None, None)
    assert got and bought == ["M1"] and heard == [b"a piece of music"] and len(p["music"]["pieces"]) == 1


def test_4_a_listener_that_breaks_keeps_the_piece_and_buys_no_other(music, monkeypatch):
    job, order, _kept, bought, new = music
    def breaks(*a): raise ValueError("the ear is broken")
    monkeypatch.setattr(MM, "mended", breaks)
    p = new("M2"); assert MM._buy(p, 0, order, job(1), None, None) and bought == ["M2"] and len(p["music"]["pieces"]) == 1


def test_4_a_piece_bought_at_the_last_try_is_still_heard_by_the_next_job(music, monkeypatch, setting):
    job, order, _kept, bought, new = music
    setting("FILM_MUSIC_MADE_ON", "TRUE")
    wd = job(1); p = new("M3"); p["music"].update(asked={"0": MM.TRIES}, bought={"0": "music_1.mp3"}, slots=[{"a": 0, "b": 30, "at": 1}], paper={})
    open(os.path.join(wd, "music_1.mp3"), "wb").write(b"paid")
    monkeypatch.setattr(MM, "orders", lambda *a: [order]); monkeypatch.setattr(MM, "compose", lambda *a: {}); monkeypatch.setattr(MM, "mended", lambda *a: ("", [])); monkeypatch.setattr(MM, "lay", lambda *a: np.zeros(8))
    got = MM.ready(p, {"paper": {}}, {"seconds": 30.0, "clock": {}}, wd)
    assert bought == [] and got and len(got) == 1


# ------------------------------------------------------------------ 5: the third call goes to another maker, or nowhere
def test_5_the_listeners_third_call_is_of_another_maker(monkeypatch):
    from whatifs import models as M
    asked = []
    def ask(role, prompt, **k):
        asked.append(role); return {"x": 1}
    def read(d): raise ValueError("no verdict in it")
    with pytest.raises(CW.Held): CW.ask_read(CW.Purse("F1", spent=lambda ep: 0.0, keep=0, stop=1e9), ask, "telling_reader", "s", "P", read)
    who = lambda r: M.chain_for(CW.DOOR.get(r, r))[0][0]
    assert len(asked) == 3 and who(asked[-1]) != who(asked[0]), asked


# ------------------------------------------------------------------ 6: the narrator's ear stays inside its cell
def test_6_every_second_take_and_the_comparison_of_all_fit_the_ears_money(ear, setting, monkeypatch):
    spent, real_hear, real_mend, real_better = [], VE.hearing_inr, VE.mend, VE.better
    def mend(p, lines, units, wd, anew, people=(), ask=None, reader=None):
        def again(ls, tone, folder):
            spent.append(("take", CF.letters_inr([lines[i] for i in ls], people))); return anew(ls, tone, folder)
        return real_mend(p, lines, units, wd, again, people, ask, reader)
    seen = []
    def better(pairs, rate, *a, **k):
        seen.append((len(pairs[0][1]) / rate, len(pairs[0][3])))
        spent.append(("pairs", real_hear(sum(len(o) + len(n) for _n, o, n, _t, _f in pairs) / rate + 3.0 * len(pairs), sum(len(t) for _n, _o, _w, t, _f in pairs), VE.THINK2 + VE.ANSWER2))); return real_better(pairs, rate, *a, **k)
    first = []
    def hearing(*a, **k):
        x = real_hear(*a, **k); first.append(x) if not first else None; return x
    monkeypatch.setattr(VE, "mend", mend); monkeypatch.setattr(VE, "better", better); monkeypatch.setattr(VE, "hearing_inr", hearing)
    three = {"passages": [named(n=n, fault="word", words=w, should="")["passages"][0] for n, w in ((1, "bridge"), (2, "Stop"), (3, "brother"))], "doubts": []}
    setting("STRANGER_AUDIO_TOK_S", "2000")      # so that the seconds the ear hears are money one can see
    setting("VOICE_EAR_MAX_INR", "1000"); ear(paper("R3A"), three)
    takes = [x for k, x in spent if k == "take"]; assert len(takes) == 3
    secs, letters = seen[0]      # what the old reserve held for the comparison: the first passage three times over
    top = round(first[0] + sum(takes) + real_hear(3 * secs + 1.0, letters, VE.THINK2 + VE.ANSWER2) + 0.5, 2); spent.clear(); first.clear()
    setting("VOICE_EAR_MAX_INR", str(top)); ear(paper("R3B"), three)
    total = first[0] + sum(x for _k, x in spent)
    assert [k for k, _x in spent].count("take") >= 1 and total <= top + 0.005, (total, top, spent)


# ------------------------------------------------------------------ 7: a law of the bought movement is not asked of our own
def _five_films():
    for k in range(5):
        core.store().append("Specials", [{"id": f"SC{k}", "kind": "setfilm", "format": "comic", "ts": core.iso(), "status": "POSTED", "sec": 300}])
        core.store().append("Stories", [{"ts": core.iso(), "kind": "comicrec", "id": f"SC{k}", "json": "{}"}])


@pytest.mark.parametrize("cell", ["SMOOTH_CLIPS_ON", "WAY_OUT_ON"])
def test_7_films_of_our_own_movement_are_not_asked_for_marks_of_the_bought_one(setting, cell):
    setting("MOVERS", "own"); setting("OWN_MOVE_ON", "TRUE"); _five_films()
    for c in ("PAINTED_ON", "PAINT_FLOW_ON", "PAINT_ALIVE_ON"): setting(c, "TRUE")
    assert D.answers(core.now_utc())[cell] != D.IN_NAME_ONLY
    setting("MOVERS", "modal")
    assert D.answers(core.now_utc())[cell] == D.IN_NAME_ONLY      # where the bought movement runs, it is still asked


# ------------------------------------------------------------------ 8: where the heads stand comes home with the clip
HEADS = [[0.0, [[.4, .3, .6, .6]]], [1.0, [[.4, .3, .6, .6]]]]


def _drawing_with_faces(desk):
    import cv2
    def draw(d, names):
        for n in names:
            desk.drawn.append(n); open(os.path.join(d, n + ".mp4"), "wb").write(b"clip"); cv2.imwrite(os.path.join(d, n + ".jpg"), np.zeros((20, 160, 3), np.uint8)); yield n, {"marks": [], "faces": HEADS}
    def start():
        desk.starts += 1; names = json.loads(desk.store.rows["own_ask"]["json"])["names"]
        OM._kept({"id": "LOOKT"}, desk.wd, draw(os.path.join(desk.wd, "own"), [n for n in names if n not in desk.store.rows])); return True
    return {**desk.how, "draw": draw, "start": start}


def test_8_the_faces_of_our_own_clips_reach_the_film_and_not_the_cell_of_its_row(film):
    p, s, wd, desk = film(3); desk.reader = READS
    assert OF.step(p, s, None, wd, **_drawing_with_faces(desk))
    assert all(v["faces"] == HEADS for v in s["painted"]["alive"]["views"].values())
    assert all(x["layers"][0]["film"]["faces"] == HEADS for x in PA.bared(s["painted"]["plans"]) if x["layers"][0].get("film"))
    row = desk.store.rows["alive"]["json"]; assert '"faces"' not in row and OF.FACES      # a long film's faces would not fit into one cell
    for c in s["painted"].pop("alive")["views"].values(): os.remove(os.path.join(wd, c["pic"]))      # another machine: the film's list is read from its row, the files from its archive
    os.remove(os.path.join(wd, OF.FACES)); s["painted"]["plans"] = PA.bared(s["painted"]["plans"])
    OF.step(p, s, None, wd, **_drawing_with_faces(desk))
    assert len(desk.drawn) == 3 and all(x["layers"][0]["film"]["faces"] == HEADS for x in PA.bared(s["painted"]["plans"]) if x["layers"][0].get("film"))


# ------------------------------------------------------------------ 9: paid looks are kept, split scenes known, broken clips drawn here
def test_9a_the_look_at_the_paintings_is_kept_before_the_film_waits(film):
    p, s, wd, desk = film(); desk.machines = [3, 0, 0]; desk.reader = READS
    with pytest.raises(CF.Waits): OF.step(p, s, None, wd, **desk.how)
    assert "looked" in desk.store.rows
    os.remove(os.path.join(wd, LF.FILE)); desk.store.back(p, wd, "looked")
    assert sum(k.startswith("own|") for k in LF._known(wd)) == 8


def test_9b_a_wide_painting_split_for_the_phone_is_not_looked_at_again_after_a_stop(film, monkeypatch):
    import cv2
    from whatifs import paintcut as PC
    p, s, wd, desk = film(6); monkeypatch.setattr(LF, "_shown", lambda f: b"x")
    L = s["painted"]["plans"][2]["layers"][0]; cv2.imwrite(os.path.join(wd, L["pic"]), np.full((180, 320, 3), 90, np.uint8)); s["painted"]["shots"][2]["hits"] = []
    head = lambda who, x: {"who": who, "at": [x, .4], "r": .05, "mouth": None}
    desk.reader = lambda prompt, pics: {"items": [{"ok": True, "heads": [head("Nora", .2), head("Theo", .8)], "recipe": "stare", "second": "quiet_talk"}]}
    ups = PA.upright(PC.upright(s["painted"]["plans"], s["painted"]["shots"], s["painted"].get("fields") or {}, 2, 3, folder=wd), s)
    script = {**s, "painted": {**s["painted"], "plans": [[x] for x in ups]}}; desk.store.rows.clear(); one = {"id": "LOOKT"}
    real = OM.make
    def make(jobs, p_, wd_, **k):
        real(jobs, p_, wd_, **{**k, "here": False}); raise Killed()      # handed over, and the job dies while it waits
    monkeypatch.setattr(OM, "make", make)
    with pytest.raises(Killed): OF.order(one, script, wd, up=True, films=s["painted"]["plans"], **desk.how)
    asked = sum(q[0] == LF.OWN_SYSTEM for q in desk.questions); drawn = len(desk.drawn); assert asked == 1
    os.remove(os.path.join(wd, LF.FILE)); monkeypatch.setattr(OM, "make", real)      # the next job, on another machine
    OF.order(one, script, wd, up=True, films=s["painted"]["plans"], **desk.how)
    assert sum(q[0] == LF.OWN_SYSTEM for q in desk.questions) == asked and len(desk.drawn) == drawn


def test_9c_what_the_look_over_the_film_calls_broken_is_drawn_here_and_at_once(film):
    p, s, wd, desk = film(13); desk.reader = READS; desk.glance = lambda: {"broken": [{"row": 2, "why": "a face is torn"}]}
    assert OF.step(p, s, None, wd, **desk.how)
    assert desk.starts == 1 and len(desk.drawn) == 14 and len(s["painted"]["alive"]["views"]) == 13      # no second start of the machines


def test_9c_a_broken_clip_that_could_not_be_drawn_is_not_laid_as_good_and_comes_back_plain(film):
    p, s, wd, desk = film(13); desk.reader = READS; desk.glance = lambda: {"broken": [{"row": 2, "why": "a face is torn"}]}
    real = desk.how["draw"]
    def no_second_drawing(d, names):
        return iter(()) if len(desk.drawn) >= 13 else real(d, names)      # no time is left in this job
    with pytest.raises(CF.Waits, match="1 of its 13"): OF.step(p, s, None, wd, **{**desk.how, "draw": no_second_drawing})
    assert p["own_glanced"] and len(p["own_plain"]) == 1
    assert OF.step(p, s, None, wd, **desk.how) and len(s["painted"]["alive"]["views"]) == 13 and len(desk.drawn) == 14 and not p.get("own_plain")
