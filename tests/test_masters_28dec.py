"""The craft masters of a painted film (28 Dec 2026): their guides copied whole, learned lines, the three checked calls, their money at full and half, and the film's way on when they fail."""
import json, os, tempfile

import pytest

from tests.test_paintfilm_28dec import road, FakePaintAsk, lines9, script_of, seed, _unit_v


GUIDES = ("ACTING", "LIGHT", "CAMERA", "MOTION", "SOUND", "VOICE")


def _src(name):
    from whatifs import masters as MA
    with open(os.path.join(MA.DATA, name + ".md"), encoding="utf-8") as f:
        return f.read()


def test_every_guide_is_there_in_ascii_and_short():
    for name in GUIDES:
        text = _src(name)
        assert text.strip() and text.isascii() and len(text) < 2000, (name, len(text))


def test_book_has_the_guide_and_the_three_newest_learned_lines(monkeypatch):
    from whatifs import core, masters as MA
    rows = [
        {"ts": "2026-12-20T00:00:00Z", "lesson": "the face was flat", "evidence": "e1", "applies_to": "acting"},
        {"ts": "2026-12-28T00:00:00Z", "lesson": "the eyes did not move", "evidence": "e2", "applies_to": "acting"},
        {"ts": "2026-12-25T00:00:00Z", "lesson": "the smile came late", "evidence": "e3", "applies_to": "drawer"},
        {"ts": "2026-12-27T00:00:00Z", "lesson": "the sky was grey", "evidence": "e4", "applies_to": "light"},
    ]
    monkeypatch.setattr(core, "store", lambda: type("S", (), {"rows": lambda self, tab: rows if tab == "Lessons" else []})())
    assert MA.learned("acting") == ["the eyes did not move", "the smile came late", "the face was flat"]
    assert MA.learned("light") == ["the sky was grey"]
    book = MA.book("ACTING")
    assert _src("ACTING").strip() in book and "LEARNED FROM OUR OWN FILMS" in book and "the eyes did not move" in book
    assert MA.book("SOUND").strip() == _src("SOUND").strip()


def test_the_guides_and_master_notes_stand_in_the_sheets_and_shots_orders(setting):
    from whatifs import masters as MA, paintplan as PP
    setting("MASTERS_ON", "TRUE")
    notes = {"acting": {"lines": [{"line": 1, "feel": "cold anger", "whose": "Ana", "eyes": "at gate", "mouth": "thin", "body": "still"}]},
             "light": [{"scene": 1, "main": "warm from gate", "against": "blue", "sky": "dark clouds", "changes_at_line": 1, "changes_to": "white flash"}]}
    for sys in (PP.sheets_system(notes), PP.shots_system([], notes)):
        assert "cold anger" in sys and "dark clouds" in sys
    assert "cold anger" not in PP.sheets_system()
    order = PP.shots_system([], notes)
    at = [order.index(w) for w in ("STEP: THE PAINTED SHOTS", _src("CAMERA").strip(), _src("MOTION").strip(), "Every shot carries feel", PP.menu(), "THE SHEETS")]
    assert at == sorted(at), at      # the task, the crafts, feel and whose, the menu
    assert _src("CAMERA").strip() not in PP.sheets_system(notes) and _src("MOTION").strip() not in PP.sheets_system(notes)


def test_a_shot_takes_feel_and_whose_from_the_acting_master_and_keeps_its_own_without_one(setting):
    from whatifs import paintplan as PP
    setting("MASTERS_ON", "TRUE")
    notes = {"acting": {"lines": [{"line": 1, "feel": "rage", "whose": "Ana"}, {"line": 2, "feel": "", "whose": "Bo"}]}}
    got = PP._from_acting([{"n": 1, "feel": "awe", "whose": "x"}, {"n": 2, "feel": "awe", "whose": "x"}], notes)
    assert [(s["feel"], s["whose"]) for s in got] == [("rage", "Ana"), ("awe", "x")]


def test_one_real_lesson_of_each_craft_reaches_that_crafts_guide_and_the_shots_order_tells_it_once(setting, monkeypatch):
    from whatifs import core, masters as MA, paintplan as PP
    rows = [{"ts": "2026-12-28T0%d:00:00Z" % i, "lesson": w, "evidence": "SC1", "applies_to": "comic"} for i, w in enumerate(
        ("misfit: is the face smiling should be in fear", "misfit: is a sunny sky should be a storm cloud", "misfit: is a hit before it lands should hear it on the landing"))]
    setting("FITS_ON", "TRUE"); setting("MASTERS_ON", "TRUE")
    real = core.store()
    monkeypatch.setattr(real, "rows", (lambda was: lambda tab, *a, **k: rows if tab == "Lessons" else was(tab, *a, **k))(real.rows))
    assert [MA.learned(c) for c in ("acting", "light", "sound")] == [[rows[0]["lesson"]], [rows[1]["lesson"]], [rows[2]["lesson"]]]
    assert PP._misfit_note() == ""
    setting("MASTERS_ON", "FALSE")
    assert "MISFITS TO AVOID" in PP._misfit_note()


def test_acting_and_light_are_checked_and_their_faults_are_named_in_one_second_try():
    from whatifs import masters as MA, comicwrite as CW
    paper = [{"n": 1, "who": "Ana", "say": "Go.", "place": "yard", "seen": "Ana turns at the gate"},
             {"n": 2, "who": "", "say": "The yard is empty.", "place": "yard", "seen": ""}]
    seen = []

    class Ask:
        def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step=""):
            seen.append((step, prompt, system))
            if step == "master_acting":
                if len(seen) == 1:
                    return json.dumps({"lines": [{"line": 99, "feel": "x", "whose": "x", "eyes": "", "mouth": "", "body": ""}]})
                return json.dumps({"lines": [{"line": 1, "feel": "Rage", "whose": "Ana", "eyes": "at the gate that will not open again", "mouth": "thin", "body": "still"}]})
            if step == "master_light":
                return json.dumps({"scenes": [{"scene": 1, "main": "warm from gate", "against": "blue", "sky": "dark", "changes_at_line": 2, "changes_to": "flash"}]})
            raise AssertionError(step)
    ask = Ask()
    purse = CW.Purse("EPMASTER1", spent=lambda ep: 0, keep=0, stop=100000)
    act = MA.acting(paper, purse, ask)
    assert act["lines"][0]["feel"] == "rage" and act["lines"][0]["eyes"] == "at the gate that will not"
    assert seen[0][0] == "master_acting" and _src("ACTING").strip() in seen[0][2]
    assert "answers 0 of 1 seen lines" in seen[1][1]
    lig = MA.light({"scenes": [{"scene": 1, "place": "yard", "hour": "dusk", "what": "Ana waits"}]}, purse=purse, ask=ask)
    assert lig[0]["sky"] == "dark" and seen[-1][0] == "master_light" and _src("LIGHT").strip() in seen[-1][2]


def test_sound_keeps_only_known_names_times_inside_the_shot_and_a_known_silence():
    from whatifs import masters as MA, comicwrite as CW
    paper = [{"n": 1, "who": "Ana", "say": "Go.", "place": "yard", "seen": "Ana"},
             {"n": 2, "who": "", "say": "SILENCE [wait, 2]", "place": "yard", "seen": ""}]
    shots = [{"n": 1, "secs": 3.0, "layers": [{"place": "yard"}], "words": "Ana", "hits": [{"t": 0.1, "what": "thud"}]},
             {"n": 2, "secs": 2.0, "layers": [{"place": "yard"}], "words": "", "hits": [], "lines": [2]}]
    names = MA._sound_names()
    good = names[0]

    class Ask:
        def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step=""):
            assert step == "master_sound" and _src("SOUND").strip() in system and good in system
            return json.dumps({"shots": [
                {"n": 1, "hits": [{"t": 0.2, "what": good}, {"t": 99, "what": good}, {"t": 0.3, "what": "not a sound"}, {"t": 0.4, "what": good}, {"t": 0.5, "what": good}, {"t": 0.6, "what": good}]},
                {"n": 2, "hits": []}]})
    purse = CW.Purse("EPMASTER2", spent=lambda ep: 0, keep=0, stop=100000)
    out = MA.sound(shots, purse, Ask(), paper)
    assert len(out[0]["hits"]) == 3 and all(0 <= h["t"] <= 3.0 for h in out[0]["hits"])
    assert out[1]["hits"] == []
    kept = [{"t": 0.1, "what": good}]
    faulty = [{"n": 1, "secs": 2.0, "layers": [{"place": "yard"}], "hits": kept},                                    # its hits are missing from the answer
              {"n": 2, "secs": 2.0, "layers": [{"place": "yard"}], "hits": kept},                                    # none of them is valid
              {"n": 3, "secs": 2.0, "layers": [{"place": "yard"}, {"piece": "crash"}], "hits": kept},                # an empty list on a deed
              {"n": 4, "secs": 2.0, "layers": [{"place": "yard"}], "hits": kept}]                                    # an honest empty list

    class Faulty:
        def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step=""):
            return json.dumps({"shots": [{"n": 1}, {"n": 2, "hits": [{"t": 0.2, "what": "not a sound"}]}, {"n": 3, "hits": []}, {"n": 4, "hits": []}]})
    assert [x["hits"] for x in MA.sound(faulty, purse, Faulty())] == [kept, kept, kept, []]


def test_a_master_with_no_money_or_no_answer_is_left_out_without_holding_and_no_paid_call():
    from whatifs import masters as MA, comicwrite as CW
    paper = [{"n": 1, "who": "Ana", "say": "Go.", "place": "yard", "seen": "Ana"}]

    class Asked:
        def __init__(self): self.n = 0
        def __call__(self, *a, **k):
            self.n += 1
            raise RuntimeError("provider down")
    ask = Asked()
    short = CW.Purse("EPMASTER3", spent=lambda ep: 0, keep=0, stop=0)
    assert MA.acting(paper, short, ask) is None and ask.n == 0
    room = CW.Purse("EPMASTER4", spent=lambda ep: 0, keep=0, stop=100000)
    assert MA.acting(paper, room, ask) is None and ask.n == 2


def test_the_three_masters_cost_twenty_at_full_and_ten_at_half_and_stand_in_the_long_films_paid_list(setting):
    from whatifs import comicwrite as CW, costguard as CG
    assert CW.STEP_INR["master_acting"] == 6 and CW.STEP_INR["master_light"] == 6 and CW.STEP_INR["master_sound"] == 8
    assert sum(CW.inr(CW.STEP_INR[k]) for k in CW.MASTER_STEPS) == 20
    setting("MASTERS_ON", "TRUE"); setting("PAINTED_ON", "TRUE")
    lines = {x["key"]: x for x in CG.paid_steps("long")}
    got = [lines[f"writing_{k}"] for k in CW.MASTER_STEPS]
    assert sum(x["usual_inr"] for x in got) == 20
    assert sum(x["ahead_usual_inr"] for x in got) == 10 <= 14
    assert all(x["stage"] == "ai_writing" for x in got)


def test_the_masters_run_in_the_painted_road_and_the_film_still_reaches_its_plans(road, setting, monkeypatch):
    from whatifs import comicwrite as CW, paintfilm as PF
    setting("MASTERS_ON", "TRUE")
    base = road.ask
    seen = {"systems": {}, "calls": []}

    class Ask:
        def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step=""):
            seen["calls"].append(step)
            if step.startswith("master_"):
                seen["systems"][step] = system
                if step == "master_acting":
                    rows = json.loads(prompt)["lines"]
                    return json.dumps({"lines": [{"line": r["line"], "feel": "held", "whose": r.get("who") or "none", "eyes": "still", "mouth": "set", "body": "still"} for r in rows]})
                if step == "master_light":
                    sc = json.loads(prompt)["scenes"]
                    return json.dumps({"scenes": [{"scene": r["scene"], "main": "warm from gate", "against": "blue", "sky": "clear", "changes_at_line": 1, "changes_to": "brighter"} for r in sc]})
                if step == "master_sound":
                    rows = json.loads(prompt)["shots"]
                    return json.dumps({"shots": [{"n": r["n"], "hits": []} for r in rows]})
            return base(role, prompt, system=system, max_tokens=max_tokens, episode=episode, step=step)
    ask = Ask()
    monkeypatch.setattr(CW, "_door", ask)
    script = script_of(lines9())
    wd = os.path.join(road.wd, "masters")
    p = seed("SCPFMASTERS", wd, script)
    v = _unit_v(script["lines"])
    got = PF.prepare(p, script, v, wd)
    assert got is script and seen["calls"][:2] == ["master_acting", "master_light"] and seen["calls"].index("master_sound") > seen["calls"].index("paint_shots")
    assert _src("ACTING").strip() in seen["systems"]["master_acting"] and _src("LIGHT").strip() in seen["systems"]["master_light"] and _src("SOUND").strip() in seen["systems"]["master_sound"]
    masters = script["painted"]["masters"]
    assert masters["acting_done"] and masters["light_done"] and masters["sound_done"] and masters["acting"] and masters["light"]
    from whatifs import masters as MA
    assert all(not s.get("hits") or MA._deed_shot(s) for s in script["painted"]["shots"])      # an empty list empties a shot, never a deed
    assert sorted(ln for s in script["painted"]["shots"] for ln in s["lines"]) == list(range(1, 10))
    assert len(script["painted"]["plans"]) == len(script["painted"]["shots"])


def test_the_masters_wait_in_one_order_and_are_not_asked_twice_for_room(setting, monkeypatch, tmp_path):
    from whatifs import comicfilm as CF, comicwrite as CW, models as M, paintfilm as PF
    script = {"painted": {"masters": {}}}; cache = script["painted"]["masters"]
    room, seen = [], []
    monkeypatch.setattr(CF, "_master_room", lambda p, step, sec: room.append(step) or True)
    monkeypatch.setattr(CF, "_masters_wait", lambda p: True)
    monkeypatch.setattr(CF, "_back_in", lambda p: None)
    monkeypatch.setattr(PF, "_dump", lambda *a: None)

    def out(craft):
        seen.append((craft, CW.LATER["urgent"]))
        raise M.BatchLater("out")
    with pytest.raises(M.BatchLater):
        PF._ask_masters({"id": "SCWAIT"}, script, {"seconds": 500.0}, str(tmp_path), ("acting", "light"), out)
    assert seen == [("acting", False), ("light", False)]      # two asks, one waiting batch, neither urgent
    assert cache["acting_ordered"] and cache["light_ordered"] and not cache.get("acting_done")
    PF._ask_masters({"id": "SCWAIT"}, script, {"seconds": 500.0}, str(tmp_path), ("acting", "light"), lambda craft: {craft: 1})
    assert room == ["master_acting", "master_light"]      # an order that is out keeps its room
    assert cache["acting"] == {"acting": 1} and cache["light_done"]


def test_a_film_that_cannot_wait_asks_its_masters_direct_and_the_third_loud_cover_is_kept_only_after_the_check(setting, monkeypatch):
    from whatifs import comicfilm as CF
    setting("LOUD_COVER_ON", "TRUE")
    assert CF._masters_wait({"id": "X"}) is False
    p = {"id": "X", "flags": {}, "seconds": 500.0}
    before = CF.rest_inr(p, "check")
    p["verdict"] = ["pass", {}]
    assert CF.rest_inr(p, "check") > before


def test_the_painters_sheets_are_ordered_at_half_price_when_the_film_may_wait_and_asked_direct_when_not(setting, monkeypatch):
    from whatifs import comicwrite as CW, models as M, paintplan as PP
    setting("PAINTED_ON", "TRUE"); setting("STORY_HALF_PRICE_ON", "TRUE"); setting("BATCH_ON", "TRUE")
    paper = [{"n": 1, "who": "Ana", "say": "Go.", "place": "yard", "seen": "Ana turns at the gate"}]
    orders, direct = [], []

    def ask_batch(role, system, prompt, later=False, group=None, **k):
        orders.append((later, k["episode"]))
        raise M.BatchLater("out")
    monkeypatch.setattr(M, "ask_batch", ask_batch)
    ask = lambda *a, **k: direct.append(1) or "{}"
    purse = CW.Purse("SHEETS1", spent=lambda ep: 0, keep=0, stop=450)
    with pytest.raises(M.BatchLater):
        with CW.half_price("SHEETS1"):
            PP.sheets(paper, purse, ask, book=CW.Book("SHEETS1"))
    assert orders == [(True, "SHEETS1")] and not direct
    with CW.half_price("SHEETS2", urgent=True):
        try: PP.sheets(paper, CW.Purse("SHEETS2", spent=lambda ep: 0, keep=0, stop=450), ask, book=CW.Book("SHEETS2"))
        except CW.Held: pass
    assert len(orders) == 1 and direct
