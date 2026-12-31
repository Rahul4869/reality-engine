"""The free credit of the long papers (26 Dec 2026): more papers while it is open, three spines and two wordings chosen blind, a killed job pays nothing twice, a waiting paper meets the law's new points once. No network, no paid call."""
import datetime as dt, glob, json, os
import pytest
from whatifs import comicfilm as CF, comicwrite as CW, core, setfilm as SF
from tests.test_comicwrite import IDEA, Writer, good, spine
from tests.test_comicfilm import NOW, paper, road, script      # noqa: F401 (road is a fixture)


@pytest.fixture(autouse=True)
def _drawings(setting): setting("COMIC_DRAWER", "cutout")


class Many(Writer):
    """Three spines and two wordings that can be told apart; `likes` = the mark both readers put first (a callable of the call's number gives each his own)."""
    def __init__(self, likes=("spine two", "wording two"), **say):
        super().__init__(**say); self.likes, self.shown = likes, []
    def __call__(self, role, prompt, **kw):
        step = kw["step"]; n = sum(1 for _r, s in self.log if s == step)
        if step in self.say: return super().__call__(role, prompt, **kw)
        if step == "spine": self.log.append((role, step)); d = spine(); d["scenes"][0]["what"] += f" spine {('one', 'two', 'three')[n % 3]}"; return d
        if step == "words":
            self.log.append((role, step)); a = n % 3; part = [dict(l) for l in self.lines[50 * a: 50 * (a + 1)]]
            if a == 1: part[2]["say"] = part[2]["say"].replace("and waits", f"wording {('one', 'two')[n // 3]}")
            return {"lines": part, "chapters": [{"name": f"tea for one {a}{j}", "line": 12 * j} for j in range(4)]}
        if step == "choose":
            self.log.append((role, step)); self.shown.append(prompt); parts = {p[8]: p for p in prompt.split("\n\n") if p.startswith("VERSION ")}
            likes = self.likes(len(self.shown)) if callable(self.likes) else self.likes; first = next(a for a, p in parts.items() if any(x in p for x in likes))
            return {"order": [first] + [a for a in parts if a != first], "why": {a: f"reason {a}" for a in parts}}
        return super().__call__(role, prompt, **kw)


def steps(w): return [s for _r, s in w.log]
def go(w, tmp_path, tries=CW.CREDIT_TRIES if hasattr(CW, "CREDIT_TRIES") else (3, 2), ep="C1", **k): return CW.run(IDEA, ep, ask=w, spent=k.pop("spent", lambda ep: 0.0), work=str(tmp_path), tries=tries, **k)
def kept(d, name): return json.load(open(os.path.join(str(d), name + ".json")))["result"]


# ------------------------------------------------------------------ three spines, two wordings, one blind choice each
def test_on_the_credit_three_spines_and_two_wordings_are_written_and_the_readers_choice_goes_on(tmp_path):
    w = Many(); got = go(w, tmp_path); s = steps(w)
    assert s[:7] == ["spine"] * 3 + ["choose"] * 2 + ["strangers"] * 2 and s[7:15] == ["words"] * 6 + ["choose"] * 2 and s.count("choose") == 4
    assert got["paper"]["scenes"][0]["what"].endswith("spine two") and any("wording two" in l["say"] for l in got["lines"]) and not any("wording one" in l["say"] for l in got["lines"])

def test_the_losers_and_the_reasons_are_kept_beside_the_winner(tmp_path):
    go(Many(), tmp_path)
    assert [kept(tmp_path, n)["scenes"][0]["what"].split()[-1] for n in ("spine", "spine_2", "spine_3")] == ["one", "two", "three"] and kept(tmp_path, "act2_2")["lines"][2]["say"].endswith("wording two")
    c = kept(tmp_path, "choose_spine"); assert c["won"] == 2 and len(c["reads"]) == 2 and all(len(r["why"]) == 3 and all(r["why"].values()) for r in c["reads"])

def test_the_choice_is_blind_and_each_reader_sees_another_order(tmp_path):
    w = Many(); go(w, tmp_path); a, b = w.shown[:2]
    at = lambda p: [next(n for n in ("one", "two", "three") if f"spine {n}" in x) for x in p.split("\n\n") if x.startswith("VERSION ")]
    assert at(a) == at(b)[::-1] and sorted(at(a)) == ["one", "three", "two"]
    assert not [x for x in ("first try", "second", "opus", "claude", "spine_") if x in (CW.CHOOSE + a).lower()]

def test_two_readers_of_two_minds_the_better_places_together_win(tmp_path):
    w = Many(likes=lambda n: ("spine three", "wording one") if n % 2 else ("spine three", "wording one")); assert go(w, tmp_path)["paper"]["scenes"][0]["what"].endswith("spine three")

def test_without_the_credit_it_is_one_spine_and_one_wording(tmp_path):
    w = Many(); CW.run(IDEA, "C2", ask=w, spent=lambda ep: 0.0, work=str(tmp_path)); s = steps(w)
    assert s.count("spine") == 1 and s.count("words") == 3 and "choose" not in s

def test_a_killed_job_pays_no_spine_twice(tmp_path):
    def dies(p): raise KeyboardInterrupt
    w = Many(); real = w.__call__
    class Dies(Many):
        def __call__(self, role, prompt, **kw):
            if kw["step"] == "spine" and steps(self).count("spine") == 2: raise KeyboardInterrupt
            return super().__call__(role, prompt, **kw)
    with pytest.raises(KeyboardInterrupt): go(Dies(), tmp_path)
    w2 = Many(); w2.log = [("story_writer", "spine")] * 2; got = go(w2, tmp_path)
    assert steps(w2).count("spine") == 3 and got["paper"]["scenes"][0]["what"].endswith("spine two"), "only the third is asked"
    w3 = Many(); go(w3, tmp_path); assert w3.log == []
    w4 = Many(); CW.run(IDEA, "C1", ask=w4, spent=lambda ep: 0.0, work=str(tmp_path)); assert w4.log == [], "gone on without the credit: the choice that was made stands"

def test_a_try_that_fails_or_a_reader_who_cannot_be_read_costs_the_film_nothing(tmp_path):
    n = []
    def some(p): n.append(1); return "not json" if len(n) in (2, 3) else spine()      # the second spine fails twice
    w = Many(likes=("VERSION",), spine=some); assert go(w, tmp_path / "a")["paper"]["rule"] == spine()["rule"] and kept(tmp_path / "a", "choose_spine")["won"] in (1, 3)
    w = Many(choose=lambda p: "not json"); got = go(w, tmp_path / "b"); assert got["paper"]["scenes"][0]["what"].endswith("spine one") and kept(tmp_path / "b", "choose_spine")["reads"] == []

def test_a_draw_goes_to_the_wording_that_breaks_less_of_the_law(tmp_path):
    w = Many(likes=lambda n: ("spine one", "wording one") if n % 2 else ("spine one", "wording two")); ls = good()
    made = {1: ([dict(l, joke=0) for l in ls], []), 2: (ls, [])}
    got = CW.best("words", 2, lambda k, m: made[k], lambda v: "wording " + ("one" if v is made[1] else "two"), CW.Purse("C3", lambda ep: 0.0), w, CW.Book("C3", str(tmp_path)), CW.broken_n)
    assert got is made[2]


# ------------------------------------------------------------------ the law of a waiting paper
def test_the_new_points_of_the_law_are_the_lines_it_did_not_have(monkeypatch):
    monkeypatch.setattr(CW, "law", lambda: "A. one\n\nB. two"); m = CW.law_marks(); assert len(m) == 2 and CW.new_points(m) == [] and CW.new_points(None) == []
    monkeypatch.setattr(CW, "law", lambda: "A. one\nB. two and a half\nC. three"); assert CW.new_points(m) == ["B. two and a half", "C. three"]

def test_a_paper_is_mended_once_by_the_new_points_and_only_then_its_shots_are_asked_again(tmp_path):
    first = Writer(); a = CW.run(IDEA, "C4", ask=first, spent=lambda ep: 0.0, work=str(tmp_path))
    same = Writer(laws=lambda p: {"lines": []}); b = CW.run(IDEA, "C4", ask=same, spent=lambda ep: 0.0, work=str(tmp_path), points=[["C. the kettle is red"]])
    assert steps(same) == ["laws"] and b["lines"] == a["lines"] and b["rows"] == a["rows"], "nothing broke a point: nothing else is asked"
    def red(p): assert "C. the kettle is blue" in p; l = json.loads(p.split("THE LINES\n", 1)[1].split("\n\n")[0])[5]; l.pop("i"); return {"lines": [{"i": 5, "to": [dict(l, say="the man sets the blue kettle near window 5 and waits")]}]}
    w = Writer(laws=red); c = CW.run(IDEA, "C4", ask=w, spent=lambda ep: 0.0, work=str(tmp_path), points=[["C. the kettle is blue"]])
    assert steps(w) == ["laws", "shots", "shots", "shots"] and "blue kettle" in c["lines"][5]["say"] and os.path.exists(tmp_path / "shots1.json")
    def far(p): assert "D. the window is far" in p and "blue kettle" in p; l = json.loads(p.split("THE LINES\n", 1)[1].split("\n\n")[0])[7]; l.pop("i"); return {"lines": [{"i": 7, "to": [dict(l, say=l["say"].replace("window", "far window"))]}]}
    w = Writer(laws=far); d = CW.run(IDEA, "C4", ask=w, spent=lambda ep: 0.0, work=str(tmp_path), points=[["C. the kettle is blue"], ["D. the window is far"]])
    assert steps(w) == ["laws", "shots", "shots", "shots"] and "blue kettle" in d["lines"][5]["say"] and "far window" in d["lines"][7]["say"], "a second mend goes on from the first one, which is not paid again"


# ------------------------------------------------------------------ the film's side: the credit's id, the picked-up job, the mend before the voices
def lane(monkeypatch, status="ran", seen=None):
    from whatifs.org import finance as FIN
    def wide(l, est, fn, now=None):
        if seen is not None: seen.append(est)
        if status != "ran": return status, "no room"
        try: return "ran", fn()
        except Exception as e: return "failed", str(e)
    monkeypatch.setattr(FIN, "wide_run", wide)

def writes(monkeypatch, then=None):
    """A stand-in writer that keeps one step in its folder, as the real one does; `then` runs after it."""
    got = []
    def run(idea, ep, ask=None, spent=None, keep=0, stop=0, work=None, next_title="", tries=(1, 1), points=()):
        spent(ep); got.append({"ep": ep, "tries": tries, "stop": stop, "points": list(points), "had": sorted(os.listdir(work))})
        with open(os.path.join(work, f"s{len(got)}.json"), "w") as f: json.dump({"result": 1, "usual": 1, "most": 1}, f)
        spent(ep)
        if then: then(len(got))
        return dict(script(), rupees={"usual": len(got), "most": 2.0})
    monkeypatch.setattr(CW, "run", run); return got

def test_the_credit_pays_three_and_two_on_its_own_id_and_the_month_pays_two_plots(road, setting, monkeypatch):
    setting("COMIC_ON", "FALSE"); seen = []; lane(monkeypatch, seen=seen); got = writes(monkeypatch); assert CF.write_ahead(NOW)["written"] == 1
    p = paper()[0][1]; assert got[0]["tries"] == (3, 2) and got[0]["ep"].startswith("CRD-story-") and seen[0] == pytest.approx(CF.writing_inr() + CW.more_inr()) and got[0]["stop"] == pytest.approx(CF.stop(p) + CW.more_inr())
    setting("COMIC_ON", "TRUE"); setting("COMIC_DRAWER", "stage"); lane(monkeypatch, "closed"); from whatifs import governor as G, manage as MG
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, "")); monkeypatch.setattr(MG, "paused", lambda: False)
    assert CF.write_ahead(NOW + dt.timedelta(hours=1))["written"] == 1 and got[1]["tries"] == (2, 1) and got[1]["ep"].startswith(CF.MARK)

# RULES 33: at 350 the full price no longer fits, so the paper is ordered at half price, where both plots fit; at 300 not even that has room for the second
@pytest.mark.parametrize("room, top, tries", [(True, "450", (2, 1)), (False, "450", (1, 1)), (True, "350", (2, 1)), (True, "300", (1, 1))])
def test_on_the_months_money_two_plots_and_one_wording_unless_there_is_no_room(road, setting, monkeypatch, room, top, tries):
    """Item 1471, help desk 4 (26 Dec): the plot decides the film; one plot only when the month or the film's own most has no room for the second. The film's most is never raised for it."""
    from whatifs import governor as G
    setting("COMIC_ON", "TRUE"); setting("COMIC_DRAWER", "stage"); setting("COMIC_FILM_MAX_INR", top); got = writes(monkeypatch); plan = CF.plan_inr(pictures=CF.pictures_most({}))["all"]
    monkeypatch.setattr(G, "extras_allowed", lambda est, **k: (room or est <= plan + 1, "no room")); p = {"id": "SC1", "plan": {}, "flags": {}}; monkeypatch.setattr(CF, "_keep", lambda *a, **k: None); monkeypatch.setattr(CF.SF, "_store", lambda *a, **k: None)
    monkeypatch.setattr(CF, "plan_inr", lambda *a, **k: {}); more = CW.more_inr(CW.OWN_TRIES); assert more == CW.STEP_INR["spine"] + CW.MORE_INR["choose"]
    CF._write(p, CF._wd(p), {}); assert got[0]["tries"] == tries and got[0]["stop"] <= float(top) and got[0]["ep"] == "SC1", got

def test_the_two_plots_of_the_months_money_get_one_wording_and_no_further_repairs(tmp_path):
    w = Many(likes=("spine two",)); go(w, tmp_path, tries=CW.OWN_TRIES); s = steps(w); assert s.count("spine") == 2 and s.count("words") == 3 and s.count("choose") == 2
    w = _stubborn(3)
    with pytest.raises(CW.NotReady): go(w, tmp_path / "b", tries=CW.OWN_TRIES)

def test_a_finished_films_paper_and_clock_are_read_back_without_its_film(road):
    """L204: the lesson book reads the marks and the clock of every finished film, months later; neither its film nor its voice is fetched for it."""
    r = CF.run(NOW); assert r["ok"], r; got = CF.paper_of(r["id"]); s = script()
    assert [l["say"] for l in got["lines"]] == [l["say"] for l in s["lines"]] and got["clock"]["words"] and got["seconds"] > 0 and len(got["rows"]) == len(s["rows"]) and CF.paper_of("none") is None
    people = got["paper"].pop("people"); assert got["paper"] == s["paper"] and [q["name"] for q in people] == ["TOM"] and people[0]["sex"] == "he" and people[0]["child"] is False, people      # K30: the finished paper says who is in it (comicfilm.settle_people)

def test_a_paper_whose_job_was_killed_is_picked_up_and_not_begun_again(road, setting, monkeypatch):
    setting("COMIC_ON", "FALSE"); lane(monkeypatch); got = writes(monkeypatch, lambda n: (_ for _ in ()).throw(KeyboardInterrupt) if n == 1 else None)
    with pytest.raises(KeyboardInterrupt): CF.write_ahead(NOW)
    (r, d), = paper(); assert d["step"] == "writing"; import shutil; shutil.rmtree(CF.WORK)      # the next job runs on another machine
    lane(monkeypatch, "no room"); assert CF.write_ahead(NOW)["written"] == 0 and len(paper()) == 1 and not paper()[0][0]["short_id"], "no room today: it waits, it is not dropped"
    lane(monkeypatch); setting("COMIC_STOCK", "0"); setting("COMIC_STOCK_CREDIT", "0"); assert CF.ahead_due(NOW)
    assert CF.write_ahead(NOW + dt.timedelta(days=1))["written"] == 1 and len(paper()) == 1 and paper()[0][1]["step"] == "ready" and got[1]["had"] == ["s1.json"] and got[1]["ep"] == got[0]["ep"]

def test_a_paper_that_kills_its_job_each_time_is_given_up(road, setting, monkeypatch):
    setting("COMIC_ON", "FALSE"); lane(monkeypatch); writes(monkeypatch, lambda n: (_ for _ in ()).throw(KeyboardInterrupt))
    for n in range(3):
        with pytest.raises(KeyboardInterrupt): CF.write_ahead(NOW + dt.timedelta(hours=n))
    assert len(paper()) == 1
    with pytest.raises(KeyboardInterrupt): CF.write_ahead(NOW + dt.timedelta(hours=4))
    assert [str(r["short_id"])[:6] for r, _d in paper()] == ["broken", ""]

def test_a_waiting_paper_meets_the_new_law_once_before_its_voices(road, setting, monkeypatch):
    setting("COMIC_ON", "FALSE"); lane(monkeypatch); got = writes(monkeypatch); monkeypatch.setattr(CW, "law", lambda: "A. one"); CF.write_ahead(NOW); assert paper()[0][1]["law"] == CW.law_marks()
    monkeypatch.setattr(CW, "law", lambda: "A. one\nB. two"); setting("COMIC_ON", "TRUE"); r = CF.run(NOW + dt.timedelta(days=1)); assert r["ok"], r
    assert [g["points"] for g in got] == [[], [["B. two"]]] and got[1]["ep"] == r["id"] and [c[0] for c in road.calls].index("voice") == 0

def test_on_the_credit_the_waiting_papers_are_mended_while_the_stock_is_full(road, setting, monkeypatch):
    setting("COMIC_ON", "FALSE"); setting("COMIC_STOCK", "1"); setting("COMIC_STOCK_CREDIT", "1"); lane(monkeypatch); got = writes(monkeypatch); monkeypatch.setattr(CW, "law", lambda: "A. one"); CF.write_ahead(NOW); assert not CF.ahead_due(NOW)
    monkeypatch.setattr(CW, "law", lambda: "A. one\nB. two"); assert CF.ahead_due(NOW); CF.write_ahead(NOW); CF.write_ahead(NOW)
    assert [g["points"] for g in got] == [[], [["B. two"]]] and got[1]["ep"].startswith("CRD-story-") and got[1]["ep"] != got[0]["ep"] and not CF.ahead_due(NOW) and paper()[0][1]["step"] == "ready"

def taught(monkeypatch, *ids):
    from whatifs import longlearn as LL
    monkeypatch.setattr(LL, "lessons", lambda: [(f"film:{k}", f"OUR LONG FILM {k} lost its viewers at 3:58.") for k in ids])

def test_a_lesson_of_our_films_mends_the_waiting_papers_and_no_new_lesson_asks_nothing(road, setting, monkeypatch):
    """Help desk 4, 26 Dec: the law changes by a merge alone, what the films taught comes every week."""
    setting("COMIC_ON", "FALSE"); setting("COMIC_STOCK", "1"); setting("COMIC_STOCK_CREDIT", "1"); lane(monkeypatch); got = writes(monkeypatch); taught(monkeypatch, "A"); CF.write_ahead(NOW); assert len(got) == 1 and not CF.ahead_due(NOW)
    taught(monkeypatch, "B", "A"); assert CF.ahead_due(NOW); CF.write_ahead(NOW); CF.write_ahead(NOW); assert [g["points"] for g in got[1:]] == [[["OUR LONG FILM B lost its viewers at 3:58."]]] and not CF.ahead_due(NOW)
    taught(monkeypatch, "F", "E", "D", "C", "B", "A"); CF.write_ahead(NOW); CF.write_ahead(NOW)
    assert len(got) == 3 and [len(b) for b in got[2]["points"]] == [1, 3] and "FILM F" in got[2]["points"][1][0] and "FILM C" not in str(got[2]["points"]), "the first mend stands, the three newest lessons go into the second"

def test_on_the_months_money_a_film_is_mended_once_at_most(road, setting, monkeypatch):
    setting("COMIC_ON", "FALSE"); lane(monkeypatch); got = writes(monkeypatch); taught(monkeypatch, "A"); CF.write_ahead(NOW); taught(monkeypatch, "B", "A"); setting("COMIC_ON", "TRUE")
    def no_voice(*a, **k): raise SF.Waits("the voices wait")
    was = CF.speak; monkeypatch.setattr(CF, "speak", no_voice); CF.run(NOW + dt.timedelta(days=1)); assert len(got) == 2
    taught(monkeypatch, "C", "B", "A"); monkeypatch.setattr(CF, "speak", was); r = CF.run(NOW + dt.timedelta(days=2)); assert r["ok"] and len(got) == 2, (r, got)

def test_only_the_next_three_papers_are_mended_until_the_credits_last_days(road, setting, monkeypatch):
    seen = []; monkeypatch.setattr(CF, "_ready", lambda: [{"id": k, "law": [] if k == "p4" else CW.law_marks()} for k in ("p1", "p2", "p3", "p4")])
    assert CF._old_law() is None; setting("COMIC_STOCK_WAS", "24"); assert CF._old_law()["id"] == "p4"

def test_a_mend_that_does_not_hold_leaves_the_paper_as_it_was(road, setting, monkeypatch):
    setting("COMIC_ON", "FALSE"); lane(monkeypatch); monkeypatch.setattr(CW, "law", lambda: "A. one"); writes(monkeypatch); CF.write_ahead(NOW); was = CW.run
    def no(*a, **k):
        if k.get("points"): raise CW.NotReady(["law 3 is broken"], {}, [])
        return was(*a, **k)
    monkeypatch.setattr(CW, "run", no); monkeypatch.setattr(CW, "law", lambda: "A. one\nB. two"); setting("COMIC_ON", "TRUE"); r = CF.run(NOW + dt.timedelta(days=1)); assert r["ok"], r
    assert not [d for _r, d in [(x, json.loads(x["json"])) for x in core.store().rows("Stories") if x["kind"] == "comicidea"] if d["state"] == "not ready"]


# ------------------------------------------------------------------ ten laws and few repairs: the credit pays two more
def _stubborn(n):
    """A writer whose first n repairs mend nothing: the lines keep a law broken until then."""
    w = Many(); w.lines[136].pop("loss"); left = [n]; real = good()[136]
    def laws(p):
        left[0] -= 1; l = dict(json.loads(p.split("THE LINES\n", 1)[1].split("\n\n")[0])[136]); l.pop("i"); return {"lines": [{"i": 136, "to": [dict(l, loss=real["loss"]) if left[0] < 0 else l]}]}
    w.say["laws"] = laws; return w

def test_while_the_credit_pays_a_paper_gets_two_more_repairs(tmp_path):
    w = _stubborn(3); assert go(w, tmp_path / "a")["lines"] and steps(w).count("laws") == 4
    again = _stubborn(3); assert CW.run(IDEA, "C1", ask=again, spent=lambda ep: 0.0, work=str(tmp_path / "a"))["lines"] and again.log == [], "gone on without the credit: the repairs it had stand"
    w = _stubborn(3)
    with pytest.raises(CW.NotReady): CW.run(IDEA, "C5", ask=w, spent=lambda ep: 0.0, work=str(tmp_path / "b"))
    assert steps(w).count("laws") == 2


# ------------------------------------------------------------------ a half-made film of our stage keeps its money
def test_the_rest_of_a_half_made_film_is_kept_from_every_other_film(road, setting, monkeypatch):
    from whatifs import governor as G
    CF._keep({"id": "SC20261226010000", "idea": "idea-kettle", "title": "x", "step": "voice", "plan": {}, "begun": core.iso(NOW)}, NOW); assert G.begun_films() == [], "nothing is spent yet: nothing is kept"
    core.cost("voice", "eleven", 1, 0.5, "SC20261226010000"); core.flush_costs(); p = CF.current(); had = CF._had(p["id"]); assert 0 < had < 100
    assert G.begun_films() == [("SC20261226010000", pytest.approx(CF.stop(p) - had))] and G.film_room_inr() == pytest.approx(G.film_room_inr("SC20261226010000") - (CF.stop(p) - had))
    setting("COMIC_ON", "FALSE"); assert G.begun_films() == [], "the road is off: the film does not go on and holds nobody up"

def test_a_person_the_library_does_not_know_is_never_drawn_as_the_hero(tmp_path, monkeypatch):
    from whatifs import comicfig as FIG
    rows = [{"person": n, "pose": "stand", "file": f"{n}.png", "facing": "right"} for n in ("hero", "man")]
    monkeypatch.setattr(FIG, "library", lambda lib: {"pieces": rows, "faces": []}); monkeypatch.setattr(FIG, "_there", lambda f: True); FIG._WAY.clear()
    assert FIG._find(str(tmp_path), "NOBODY", "stand", "calm", "shut")[0]["person"] == "man" and FIG._find(str(tmp_path), "hero", "stand", "calm", "shut")[0]["person"] == "hero"; FIG._WAY.clear()


def test_the_research_question_asks_for_our_stories_and_is_never_cut(monkeypatch):
    """L180: the question about another channel's hit still asked for a stop-motion courtroom comedy, and a long title cut its end off (300 letters)."""
    from whatifs.org import rnd
    core.store().append("Outlier_Lab", [{"ts": core.iso(core.now_utc()), "video_id": "VIDX1234567", "title": "What if the Moon fell " * 9, "status": "added"}])
    q, = [g["question"] for g in rnd.gaps(core.store()) if g["ref"] == "VIDX1234567"]
    assert "courtroom" not in q and "what-if stories" in q and q.endswith("what evidence shows they work?"), q
