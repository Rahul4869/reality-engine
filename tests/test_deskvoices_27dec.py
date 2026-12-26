"""27 Dec 2026: a long film's paper that the desk closed by hand is spoken alone, before anything is drawn, with a sum in rupees that its voices never pass; the film goes on from those voices and buys none twice."""
import json
import pytest
from whatifs import core, setfilm as SF, setplan as SPL, storyshort as ST, storyvoice as SV
from tests.test_comicfilm import NOW, road, bought_drawings, script, row, made_steps  # noqa: F401

def lay(name="kettle", **kw):
    """The desk's paper as tools/paper_rows.py writes it into tab Stories."""
    from tools import paper_rows as PR
    raw = {"title": "What If Your Kettle Flew?", "lines": [dict({k: l[k] for k in ("say", "who", "place")}, tone="calm") for l in script()["lines"]]}; raw["lines"][3]["takes"] = 2; raw.update(kw)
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

def test_what_a_lifted_line_says_is_not_printed():
    """THE PHOTO's voices (run of 26 Dec) left five scraps of its lines in a log that everybody can read."""
    src = open(SV.__file__, encoding="utf-8").read(); logs = [l for l in src.splitlines() if "log(f\"Short" in l]; assert logs and not [l for l in logs if ".text" in l]

def test_the_hero_keeps_his_voice_when_the_paper_lists_another_person_first():
    """V14's people were the driver and the clerk alone: the first of them was taken for the hero, who would have spoken with an old woman's voice."""
    from whatifs import comicfilm as CF
    q = CF.own_paper({"lines": [{"say": "one word", "who": w} for w in ("hero", "Nina", "driver", "clerk")], "people": [{"name": "driver", "voice": "Alicia"}, {"name": "clerk", "voice": "Florence"}]})
    with CF._more_voices(): got = SV.voices(CF._story(q["lines"], q["paper"]["people"]))
    assert {k: got[k] for k in ("hero", "Nina", "driver", "clerk")} == {"hero": "Lawrence", "Nina": "Elara", "driver": "Alicia", "clerk": "Florence"}
    assert CF.cast_voices(["hero", "clerk"], [{"name": "clerk", "voice": "WOMAN"}]) == {"hero": "HE", "clerk": "WOMAN"} and CF.cast_voices(["hero"], [{"name": "Tom", "voice": "MAN"}]) == {"hero": "MAN"}, "Tom, who never speaks under his own name, is the hero: the paper's voice stands"

def test_a_voice_that_is_none_of_ours_is_refused():
    from whatifs import comicfilm as CF
    with pytest.raises(ValueError, match="voice"): CF.own_paper({"lines": [{"say": "one word", "who": "clerk"}], "people": [{"name": "clerk", "voice": "Gandalf"}]})
