"""JOB 105 items 3 and 5 (1 Jan 2027): a shared machine month keeps a second and third piece for a film strangers watch; a film's little stories are asked again after a failure, with an end. Offline, WI_FAKE=1."""
import datetime as dt, json, os

from whatifs import core, publish as PUB, scenecut as SC
from whatifs import governor as G, paintalive as PA
from tests.test_job88_pieces import LID, NOW, _add_long, _mk
from tests.test_sceneshort_27dec import _rich_film


# ------------------------------------------------------------------ 3. a shared month: the 2nd and 3rd piece only for a film strangers watch
def _shared(monkeypatch, film_views=0, first_views=0):
    monkeypatch.setattr(PA, "by_machine", lambda: True); monkeypatch.setattr(G, "long_first", lambda: True)
    monkeypatch.setattr(PA, "spare_usd", lambda *a, **k: 1000.0)      # the machine money check alone would let it through
    monkeypatch.setattr(SC, "views", lambda ep: film_views if ep == LID else first_views)


def test_in_a_shared_month_a_second_piece_is_not_begun_for_a_film_no_stranger_watches(setting, monkeypatch):
    setting("SCENE_ON", "TRUE"); setting("SCENE_SHORTS", "3")
    pub = NOW - dt.timedelta(days=10); _add_long(pub); day3 = pub + dt.timedelta(days=3, minutes=1)
    SC._keep(LID, {"made": [{"ep": "SH1", "scene": 2, "at": core.iso(pub)}], "now": None, "no": ""}, NOW)
    _shared(monkeypatch); assert SC.room(day3) == 3
    assert SC.due(day3) == ""      # its pieces would order the machine with dollars that are another film's
    _shared(monkeypatch, film_views=SC.AGAIN_VIEWS); assert SC.due(day3) == LID      # strangers watch the film
    _shared(monkeypatch, first_views=SC.AGAIN_VIEWS); assert SC.due(day3) == LID     # or its first piece
    _shared(monkeypatch); monkeypatch.setattr(PA, "by_machine", lambda: False); assert SC.due(day3) == LID      # a month not shared: on its day, never waiting for views
    SC._keep(LID, {"made": [{"ep": "SH1", "scene": 2, "at": core.iso(pub)}, {"ep": "SH2", "scene": 4, "at": core.iso(pub)}], "now": None, "no": ""}, NOW)
    _shared(monkeypatch); assert SC.due(pub + dt.timedelta(days=5, minutes=1)) == ""      # the third the same
    SC._keep(LID, {"made": [], "now": None, "no": ""}, NOW); assert SC.due(day3) == LID      # its first piece is never held


def test_the_door_of_a_cold_film_keeps_the_same_guard(setting, monkeypatch):
    from whatifs import longcold as LC
    setting("SCENE_ON", "TRUE"); setting("SCENE_SHORTS", "3")
    pub = NOW - dt.timedelta(days=10); _add_long(pub); day1 = pub + dt.timedelta(days=1)      # before the second's own day: only the door could begin it
    SC._keep(LID, {"made": [{"ep": "SH1", "scene": 2, "at": core.iso(pub)}], "now": None, "no": ""}, NOW)
    monkeypatch.setattr(LC, "scene_for", lambda: LID)
    _shared(monkeypatch); assert SC.due(day1) == ""
    _shared(monkeypatch, film_views=SC.AGAIN_VIEWS); assert SC.due(day1) == LID


# ------------------------------------------------------------------ 5. the little stories: only a real answer is kept; a failure is asked again, MARKS_TRIES times
def test_a_refused_money_check_or_a_failed_call_is_no_answer(setting, monkeypatch):
    from whatifs import comicfilm as CF, comicwrite as CW
    setting("PIECE_MARKS_ON", "TRUE"); script, voice = _rich_film()
    monkeypatch.setattr(CF, "_had", lambda lid: 1e9)
    assert SC.marks_of(script, voice, LID) is None      # the film's stop holds: not "none stand"
    monkeypatch.setattr(CF, "_had", lambda lid: 0.0)
    monkeypatch.setattr(CW, "ask_read", lambda *a, **k: 1 / 0)
    assert SC.marks_of(script, voice, LID) is None
    setting("PIECE_MARKS_ON", "FALSE"); assert SC.marks_of(script, voice, LID) == []
    setting("PIECE_MARKS_ON", "TRUE"); script["pieces"] = [_mk(14, 20)]; assert SC.marks_of(script, voice, LID) == []      # a real answer with none that stands


def _runnable(setting, monkeypatch, tmp_path, script, voice):
    from whatifs import comicfilm as CF, publicdoor as DOOR, shorts2 as SH
    setting("SCENE_ON", "TRUE"); setting("SCENE_SHORTS", "3"); setting("PIECE_MARKS_ON", "TRUE"); setting("PIECE_LOOK_ON", "FALSE")
    _add_long(NOW - dt.timedelta(days=2))
    def back(film, src, what):
        os.makedirs(src, exist_ok=True)
        with open(os.path.join(src, f"{what}.json"), "w", encoding="utf-8") as f: json.dump(script if what == "script" else voice, f)
        return {what: True}
    monkeypatch.setattr(SC.SF, "_back", back); monkeypatch.setattr(SC.SF, "_rows", lambda one: {}); monkeypatch.setattr(SC.SF, "_store", lambda *a, **k: None)
    monkeypatch.setattr(SC.SF, "clean", lambda ep: None); monkeypatch.setattr(SC, "WORK", str(tmp_path))
    monkeypatch.setattr(PUB, "yt_status", lambda *_: "public"); monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, "")); monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, ""))
    monkeypatch.setattr(CF, "_had", lambda lid: 0.0)
    monkeypatch.setattr(SC, "draw", lambda sheet, wd, out: None); monkeypatch.setattr(SC, "_finish", lambda lid, st, p, *a: {"ok": True, "id": p["ep"], "i": p["i"]})


def test_a_film_whose_marking_failed_is_asked_again_and_at_last_left_to_the_search(setting, monkeypatch, tmp_path):
    from whatifs import comicwrite as CW
    script, voice = _rich_film(); _runnable(setting, monkeypatch, tmp_path, script, voice)
    asks, real = [], CW.ask_read
    def ask_read(purse, door, step, *a, **k):
        if step == SC.MARK_STEP:
            asks.append(step)
            if fail[0]: raise RuntimeError("the writer did not answer")
        return real(purse, door, step, *a, **k)
    monkeypatch.setattr(CW, "ask_read", ask_read); fail = [True]
    def pick(k):
        st = SC._state(LID); st["now"] = None; st["made"] = []; st["plan"] = []; SC._keep(LID, st, NOW)      # the next piece is chosen
        return SC._run(LID, NOW + dt.timedelta(minutes=k))
    assert pick(1)["ok"] and asks == [SC.MARK_STEP]
    assert "marks" not in SC._state(LID)      # not kept as "none stand": the film is marked again
    fail[0] = False; assert pick(2)["ok"] and len(asks) == 2
    assert SC._state(LID)["marks"] and all(m["by"] == "writer" for m in SC._state(LID)["marks"])
    assert pick(3)["ok"] and len(asks) == 2      # a real answer is kept: asked once
    SC._keep(LID, {"made": [], "now": None, "no": "", "plan": []}, NOW); asks.clear(); fail[0] = True
    for k in range(SC.MARKS_TRIES + 2): assert pick(10 + k)["ok"]
    assert len(asks) == SC.MARKS_TRIES and SC._state(LID)["marks"] == []      # the end: the present search cuts from here


def test_a_plan_laid_while_the_marks_failed_does_not_keep_the_film_from_being_asked_again(setting, monkeypatch, tmp_path):
    from whatifs import comicwrite as CW
    script, voice = _rich_film(); _runnable(setting, monkeypatch, tmp_path, script, voice)
    asks, real, fail = [], CW.ask_read, [True]
    def ask_read(purse, door, step, *a, **k):
        if step == SC.MARK_STEP:
            asks.append(step)
            if fail[0]: raise RuntimeError("the writer did not answer")
        return real(purse, door, step, *a, **k)
    monkeypatch.setattr(CW, "ask_read", ask_read)
    assert SC._run(LID, NOW)["ok"] and SC._state(LID)["plan"]      # the search laid the next pieces
    st = SC._state(LID); st["made"] = [dict(st["now"], at=core.iso(NOW))]; st["now"] = None; SC._keep(LID, st, NOW); fail[0] = False
    assert SC._run(LID, NOW + dt.timedelta(minutes=5))["ok"] and len(asks) == 2 and SC._state(LID)["marks"]
