"""27 Dec 2026: a long film's paper that the desk closed by hand is spoken alone, before anything is drawn, with a sum in rupees that its voices never pass; the film goes on from those voices and buys none twice."""
import datetime as dt, json, os
import pytest
from whatifs import core, setfilm as SF, setplan as SPL, storyshort as ST, storyvoice as SV
from tests.test_comicfilm import NOW, road, bought_drawings, script, row, made_steps  # noqa: F401

def lay(name="kettle", **kw):
    """The desk's paper as tools/paper_rows.py writes it into tab Stories."""
    from tools import paper_rows as PR
    raw = {"title": "The Kettle That Flew", "lines": [dict({k: l[k] for k in ("say", "who", "place")}, tone="calm") for l in script()["lines"]]}; raw["lines"][3]["takes"] = 2; raw.update(kw)
    st = core.store(); [st.append("Stories", [dict(r, ts=core.iso(NOW))]) for r in PR.paper_rows("comicown", name, json.dumps(raw))]; return raw

@pytest.fixture
def desk(road, setting):
    setting("COMIC_ON", "FALSE"); setting("PAUSED", "TRUE"); setting("LONG_ALONE", "comic kettle voices 84"); return road

def paper(name="kettle"): return next((json.loads(r["json"]) for r in ST.rows("comicfilm") if json.loads(r["json"]).get("desk") == name), None)

def test_only_its_voices_are_bought_and_kept(desk):
    lay(); assert SPL.alone() is None
    r = SF.run(NOW, by_hand=True); assert r["ok"] and r["did"] == "voices", r
    assert {c[0] for c in desk.calls} == {"voice"} and sum(c[1] for c in desk.calls) == 11 and not desk.bought and not desk.up and not desk.drawn      # ten lines, and one of them once more
    p = paper(); assert p["step"] == "spoken" and {"voice", "takes", "script"} <= made_steps(p["id"])
    n = len(desk.calls); again = SF.run(NOW, by_hand=True); assert again.get("skipped") and len(desk.calls) == n      # started twice: nothing is paid twice

def test_a_spoken_paper_stops_no_film_of_the_pipeline(desk, setting):
    from whatifs import comicfilm as CF
    lay(); SF.run(NOW, by_hand=True); assert CF.current() is None and CF.begun(NOW) == 0
    setting("COMIC_ON", "TRUE"); setting("PAUSED", "FALSE"); setting("LONG_ALONE", ""); r = SF.run(NOW); assert r["ok"] and r["id"] != paper()["id"] and row(r["id"])["title"] == "The Kettle That Flew"

def test_the_sum_holds_before_each_piece(desk, setting, monkeypatch):
    """What is spent + this piece at its most (each line once more alone) + the rest once: over the sum, nothing more goes out; what was spoken is kept and no card is sent."""
    from whatifs import comicfilm as CF, notify as NT
    lay(); told = []; monkeypatch.setattr(NT, "send", lambda *a, **k: told.append(a)); monkeypatch.setattr(CF, "letters_inr", lambda lines, people=(): 2.0 * len(lines))
    setting("LONG_ALONE", "comic kettle voices 25"); r = SF.run(NOW, by_hand=True); assert not r["ok"] and not desk.calls and "25" in r["why"]      # 11 lines are 22, the first piece may be asked twice
    setting("LONG_ALONE", "comic kettle voices 35"); r = SF.run(NOW, by_hand=True); assert not r["ok"] and 0 < len(desk.calls) < 5, (r, desk.calls)      # the books say more than was reckoned (Rs 11.7 a piece here): it stops between two pieces
    n = len(desk.calls); setting("LONG_ALONE", "comic kettle voices 200"); r = SF.run(NOW, by_hand=True); assert r["ok"] and sum(c[1] for c in desk.calls) == 11 and len(desk.calls) > n and not told

def test_a_value_that_is_not_understood_starts_nothing(desk, setting):
    lay()
    for cell in ("comic voices 84", "comic kettle voices", "comic kettle voices 0", "comic kettle voices 84 look 3", "comic spoon voices 84"):
        setting("LONG_ALONE", cell); r = SF.run(NOW, by_hand=True); assert r.get("skipped") and not desk.calls, cell

@pytest.mark.parametrize("bad", [dict(say="[calmly] the kettle"), dict(tone="grand"), dict(say=""), dict(who=3)])
def test_a_paper_with_a_fault_buys_nothing_and_its_words_reach_no_log(desk, bad, capsys):
    raw = lay(); lines = [dict(l) for l in raw["lines"]]; lines[4].update(bad); [core.store().update("Stories", "id", "kettle", {"kind": "gone"})]; lay(lines=lines)
    r = SF.run(NOW, by_hand=True); out = capsys.readouterr().out; assert r.get("skipped") and not desk.calls and "line 5" in out and "the man puts" not in out

def test_words_changed_after_they_were_spoken_are_refused(desk):
    raw = lay(); SF.run(NOW, by_hand=True); n = len(desk.calls); lines = [dict(l) for l in raw["lines"]]; lines[0]["say"] = "another word"
    core.store().update("Stories", "id", "kettle", {"kind": "gone"}); lay(lines=lines); r = SF.run(NOW, by_hand=True); assert r.get("skipped") and len(desk.calls) == n

def test_the_film_goes_on_from_its_voices_and_pays_none_again(desk, setting):
    lay(); SF.run(NOW, by_hand=True); fid = paper()["id"]; n = sum(c[0] == "voice" for c in desk.calls)
    setting("LONG_ALONE", "comic kettle"); r = SF.run(NOW, by_hand=True); assert r.get("skipped") and not desk.bought      # its paper has no shots yet
    core.store().update("Stories", "id", "kettle", {"kind": "gone"}); s = script(); s["lines"] = [dict(l, tone="calm") for l in s["lines"]]; lay(**{k: s[k] for k in ("lines", "rows", "chapters", "paper")})
    r = SF.run(NOW, by_hand=True); assert r["ok"] and r["id"] == fid and sum(c[0] == "voice" for c in desk.calls) == n and [u[0] for u in desk.up] == ["private"] and ("script",) not in {c[:1] for c in desk.calls}

def test_a_film_of_the_desk_is_never_made_public_by_a_later_job(desk, setting, monkeypatch):
    from whatifs import comicfilm as CF
    lay(); SF.run(NOW, by_hand=True); core.store().update("Stories", "id", "kettle", {"kind": "gone"}); s = script(); s["lines"] = [dict(l, tone="calm") for l in s["lines"]]; lay(**{k: s[k] for k in ("lines", "rows", "chapters", "paper")})
    setting("LONG_ALONE", "comic kettle"); real = CF.scenes; monkeypatch.setattr(CF, "scenes", lambda *a, **k: (_ for _ in ()).throw(CF.Waits("the job's time is used: goes on from here"))); SF.run(NOW, by_hand=True); assert CF.current()["id"] == paper()["id"]
    monkeypatch.setattr(CF, "scenes", real); setting("LONG_ALONE", ""); setting("PAUSED", "FALSE"); setting("COMIC_ON", "TRUE"); r = SF.run(NOW + dt.timedelta(hours=9)); assert r["id"] == paper()["id"] and [u[0] for u in desk.up] == ["private"]

def test_what_a_lifted_line_says_is_not_printed():
    """THE PHOTO's voices (run of 26 Dec) left five scraps of its lines in a log that everybody can read."""
    src = open(SV.__file__, encoding="utf-8").read(); logs = [l for l in src.splitlines() if "log(f\"Short" in l]; assert logs and not [l for l in logs if ".text" in l]
