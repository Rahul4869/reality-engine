"""THE NEXT PAPER (1 Jan 2027, whatifs/nextpaper.py): which waiting story is filmed next, what our own viewers taught in a told story, the teller's own voice, one narrator for one film. Every story here is invented."""
import json, os
import pytest
from whatifs import comicfilm as CF, comicwrite as CW, eleven as EL, governor as G, looks as LK, models as M, nextpaper as NP, setfilm as SF, setplan as SPL, storyshort as ST, telling as TL
from whatifs.core import store
from tests.test_papermend_1jan import NOW, desk, film, kept, lay, told, told_script      # noqa: F401  (the baker and the goose)


def paper(fid, ts="2026-12-30T00:00:00Z", idea="", **d):
    store().append(ST.TAB, [{"ts": ts, "kind": CF.PAPER, "id": fid, "title": fid, "json": SPL._js({"id": fid, "idea": idea or "i" + fid, "title": fid, "step": "ready", "jobs": 0, "rounds": 0, "told_by": TL.mark(), "plan": {}, **d})}])
def idea(iid, **d): store().append(ST.TAB, [{"ts": "2026-12-01T00:00:00Z", "kind": CF.IDEA, "id": iid, "json": SPL._js({"title": iid, "state": "taken", **d})}])
def line(): return [d["id"] for d in CF._ready()]


# ------------------------------------------------------------------ which story is next
def test_the_better_heard_story_is_filmed_first():
    for fid, day, n in (("A", 1, 9), ("B", 2, 5), ("C", 3, 7)): paper(fid, f"2026-12-2{day}T00:00:00Z", listener=n)
    paper("D", "2026-12-31T12:00:00Z"); assert line() == ["A", "C", "B", "D"]      # no score = middle: beside the 5, by age


@pytest.mark.parametrize("wrong", [True, 11, -1, "9", 8.5, None])
def test_a_score_that_is_no_score_counts_as_middle(wrong): assert NP.score({"listener": wrong}) == NP.score({}) == 5


def test_the_desk_goes_first_and_an_old_paper_moves_up():
    now = NOW.isoformat(); idea("g2", told="Once."); idea("g1", told="Twice."); old = (NOW.replace(year=2026, month=11, day=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    paper("best", listener=10); paper("old", old, listener=1); paper("one", idea="g1", listener=2); paper("two", idea="g2"); paper("put", first=True, listener=0)
    rows, ideas = CF.papers(), [(r, CF._js(r)) for r in ST.rows(CF.IDEA)]; assert [d["id"] for d in NP.order(rows, ideas, NOW)] == ["put", "two", "one", "old", "best"], now


def test_no_two_films_of_one_world_in_a_row_while_another_is_ready():
    store().append(ST.TAB, [{"ts": "2026-12-20T00:00:00Z", "kind": CF.PAPER, "id": "F", "short_id": "made", "json": SPL._js({"id": "F", "step": "done", "begun": "2026-12-20T00:00:00Z", "plan": {"world": "sea"}})}])
    paper("A", listener=9, plan={"world": "Sea"}); assert line() == ["A"]
    paper("B", listener=6, plan={"world": "moon"}); assert line() == ["B", "A"]


def test_mondays_choice_gets_this_order_and_without_it_this_order_stands(monkeypatch):
    import sys, types, whatifs
    paper("A", "2026-12-20T00:00:00Z", listener=3); paper("B", "2026-12-21T00:00:00Z", listener=8); monkeypatch.delattr(whatifs, "monday", raising=False)
    monkeypatch.setitem(sys.modules, "whatifs.monday", None); assert line() == ["B", "A"]      # None = the module is not there
    got = []; mon = types.ModuleType("whatifs.monday"); mon.order = lambda ps: got.append([p["id"] for p in ps]) or ps[::-1]
    monkeypatch.setitem(sys.modules, "whatifs.monday", mon); monkeypatch.setattr(whatifs, "monday", mon, raising=False); assert line() == ["A", "B"] and got == [["B", "A"]]


# ------------------------------------------------------------------ a changed letter of the law
def test_the_present_law_is_on_the_list_of_good_ones():
    assert TL.mark() in NP.GOOD_MARKS, "the law of telling changed: add its new mark to nextpaper.GOOD_MARKS and leave the old ones there, or every finished story is written anew"


def test_a_story_told_by_an_older_good_law_is_filmed(setting, monkeypatch):
    setting("PAINTED_ON", "TRUE"); was = TL.mark(); monkeypatch.setattr(TL, "mark", lambda: "newer"); p = {"id": "x", "step": "ready"}
    assert CF.old_paper(dict(p, told_by=was)) == "" == CF.old_paper(dict(p, told_by="newer")) and CF.old_paper(dict(p, told_by="ancient")) and CF.old_paper(p)


# ------------------------------------------------------------------ what our viewers taught
LESSON = ("m1", "OUR LONG FILM lost its viewers on a line that only waits.")


@pytest.fixture
def taught(told, setting, monkeypatch):
    setting("TOLD_LESSONS_ON", "TRUE"); told.p.update(told_by=TL.mark(), law=["old"]); told.asked = []; told.answer = {"4": {"say": "it asks."}}; told.room = True
    monkeypatch.setattr(CW, "_points", lambda: ([("lawpoint", "2. A law.")], [LESSON])); monkeypatch.setattr(CF, "_optional", lambda *a, **k: told.room); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    def ask(role, system, prompt, **kw): told.asked.append((prompt, kw)); return {"lines": told.answer}
    monkeypatch.setattr(M, "ask", ask); return told


def make(d, monkeypatch, **kw):
    seen = []; real = CF._keep
    monkeypatch.setattr(CF, "_keep", lambda p, *a, **k: (seen.append(json.loads(json.dumps(p))), real(p, *a, **k))[1]); got = film(d, monkeypatch, **kw); monkeypatch.setattr(CF, "_keep", real); return got, (seen or [d.p])[-1]


def test_a_told_story_meets_the_lesson_once_before_its_voices(taught, monkeypatch):
    got, p = make(taught, monkeypatch); assert got["lines"][4]["say"] == "it asks." and "it asks." in got["paper"]["telling"] and kept(taught.dir) == got
    (prompt, kw), = taught.asked; assert LESSON[1] in prompt and "A law." not in prompt and kw["most_inr"] == NP.MOST_INR and p["law"] == ["old", "m1"] and p["lessons"]["how"] == "met" and p["lessons"]["lines"] == 1
    taught.p.update(p); assert make(taught, monkeypatch)[0] == got and len(taught.asked) == 1


@pytest.mark.parametrize("answer, how", [({"0": {"say": "The old baker opens his door."}}, "refused"), ({"9": {"say": "no such."}}, "refused"), ({}, "met"), ("nonsense", "asked")])
def test_an_answer_that_does_not_hold_leaves_the_paper_and_is_not_asked_again_that_day(taught, monkeypatch, answer, how):
    taught.answer = answer; got, p = make(taught, monkeypatch); assert got == told_script() and p["lessons"]["how"] == how and (p["law"] == ["old"]) == (how != "met")
    taught.p.update(p); assert make(taught, monkeypatch)[0] == told_script() and len(taught.asked) == 1


def test_one_bad_line_is_left_out_and_the_others_stand(taught, monkeypatch):
    taught.answer = {"4": {"say": "it asks."}, "2": {"say": ""}}; assert make(taught, monkeypatch)[0]["lines"][4]["say"] == "it asks."


def test_a_line_the_desk_mended_is_never_changed_and_no_money_asks_nobody(taught, monkeypatch):
    lay({"4": {"say": "it says so."}}); got, _p = make(taught, monkeypatch); assert got["lines"][4]["say"] == "it says so."
    taught.asked.clear(); taught.room = False; taught.p.pop("lessons", None); _g, p = make(taught, monkeypatch); assert not taught.asked and p["lessons"]["how"] == "no money"


def test_a_film_whose_voices_are_begun_and_the_desks_film_are_left_alone(taught, monkeypatch):
    s = told_script(); s["paper"]["people"][1]["i"] = True
    for have, p in (({"script": {}, "voice0": {}}, taught.p), ({"script": {}}, dict(taught.p, desk="x"))): assert NP.own_words(p, NP.lesson(p, s, taught.wd, have, NOW), taught.wd, have) is s
    assert not taught.asked


def test_a_told_paper_is_never_marked_as_mended_by_the_law(monkeypatch, capsys):
    p = {"id": "T", "told_by": "x", "law": ["old"], "step": "ready", "mending": [["a"]]}; monkeypatch.setattr(CF, "_write", lambda *a, **k: pytest.fail("written")); monkeypatch.setattr(CF, "_keep", lambda *a, **k: None)
    CF._relaw_now(p, "wd", {}, NOW, None, None, None); assert p["law"] == ["old"] and "mending" not in p and " met " not in capsys.readouterr().out
    paper("T", law=["old"]); monkeypatch.setattr(CW, "new_points", lambda law: ["a point"]); assert CF._old_law() is None and CF._old_law(NOW) is None


# ------------------------------------------------------------------ whose voice
def test_the_teller_quotes_himself_in_the_narrators_voice(told, monkeypatch):
    s = told_script(); s["paper"]["people"][1]["i"] = True; s["lines"][4]["who"] = ""; json.dump(s, open(os.path.join(told.wd, "script.json"), "w", encoding="utf-8"))
    got = film(told, monkeypatch); L = got["lines"]; assert [l["who"] for l in L] == ["", "hero", "", "", "", "", ""] and [l["say"] for l in L] == [l["say"] for l in s["lines"]] and got["rows"][3]["camera"]["size"] == "waist" and kept(told.dir) == got


def test_teller_and_narrator_share_one_voice_and_the_other_two_have_their_own(told):
    from whatifs import storyvoice as SV
    s = told_script(); s["paper"]["people"] = [{"name": "Baker"}, {"name": "Goose", "i": "true"}, {"name": "Miller"}]; s["lines"][5]["who"] = "Miller"
    new = NP.own_words(told.p, s, told.wd, {"script": {}}); people = new["paper"]["people"]
    with CF._more_voices(): st = CF._story(new["lines"], people, None, new["paper"]); v = SV.voices(st)
    assert set(v) == {"NARRATOR", "hero", "Miller"} and len(set(v.values())) == 3 and st["beats"][3]["lines"][0]["who"] == ST.NARRATOR


@pytest.mark.parametrize("people", [[{"name": "Baker"}, {"name": "Goose"}], [{"name": "Baker", "i": True}, {"name": "Goose", "i": True}]])
def test_no_marked_teller_or_two_changes_nothing(told, people):
    s = told_script(); s["paper"]["people"] = people; assert NP.own_words(told.p, s, told.wd, {"script": {}}) is s


def test_one_film_has_its_own_narrator_and_the_next_has_the_usual_one(setting, monkeypatch):
    setting("SHORT_VOICE_D", "voice_el_v4|Eldrin"); idea("own", narrator="alicia"); idea("plain"); idea("odd", narrator="Nobody"); heard = []
    f = CF._told_by_its_own(lambda p, wd: heard.append(EL.short_voice()))
    for p in ({"id": "1", "idea": "own"}, {"id": "2", "idea": "plain"}, {"id": "3", "idea": "odd"}, {"id": "4", "idea": "plain", "narrator": "Jade"}): f(p, "")
    assert heard == ["Alicia", "Eldrin", "Eldrin", "Jade"] and EL.short_voice() == "Eldrin" and LK.voice_pick() == ("voice_el_v4", "Eldrin")
    assert NP.narrator_of({"id": "1", "idea": "own"}, {"voice0": {}}) == ""      # its voices began with the usual one: they end with it
