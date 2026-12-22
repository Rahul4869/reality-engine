"""YEARS K5 and K4 (22 Dec 2026): when the running story order is failing or tired, ONE other order of telling inside the same form is tried beside it, and its views decide. Offline,
planted days; the model's answer is planted too."""
import datetime as dt, json
import pytest
from whatifs import coldstart as COLD, core, costguard as CG, formats as FMT, governor as G, models as M, orders as ORD, shorts2 as SH, years as Y
from tests.years_kit import make, z, T

TELL = ("Tell it as a ranking counted down. Name five places the thing reaches, from the one hurt least to the one hurt most, and let the label be the place in the ranking, from "
        "Number 5 down to Number 1. Each scene is one place, what happens to it, and why the next one is worse. The last scene is the viewer's own place, which nobody expected on the list.")
HOUR = ("Tell only the first hour. The label is the minute, and every scene is a few minutes later than the one before. Begin with what is touched first, then what stops working, "
        "then what people decide to do. The last scene is minute sixty, and it says what the hour has left behind for the viewer.")

def order(telling=TELL, **kw): return dict({"beats": ["condition", "count", "ending"], "label": "count", "telling": telling}, **kw)

class Life(object):
    """Made-up Shorts of form D: a row on tab Specials and its life on tab Lifetime with the views of its second day."""
    def __init__(self, year): self.y, self.n = year, 0
    def short(self, day, tested, telling="", sid=None, **kw):
        self.n += 1; sid = sid or f"SH{self.n:04d}"; t = T(day)
        core.store().append("Specials", [dict({"ts": z(t), "id": sid, "kind": "short", "format": "D", "status": "POSTED", "made": "YES", "yt_id": f"y{sid}", "telling": telling, "script": f"line {sid}"}, **kw)])
        core.store().append("Lifetime", [{"yt_id": f"y{sid}", "video_key": sid, "kind": "short", "published": z(t), "marks": json.dumps({"2": [2.0, 2400 if tested else 300]}), "days": "[]", "covered": 5}])
        return sid
    def run(self, day, hits, n, telling="", step=1):
        """n Shorts from `day` on, one every `step` days; `hits` of them tested, spread evenly."""
        t = T(day)
        for i in range(n): self.short((t + dt.timedelta(days=i * step)).strftime("%Y-%m-%d"), (i + 1) * hits // n > i * hits // n, telling)

class Model:
    """Stands where the model answers: what it was told, and the orders it returns."""
    def __init__(self, mp): self.said, self.answer = [], [order()]; mp.setattr(M, "ask", self.ask)
    def ask(self, role, system, prompt, **kw): self.said.append((role, system + "\n" + prompt)); return {"orders": self.answer}

@pytest.fixture
def year(setting, monkeypatch):
    y = make(setting, monkeypatch); yield y; y.stop()
@pytest.fixture
def life(year): return Life(year)
@pytest.fixture
def model(monkeypatch): return Model(monkeypatch)

def forms(): return core.store().rows("Forms")
def go(year, day, n=1):
    """The daily job on n days from `day`."""
    for i in range(n): now = year.at((T(day) + dt.timedelta(days=i)).strftime("%Y-%m-%d")); ORD.daily(now)
    return now


# ------------------------------------------------------------------ K5: tired
@pytest.mark.parametrize("before, now, on", [(10, 4, True), (10, 5, False), (10, 7, False), (0, 0, False), (4, 10, False), (20, 13, True), (5, 0, True), (4, 0, False)])
def test_tired_is_a_fall_chance_gives_one_time_in_twenty(before, now, on):
    t = lambda k: [i < k for i in range(20)]
    r = COLD.form_tired([True] * 7 + t(before) + t(now)); assert r["on"] is on and (r["now"], r["before"], r["n"]) == (now, before, 20), r      # only the newest forty count

def test_tired_needs_forty_shorts_and_obeys_its_cell(setting):
    rs = [True] * 20 + [False] * 19; assert not COLD.form_tired(rs)["on"] and COLD.form_tired(rs + [False])["on"]
    setting("FORM_TIRED_P", "0"); assert not COLD.form_tired(rs + [False])["on"]


# ------------------------------------------------------------------ K4: what a model may invent, held by code
@pytest.mark.parametrize("o, why", [
    (order(beats=["condition", "dream", "ending"]), "unknown beat 'dream'"), (order(beats=["arrive", "hour", "next"]), "form D's checks read its own beats"), (order(label="hour"), "label"),
    (order(look="a cartoon world"), "look"), (order(TELL + " Draw it all as a cartoon."), "cartoon"), (order(TELL + " The camera flies over each place."), "camera"),
    (order("Tell it backwards."), "words"), (order(" ".join([TELL] * 3)), "words"), (order(TELL + " See https://x.example"), "plain"), ("a string", "not an order"), (order(telling=None), "words")])
def test_a_row_that_reaches_past_the_telling_is_refused_free(year, o, why): assert why in ORD.form_ok(o, "D"), ORD.form_ok(o, "D")

def test_a_clean_order_passes_and_a_copy_of_a_living_one_does_not(year):
    assert ORD.form_ok(order(), "D") == "" and ORD.form_ok(order(HOUR), "D") == ""
    core.store().append("Forms", [{"id": "T1", "form": "D", "telling": TELL, "state": "alive", "started": "2027-01-01T00:00:00Z"}])
    assert "a copy of order T1" in ORD.form_ok(order(TELL.replace("five places", "six places")), "D") and ORD.form_ok(order(HOUR), "D") == ""


# ------------------------------------------------------------------ when a trial starts
def test_ten_untested_in_a_row_start_one_trial_and_the_model_sees_numbers_only(year, life, model):
    life.run("2027-02-01", 0, 9); go(year, "2027-02-15"); assert forms() == [] and model.said == []
    life.short("2027-02-12", False); core.store().append("Premise_Bench", [{"bench_id": "B1", "premise": "a rival's own title words"}]); go(year, "2027-02-16", 3)
    t, = forms(); assert (t["state"], t["form"], t["beside"], t["telling"]) == ("trial", "D", "own", TELL) and t["started"].startswith("2027-02-16") and len(model.said) == 1
    role, words = model.said[0]; assert role == "story_order" and "@@" not in words and "<<" not in words and "0 of the newest 10" in words and "rival" not in words and "line SH" not in words

def test_a_tired_order_starts_one_and_a_steady_one_does_not(year, life, model):
    life.run("2027-01-01", 10, 20); life.run("2027-01-21", 7, 20); go(year, "2027-02-14"); assert forms() == []
    life.run("2027-02-15", 1, 20); go(year, "2027-03-10"); assert forms()[0]["state"] == "trial" and "of 20" in forms()[0]["note"]

def test_a_second_trigger_inside_ninety_days_starts_nothing_and_pays_nothing(year, life, model):
    core.store().append("Forms", [{"id": "T1", "form": "D", "telling": HOUR, "state": "rest", "started": "2027-02-01T00:00:00Z", "ended": "2027-03-01T00:00:00Z"}])
    life.run("2027-03-05", 0, 12); go(year, "2027-04-02"); assert len(forms()) == 1 and model.said == []                    # day 60
    go(year, "2027-05-03"); assert len(forms()) == 2 and len(model.said) == 1                                              # day 91

@pytest.mark.parametrize("cell, val", [("FORM_ORDERS_ON", "FALSE"), ("PAUSED", "TRUE"), ("GROWTH_ALLOWANCE_INR", "5")])
def test_switched_off_paused_or_without_room_nothing_is_asked(year, life, model, setting, cell, val):
    setting(cell, val); life.run("2027-02-01", 0, 12); go(year, "2027-02-20", 3); assert forms() == [] and model.said == []

def test_a_second_form_that_is_proven_goes_first(year, life, model, monkeypatch):
    """The learning branch's turn of the forms (coldstart.second_form) and this one never run at once: two changes, one number."""
    monkeypatch.setattr(COLD, "second_form", lambda form: "E", raising=False); monkeypatch.setattr(COLD, "form_rows", lambda form, st=None: [{}] * 4, raising=False)
    life.run("2027-02-01", 0, 12); go(year, "2027-02-20"); assert forms() == []
    monkeypatch.setattr(COLD, "form_rows", lambda form, st=None: [{}] * 10); go(year, "2027-02-21"); assert forms()[0]["state"] == "trial"

def test_a_new_look_is_refused_the_form_goes_on_and_he_reads_one_line(year, life, model):
    model.answer = [order(look="anime"), order(TELL + " The camera flies."), order(voice="a child")]
    life.run("2027-02-01", 0, 12); now = go(year, "2027-02-20", 10); r, = forms(); assert r["state"] == "refused" and len(model.said) == 1 and ORD.turn("D") == ""      # asked again after two weeks, not every day
    assert "form D goes on" in Y.line(now) and Y.line(now).count("refused") == 1
    model.answer = [order(look="anime"), order(HOUR)]; go(year, "2027-03-07"); assert [r["state"] for r in forms()] == ["refused", "trial"] and forms()[1]["telling"] == HOUR


# ------------------------------------------------------------------ the turns
def turns(year, life, n, day="2027-03-01", tested=lambda t, i: True):
    out = []
    for i in range(n):
        d = (T(day) + dt.timedelta(days=i)).strftime("%Y-%m-%d"); year.at(d); t = ORD.turn("D"); out.append(t); life.short(d, tested(t, i), t)
    return out

def trial(started="2027-02-28", tid="T1", telling=TELL, **kw): core.store().append("Forms", [dict({"id": tid, "form": "D", "telling": telling, "state": "trial", "started": z(T(started)), "beside": "own"}, **kw)])

def test_half_the_shorts_are_told_the_new_way_never_in_step_with_the_other_trial(year, life):
    """A rule on trial (the learning branch) is told to every second Short; order, own, own, order: each side of the one holds as many of either side of the other."""
    trial(); t = turns(year, life, 20); assert t.count("T1") == 10 and t[:4] == ["T1", "", "", "T1"]
    assert sum(1 for i, x in enumerate(t) if x == "T1" and i % 2 == 0) == 5

def test_a_slate_a_follow_up_and_a_push_short_take_no_turn(year, life):
    trial(); year.at("2027-03-01"); life.short("2027-03-01", True, "T1"); life.short("2027-03-01", True, sid="BRK1"); life.short("2027-03-01", True, sid="PSH1"); life.short("2027-03-01", True, slate="T1")
    assert ORD.turn("D") == "" and ORD.turn("A") == ""


# ------------------------------------------------------------------ the verdict
def test_none_of_ten_beside_three_of_ten_rests_and_may_return_once_after_half_a_year(year, life, model):
    trial(); turns(year, life, 20, tested=lambda t, i: t == "" and i in (1, 5, 9)); go(year, "2027-03-23"); r, = forms()
    assert r["state"] == "rest" and r["ended"].startswith("2027-03-23") and json.loads(r["numbers"]) == {"told": 0, "beside": 3, "n": 10} and ORD.turn("D") == ""
    assert "0 of 10" in Y.line(core.now_utc()) and "3 of 10" in Y.line(core.now_utc())
    model.answer = [order(), order(HOUR)]; life.run("2027-06-01", 0, 10); go(year, "2027-07-01"); assert forms()[1]["state"] == "trial" and len(model.said) == 1            # 100 days: not back yet, a new one is asked for
    core.store().update("Forms", "id", forms()[1]["id"], {"state": "rest", "ended": "2027-08-01T00:00:00Z"})
    life.run("2027-09-20", 0, 10); go(year, "2027-10-05"); r = forms()[0]; assert r["state"] == "trial" and r["returned"] == "YES" and len(model.said) == 1            # 196 days: it comes back, for nothing
    core.store().update("Forms", "id", "T1", {"state": "rest", "ended": "2027-11-01T00:00:00Z"}); life.run("2028-05-20", 0, 10); go(year, "2028-06-05"); assert forms()[0]["state"] == "rest"      # once

def test_the_better_order_takes_four_of_five_and_the_other_the_fifth(year, life):
    trial(); turns(year, life, 20, tested=lambda t, i: t == "T1" or i == 1); go(year, "2027-03-23"); r, = forms(); assert (r["state"], r["lead"]) == ("alive", "YES")
    t = turns(year, life, 20, "2027-03-24"); assert t.count("T1") == 16 and t[:5] == ["T1"] * 4 + [""]

def test_a_draw_leaves_the_running_order_in_front_and_both_alive(year, life):
    trial(); turns(year, life, 20, tested=lambda t, i: i in (0, 1)); go(year, "2027-03-23"); r, = forms(); assert (r["state"], r["lead"]) == ("alive", "")
    assert turns(year, life, 10, "2027-03-24").count("T1") == 2

def test_no_verdict_before_ten_of_each_are_read(year, life):
    trial(); turns(year, life, 19); go(year, "2027-03-23"); assert forms()[0]["state"] == "trial"

def test_a_trial_nobody_can_answer_ends_after_half_a_year(year, life):
    trial(); life.short("2027-03-01", True, "T1"); go(year, "2027-08-26"); assert forms()[0]["state"] == "trial"; go(year, "2027-08-31"); assert forms()[0]["state"] == "rest" and "unanswered" in forms()[0]["note"]

def test_at_most_three_live_the_weakest_makes_room_and_the_forms_own_order_always_stays(year, life, model):
    for tid, tell, k in (("T1", HOUR, 1), ("T2", TELL.replace("ranking", "list"), 6)):
        core.store().append("Forms", [{"id": tid, "form": "D", "telling": tell, "state": "alive", "started": "2026-12-20T00:00:00Z", "ended": "2026-12-28T00:00:00Z", "lead": "YES" if tid == "T2" else ""}]); life.run("2027-01-02", k, 10, tid)
    model.answer = [order("Tell it as two doors. The viewer must choose, and the label is the step he has reached. Every scene shows what this door costs him, then what the other one would have cost. "
                          "In the last scene the door closes behind him and he sees which one was the way out.")]
    life.run("2027-04-01", 0, 10, "T2"); go(year, "2027-05-01"); s = {r["id"]: r["state"] for r in forms()}; assert s == {"T1": "rest", "T2": "alive", "T3": "trial"} and forms()[2]["beside"] == "T2"


# ------------------------------------------------------------------ in the making of a Short
def test_the_order_stands_in_one_marked_place_of_the_brief_and_changes_nothing_else():
    a, b = FMT.short_brief("D", "when"), FMT.short_brief("D", "when", telling=TELL); i = b.index(FMT.TELLING); assert b[:i - 1] + b[b.index(TELL) + len(TELL):] == a and FMT.TELLING not in a
    pin = {k: "x" for k in SH.SLATE_TEXT}; assert FMT.short_brief("D", "when", fixed=pin, telling=TELL) == FMT.short_brief("D", "when", fixed=pin)      # a slate's fixed lines are told their own way

@pytest.fixture
def run(year, life, monkeypatch):
    """The Short's own run up to the first spend (the voice): what its writer was told and the row it left."""
    from whatifs import launch as LA, looks as LK, publicdoor as DOOR, notify as NT, premise as PRM
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False); monkeypatch.setattr(LA, "lock_state", lambda: "off"); monkeypatch.setattr(LK, "ready", lambda *a, **k: "")
    monkeypatch.setattr(DOOR, "may_start", lambda *a, **k: (True, "")); monkeypatch.setattr(SH, "_budget_ok", lambda *a, **k: (True, "")); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    monkeypatch.setattr(SH, "voice", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("the test stops at the first spend"))); monkeypatch.setattr(SH, "launch_slate", lambda *a, **k: [])
    said = []; real = FMT.short_brief; monkeypatch.setattr(FMT, "short_brief", lambda *a, **k: said.append(real(*a, **k)) or said[-1])
    def go(day, **kw):
        now = year.at(day); core.store().append("Premise_Bench", [{"bench_id": f"B{day}", "premise": f"What if the sea rose over your road on {T(day):%A} {day[-2:]}?", "status": "READY", "combined": 9, "added": z(now)}])
        n = len(said); SH.run(force=True, publish=False, now=now, **kw); return said[n], [r for r in core.store().rows("Specials") if r.get("kind") == "short"][-1]
    return go

def test_a_real_short_is_written_and_marked_in_the_order_whose_turn_it_is(run, life):
    trial(); b, r = run("2027-03-01"); assert TELL in b and r["telling"] == "T1", r
    b, r = run("2027-03-02"); assert TELL not in b and not r.get("telling")

def test_a_winners_follow_up_is_told_as_its_winner_was(run, life, year, monkeypatch):
    trial(state="alive", lead="YES"); year.at("2027-03-01"); w = life.short("2027-02-20", True, "T1", title="What if the sea rose?"); u = life.short("2027-02-21", True, "", title="What if the sky fell?")
    for sid, tell in ((w, True), (u, False)):
        monkeypatch.setattr(SH, "order_due", lambda now=None, sid=sid: {"video_key": sid, "premise": "What if the sea rose over your street?", "format": "D"}); b, r = run("2027-03-05"); assert (TELL in b) is tell and (r.get("telling") == "T1") is tell, r

def test_a_reading_that_fails_never_stops_a_short(year, monkeypatch):
    trial(); year.at("2027-03-01"); monkeypatch.setattr(ORD, "_rows", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("no answer"))); assert ORD.turn("D") == "" and ORD.telling("T1") == ""


# ------------------------------------------------------------------ money, page, daily job
def test_the_one_call_is_an_extra_with_its_own_line(year, life, monkeypatch):
    line = [l for l in CG.lines("org") if l["key"] == "story_order"][0]; assert 0 < line["inr"] <= 10 and line["calls"] == {"text:story_order": 1} and "story_order" in CG.OVERHEAD
    life.run("2027-02-01", 0, 12); rows = []; real = M.ask
    def ask(role, *a, **k): rows.append((role, M._cost_role(role))); return real(role, *a, **k)
    monkeypatch.setattr(M, "ask", ask); go(year, "2027-02-20"); assert rows == [("story_order", "optimizer:story_order")] and forms()[0]["state"] == "trial"      # the offline answer passes form_ok; the row counts as a growth extra without a cell of his

def test_the_daily_learning_job_runs_it(year, monkeypatch):
    from whatifs import manage as MG
    seen = []; monkeypatch.setattr(ORD, "daily", lambda *a, **k: seen.append(1)); year.at("2027-02-20"); MG.learn(); assert seen == [1]

def test_his_line_counts_the_living_orders(year, life):
    now = year.at("2027-03-20"); assert "Story orders alive: 1." in Y.line(now)
    trial(); life.short("2027-03-01", True, "T1"); assert "Story orders alive: 1; one more is on trial (1 of 10 and 0 of 10 Shorts read)." in Y.line(year.at("2027-03-20"))
