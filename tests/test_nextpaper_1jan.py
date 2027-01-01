"""THE NEXT PAPER (1 Jan 2027, whatifs/nextpaper.py): which waiting story is filmed next, what our own viewers teach the next teller, the teller's own voice, one narrator for one film. Every story here is invented."""
import datetime as dt, json, os, types
import pytest
from whatifs import comicfilm as CF, comicwrite as CW, eleven as EL, governor as G, longlearn as LL, looks as LK, manage as MG, models as M, nextpaper as NP, setfilm as SF, setplan as SPL, storyshort as ST, telling as TL
from whatifs.core import iso, store
from whatifs.org import learning as LRN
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


def test_mondays_choice_gets_this_order_and_without_it_this_order_stands(monkeypatch, setting):
    import sys, types, whatifs
    paper("A", "2026-12-20T00:00:00Z", listener=3); paper("B", "2026-12-21T00:00:00Z", listener=8); monkeypatch.delattr(whatifs, "monday", raising=False)
    setting("MONDAY_ON", "FALSE"); assert line() == ["B", "A"]      # the module is part of the code since 1 Jan 2027: its cell switches it off
    got = []; mon = types.ModuleType("whatifs.monday"); mon.order = lambda ps: got.append([p["id"] for p in ps]) or ps[::-1]
    monkeypatch.setitem(sys.modules, "whatifs.monday", mon); monkeypatch.setattr(whatifs, "monday", mon, raising=False); assert line() == ["A", "B"] and got == [["B", "A"]]


# ------------------------------------------------------------------ a changed letter of the law
def test_the_present_law_is_on_the_list_of_good_ones():
    assert TL.mark() in NP.GOOD_MARKS, "the law of telling changed: add its new mark to nextpaper.GOOD_MARKS and leave the old ones there, or every finished story is written anew"


def test_a_story_told_by_an_older_good_law_is_filmed(setting, monkeypatch):
    setting("PAINTED_ON", "TRUE"); was = TL.mark(); monkeypatch.setattr(TL, "mark", lambda: "newer"); p = {"id": "x", "step": "ready"}
    assert CF.old_paper(dict(p, told_by=was)) == "" == CF.old_paper(dict(p, told_by="newer")) and CF.old_paper(dict(p, told_by="ancient")) and CF.old_paper(p)


# ------------------------------------------------------------------ what our viewers taught
D = dt.timedelta(days=1); LM = [[60.0 * m, 60.0 * m + 59, m, "still", False, f"line {m} of the baker"] for m in range(10)]
CURVE = [(k / 100, 1.0 - 0.003 * k - (0.1 if k >= 45 else 0.0) + (0.06 if 71 <= k < 74 else 0.0)) for k in range(1, 101)]      # a fall at 4:30, a part watched again at 7:06


def posted(fid, days, now=NOW, **kw): store().append("Specials", [dict({"ts": iso(now - days * D), "id": fid, "kind": "setfilm", "title": f"What If {fid}?", "format": "comic", "status": "POSTED", "yt_id": "yt_" + fid, "premise": "p", "sec": 600, "line_map": json.dumps(LM)}, **kw)])


@pytest.fixture
def viewers(setting, monkeypatch):
    setting("TOLD_LESSONS_ON", "TRUE"); v = types.SimpleNamespace(asked=[], views=900, answer={"orders": [{"do": "Let somebody act before you explain why.", "films": [1, 2]}, {"do": "Bring one more danger in every minute.", "films": [3, 1]}]}, room=(True, ""), spent=0.0)
    monkeypatch.setattr(MG, "_analytics", lambda *a, **k: {"views": v.views, "curve": CURVE, "sources": {}})
    monkeypatch.setattr(G, "extras_allowed", lambda inr, kind="extra", **k: v.asked.append(("room", inr, kind)) or v.room); monkeypatch.setattr(G, "month_spend_of", lambda *a, **k: v.spent)
    def ask(role, system, prompt, **kw):
        v.asked.append((role, prompt, kw))
        if isinstance(v.answer, Exception): raise v.answer
        return v.answer
    monkeypatch.setattr(M, "ask", ask); v.calls = lambda: [x for x in v.asked if x[0] != "room"]; return v


def test_the_minutes_are_counted_by_code():
    got = NP.minutes(CURVE, 600, LM); assert got["weak"][0] == 4 and got["weak"][1] > 10 and got["weak"][2] == "line 4 of the baker" and got["best"][1] < got["weak"][1] and NP.minutes(CURVE[:9], 600) == {} == NP.minutes(CURVE, 100) == NP.minutes(None, 600)


def test_new_figures_are_asked_once_and_every_later_story_reads_the_orders(viewers):
    for k, fid in enumerate("ABC"): posted(fid, 10 + k)
    LRN.long_curves(now=NOW); (role, prompt, kw), = viewers.calls(); assert viewers.asked[0] == ("room", NP.MOST_INR, "extra") and kw["most_inr"] == NP.MOST_INR
    assert prompt.count("FILM ") == 3 and "most left at" in prompt and "came back to" in prompt and "held best" in prompt and "held worst: from 4:00" in prompt and "line 4 of the baker" in prompt
    got, = NP.teller_lines(); assert "(1) Let somebody act before you explain why. (2) Bring one more danger in every minute." in got and LL.HINT in got and got == LL.lines()[0] and got in CW.learned()
    LRN.long_curves(now=NOW + 2 * D); NP.study(NOW + 3 * D); assert len(viewers.calls()) == 1      # no new figures, no call


def test_a_further_film_is_asked_again_but_never_twice_in_a_day(viewers):
    for k, fid in enumerate("ABC"): posted(fid, 10 + k)
    LRN.long_curves(now=NOW); posted("E", 10); viewers.answer = {"orders": []}; LRN.long_curves(now=NOW + D / 2); assert len(viewers.calls()) == 1
    LRN.long_curves(now=NOW + 1.1 * D); assert len(viewers.calls()) == 2 and "FILM 4" in viewers.calls()[1][1] and NP.teller_lines() == []


@pytest.mark.parametrize("why", ["two films", "few views", "month", "room", "switch"])
def test_nothing_is_asked_without_films_views_money_or_the_switch(viewers, setting, why):
    for k, fid in enumerate("AB" if why == "two films" else "ABC"): posted(fid, 10 + k)
    if why == "few views": viewers.views = 120
    if why == "month": viewers.spent = NP.MONTH_INR - NP.MOST_INR + 0.1
    if why == "room": viewers.room = (False, "full")
    if why == "switch": setting("TOLD_LESSONS_ON", "FALSE")
    LRN.long_curves(now=NOW); assert viewers.calls() == [] and NP.teller_lines() == []


def test_a_bad_answer_keeps_the_last_orders_and_a_guess_of_one_film_is_none(viewers):
    for k, fid in enumerate("ABC"): posted(fid, 10 + k)
    LRN.long_curves(now=NOW); was = NP.teller_lines(); posted("E", 9); viewers.answer = ["nonsense"]; LRN.long_curves(now=NOW + 2 * D); assert NP.teller_lines() == was and NP.study(NOW + 4 * D) is None and len(viewers.calls()) == 2
    posted("F", 9); viewers.answer = RuntimeError("no answer"); LRN.long_curves(now=NOW + 5 * D); assert NP.teller_lines() == was; viewers.answer = {"orders": []}; assert NP.study(NOW + 5.5 * D) is None and NP.study(NOW + 7 * D) == []      # no answer came: asked again the next day
    assert NP._orders({"orders": [{"do": "Only one film shows this.", "films": [2, 2]}, {"do": "No such films show this.", "films": [8, 9]}, {"do": "word " * 40, "films": [1, 2]}, "x"]}, 3) == []


def test_its_price_stands_in_the_month_and_not_in_the_film(setting):
    from whatifs import costguard as CG
    setting("TOLD_LESSONS_ON", "FALSE"); film, month = CG.paid_steps("long"), {x["key"] for x in CG.month_lines()}; setting("TOLD_LESSONS_ON", "TRUE")
    assert CG.paid_steps("long") == film and "told_lessons" not in month and next(x for x in CG.month_lines() if x["key"] == "told_lessons")["usual_inr"] == NP.MONTH_INR and NP.MONTH_INR / 8 < 1.10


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
