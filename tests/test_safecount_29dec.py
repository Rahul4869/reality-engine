"""M15b: a film made of safe shots is a slideshow and is never public. After both tries the safe shots are counted: at most one
in twelve, none in the first 30 seconds, no two side by side. Else the missing shots alone are asked once more on the next working
day, and a film that still fails gives way. Never longer than three days. Offline: fake asks, no key, no net."""
import copy, datetime as dt, json
import pytest
import time_machine
from whatifs import comicfilm as CF, comicwrite as CW, core, paintfilm as PF, paintplan as PP
from tests.test_painted_audit_3 import painted      # noqa: F401 (fixture)

UTC = dt.timezone.utc
FRIDAY = dt.datetime(2026, 12, 25, 10, 0, tzinfo=UTC)      # 15:30 in India
MONDAY = dt.datetime(2026, 12, 28, 1, 0, tzinfo=UTC)       # Monday 06:30 in India
NAMES = ["ana_stand", "ana_kneel", "ana_lift", "ana_rest"]


def _shot(i, **more):
    return dict({"n": i, "lines": [i], "t0": (i - 1) * 6.0, "t1": i * 6.0, "secs": 6.0, "camera": ["push", "pull", "still"][i % 3], "hits": [],
                 "layers": [{"piece": "sky", "cover": True}, {"poses": [NAMES[i % 4], NAMES[(i + 1) % 4]], "when": [0, 3]}]}, **more)


def _film(n=14):
    script = {"drawer": "stage", "rows": [], "lines": [{"who": "Ana", "place": "yard", "say": "I keep the gate open."} for _ in range(n)],
              "painted": {"sheets": [{"id": "ana", "kind": "figure", "of": "ana", "ready": True, "fields": [{"name": x, "text": x} for x in NAMES]}],
                          "fields": {x: {"pic": x + ".png"} for x in NAMES}}}
    return script, {"clock": [(i * 6.0, (i + 1) * 6.0) for i in range(n)], "seconds": n * 6.0}


class Planner:
    """The first planning gives safe shots at the lines named; the later ask (the missing shots alone) is answered by `later`."""
    def __init__(self, monkeypatch, safe, later="good", n=14):
        self.first, self.asked, self.prompts, self.later = 0, 0, [], later
        def shots(*a, **k):
            self.first += 1
            return [_shot(i, safe=True) if i in safe else _shot(i) for i in range(1, n + 1)]
        monkeypatch.setattr(PP, "shots", shots)
        self.safe = sorted(safe)

    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step=""):
        self.asked += 1
        self.prompts.append(prompt)
        if isinstance(self.later, BaseException):
            raise self.later
        return {"shots": [_shot(i) for i in self.safe]} if self.later == "good" else self.later


def _go(p, script, v, tmp_path, ask, when):
    with time_machine.travel(when, tick=False):
        try:
            PF.prepare(p, script, v, str(tmp_path), ask=ask)
            return "ready"
        except CF.GiveWay:
            return "gives way"
        except CF.Waits:
            return "waits"


@pytest.mark.parametrize("n, safe, ends", [(14, set(), "ready"), (14, {8}, "ready"), (14, {2}, "waits"), (14, {8, 11}, "waits"),
                                           (24, {8, 14}, "ready"), (24, {8, 9}, "waits"), (24, {8, 12, 16}, "waits"), (11, {8}, "waits")])
def test_the_count_is_one_in_twelve_none_early_none_side_by_side(painted, monkeypatch, tmp_path, n, safe, ends):
    script, v = _film(n)
    assert _go(painted, script, v, tmp_path, Planner(monkeypatch, safe, n=n), FRIDAY) == ends


def test_a_shot_the_answer_cost_counts_like_any_other(painted, monkeypatch, tmp_path):
    script, v = _film()
    ask = Planner(monkeypatch, {2})
    monkeypatch.setattr(PP, "shots", lambda *a, **k: [_shot(i, safe=True, noted=True) if i == 2 else _shot(i) for i in range(1, 15)])
    assert _go(painted, script, v, tmp_path, ask, FRIDAY) == "waits"


def test_it_waits_for_the_next_working_day_and_buys_nothing_meanwhile(painted, monkeypatch, tmp_path):
    script, v = _film()
    ask = Planner(monkeypatch, {2})
    bought = []
    monkeypatch.setattr(CF, "_pays", lambda p, what, *a: bought.append(what))
    assert _go(painted, script, v, tmp_path, ask, FRIDAY) == "waits"
    assert painted["after"] == "2026-12-27T18:30:00Z"      # Monday 00:00 in India
    assert not script["painted"]["plans"]
    before = len(bought)
    assert _go(painted, script, v, tmp_path, ask, FRIDAY + dt.timedelta(days=1)) == "waits"
    assert ask.asked == 0 and ask.first == 1 and len(bought) == before and painted["after"] == "2026-12-27T18:30:00Z"


def test_then_the_missing_shots_alone_are_asked_once(painted, monkeypatch, tmp_path):
    script, v = _film()
    ask = Planner(monkeypatch, {2, 9})
    assert _go(painted, script, v, tmp_path, ask, FRIDAY) == "waits"
    assert _go(painted, script, v, tmp_path, ask, MONDAY) == "ready"
    assert ask.asked == 1 and ask.first == 1
    asked = ask.prompts[0].split("THE MISSING SHOTS")[1]
    assert "shot 2: line 2, t0 6 to t1 12" in asked and "shot 9: line 9" in asked and "shot 3:" not in asked
    assert '"line": 3' not in ask.prompts[0] and '"line": 2' in ask.prompts[0]
    assert script["painted"]["safe"] == [] and script["painted"]["shots"][1]["layers"][1]["poses"] == ["ana_lift", "ana_rest"]


@pytest.mark.parametrize("later", ["no json", {"shots": []}, {"shots": [_shot(2, layers=[{"place": "nowhere"}])]}])
def test_still_failing_after_that_ask_the_film_gives_way(painted, monkeypatch, tmp_path, later):
    script, v = _film()
    ask = Planner(monkeypatch, {2}, later=later)
    assert _go(painted, script, v, tmp_path, ask, FRIDAY) == "waits"
    assert _go(painted, script, v, tmp_path, ask, MONDAY) == "gives way" and ask.asked == 1


def test_never_longer_than_three_days(painted, monkeypatch, tmp_path):
    script, v = _film()
    ask = Planner(monkeypatch, {2})
    assert _go(painted, script, v, tmp_path, ask, FRIDAY) == "waits"
    assert _go(painted, script, v, tmp_path, ask, FRIDAY + dt.timedelta(days=4)) == "gives way" and ask.asked == 0


@pytest.mark.parametrize("why", [CW.Held("money: no room"), CW.Away("503")])
def test_money_or_a_silent_service_waits_only_inside_the_three_days(painted, monkeypatch, tmp_path, why):
    script, v = _film()
    ask = Planner(monkeypatch, {2}, later=why)
    tuesday = dt.datetime(2026, 12, 23, 1, 0, tzinfo=UTC)      # Wednesday
    assert _go(painted, script, v, tmp_path, ask, tuesday) == "waits"
    assert _go(painted, script, v, tmp_path, ask, tuesday + dt.timedelta(days=1)) == "waits" and ask.asked == 1
    assert _go(painted, script, v, tmp_path, ask, tuesday + dt.timedelta(days=3)) == "gives way" and ask.asked == 2


# ------------------------------------------------------------------ a killed job
def test_shots_cut_short_by_a_killed_job_are_asked_once_more(painted, monkeypatch, tmp_path):
    script, v = _film()
    ask = Planner(monkeypatch, set())
    painted["painted_lost"] = ["ask-shots"]
    assert _go(painted, script, v, tmp_path, ask, FRIDAY) == "ready" and ask.first == 1      # RULES 30 (M16, and M4 before it): a paid call of a killed job is asked once more, each answered part kept
    assert not script["painted"]["safe"]


def test_a_missing_shots_ask_cut_short_is_not_asked_twice(painted, monkeypatch, tmp_path):
    class Killed(BaseException):
        pass
    script, v = _film()
    ask = Planner(monkeypatch, {2}, later=Killed())
    assert _go(painted, script, v, tmp_path, ask, FRIDAY) == "waits"
    with pytest.raises(Killed):
        _go(painted, script, v, tmp_path, ask, MONDAY)
    assert painted["out"] == "paint-ask-missing" and painted["safe_wait"]["asked"] is True
    assert _go(painted, script, v, tmp_path, ask, MONDAY + dt.timedelta(hours=3)) == "gives way" and ask.asked == 1


def _sheet_answer():
    return {"sheets": [{"id": "fig_ana", "kind": "figure", "of": "ana", "look": "Ana in red",
                        "fields": [{"name": x, "text": x + " seen from the side"} for x in NAMES]}]}


@pytest.mark.parametrize("kept", [True, False])
def test_sheets_cut_short_by_a_killed_job_are_read_free_or_made_plain(painted, monkeypatch, tmp_path, kept):
    script, v = _film()
    script["painted"] = {"sheets": [], "fields": {}, "shots": [], "plans": []}
    painted["painted_lost"] = ["ask-sheets"]
    painted["id"] = f"SCAUDIT{int(kept)}"      # each case its own work folder: one must never read the other's kept answer
    if kept:      # the answer reached the film's work folder before the job died
        CW.Book(painted["id"]).get(PP.SHEETS_STEP, CW.Purse(painted["id"], spent=lambda e: 0, keep=0, stop=1e9), lambda: PP._norm_sheets(_sheet_answer()["sheets"]))
    else:      # RULES 30: after one kill the ask goes out once more (the test after this one); here it did, and that job was killed too
        painted["asked_again"] = [f"paint-ask-sheets@{CF._of(painted)}"]
    asked = []

    class Stop(BaseException):
        pass

    def stop(*a, **k):
        raise Stop()
    from whatifs import paintbuy as PB
    monkeypatch.setattr(PB, "sheet_ready", stop)
    monkeypatch.setattr(PB, "buy_sheet", stop)
    monkeypatch.setattr(CF, "_pays", lambda *a: None)
    with pytest.raises(Stop):
        PF.prepare(painted, script, v, str(tmp_path), ask=lambda *a, **k: asked.append(1))
    ids = [s["id"] for s in script["painted"]["sheets"]]
    assert not asked and (ids == ["fig_ana"] if kept else ids == ["plain figure ana", "plain place yard"])


def test_a_sheet_ask_lost_with_one_killed_job_goes_out_once_more(painted, monkeypatch, tmp_path):
    script, v = _film(); script["painted"] = {"sheets": [], "fields": {}, "shots": [], "plans": []}
    painted["painted_lost"] = ["ask-sheets"]; painted["id"] = "SCAUDIT2"; asked = []
    monkeypatch.setattr(CF, "_pays", lambda *a: None)
    def ask(*a, **k):
        asked.append(1); raise RuntimeError("the model is silent")
    with pytest.raises(Exception): PF.prepare(painted, script, v, str(tmp_path), ask=ask)
    assert asked and "ask-sheets" not in painted["painted_lost"] and painted["asked_again"] == [f"paint-ask-sheets@{CF._of(painted)}"]


# ------------------------------------------------------------------ no other door for a safe shot
def test_a_mend_never_takes_a_safe_shot(painted, monkeypatch):
    script, v = _film()
    script["painted"].update(shots=[_shot(i) for i in range(1, 15)], plans=[{} for _ in range(14)])
    monkeypatch.setattr(CF, "_pays", lambda *a: None)
    monkeypatch.setattr(PP, "shots", lambda *a, **k: [_shot(i, camera="lean", safe=True) for i in range(1, 15)])
    assert PF.replan(painted, script, [2], v=v) == [] and painted["mend_not_taken"] == [3]


def test_the_drawing_gate_ends_in_giving_way(painted):
    with pytest.raises(CF.Waits):
        PF._safe_stop(painted, "safe_draws", [3])
    with pytest.raises(CF.GiveWay):
        PF._safe_stop(painted, "safe_draws", [3])


@pytest.mark.parametrize("where", ["_fits_redraw", "_viewer"])
def test_a_mend_that_draws_safe_shots_is_not_swallowed(monkeypatch, painted, tmp_path, where):
    from whatifs import viewer as VW
    monkeypatch.setattr(PF, "is_painted", lambda s: True)
    monkeypatch.setattr(CF, "_pays", lambda *a: None)
    monkeypatch.setattr(CF, "_redraw_room", lambda *a: True)
    monkeypatch.setattr(CF, "mend", lambda p, script, ev, wd: script["painted"].update(shots=["new"]))
    monkeypatch.setattr(VW, "rounds", lambda: 2)
    monkeypatch.setattr(PP, "fits_on", lambda: True)

    def film(*a, **k):
        raise CF.GiveWay("safe shots")
    monkeypatch.setattr(PF, "film", film)
    script = {"misfits": [{"row": 0, "why": "x"}], "painted": {"shots": [], "plans": []}, "rows": []}
    with pytest.raises(CF.GiveWay):
        if where == "_fits_redraw":
            CF._fits_redraw(painted, script, {}, {"seconds": 500.0}, str(tmp_path), {})
        else:
            monkeypatch.setattr(VW, "on", lambda: True)
            monkeypatch.setattr(CF, "_viewer_stage_mend", lambda *a: [], raising=False)
            CF._viewer(painted, script, {"seconds": 500.0, "clock": []}, str(tmp_path),
                       measure=lambda *a, **k: {"mend": [{"rows": [0], "why": "empty"}], "back": [], "lame": []})


# ------------------------------------------------------------------ giving way
def test_the_idea_goes_back_the_next_one_starts_and_one_line_is_sent(setting, monkeypatch):
    from whatifs import notify as NT, setplan as SPL, storyshort as ST
    now = dt.datetime(2026, 12, 29, 9, 0, tzinfo=UTC)
    sent = []
    monkeypatch.setattr(NT, "send", lambda kind, text, **k: sent.append((kind, text)))
    monkeypatch.setattr(CF, "room", lambda now: True)

    def film(p, wd, when, have=None):
        raise CF.GiveWay("its pictures are not finished")
    monkeypatch.setattr(CF, "make", film)
    with time_machine.travel(now, tick=False):
        for i, title in enumerate(("First Title", "Second Title")):
            SPL._row(CF.IDEA, f"idea{i}", now + dt.timedelta(seconds=i), title=title, json=SPL._js({"title": title, "wish": "w", "state": "waiting"}))
        first = CF.begin(now)
        got = CF._film(now, True)
        assert got["gave_way"] and got["id"] == first["id"]
        assert [r["short_id"].split(":")[0] for r, _d in CF.papers() if r["id"] == first["id"]] == ["gaveway"]
        assert [r["id"] for r, _d in CF.ideas(now)] == []                            # one waits for its film now, the other is back but not for today
        assert CF.current()["idea"] == "idea1"
        assert [r["id"] for r, _d in CF.ideas(now + dt.timedelta(days=1))] == ["idea0"]
    assert len(sent) == 1 and "\n" not in sent[0][1] and "Title" not in sent[0][1]


# ------------------------------------------------------------------ the second answer's merge (an M15 fault this count brought to light)
def test_a_second_answer_that_gives_the_whole_list_again_stands_as_it_is():
    from whatifs import paintform as PFo
    s = lambda n, a, b, line: {"n": n, "t0": a, "t1": b, "lines": [line]}
    first = [s(1, 0, 6, 1), s(2, 6, 12, 2), s(3, 12, 6, 2), s(4, 12, 18, 3)]      # one shot ends before it begins
    assert PFo.merge_clock(first, copy.deepcopy(first)) == first
    assert PFo.merge_clock(first, [s(3, 6, 12, 2)]) == [first[0], s(3, 6, 12, 2), first[3]]


def test_a_second_answer_a_little_too_long_does_not_take_its_neighbour():
    from whatifs import paintform as PFo
    s = lambda n, a, b: {"n": n, "t0": a, "t1": b, "lines": [n]}
    assert PFo.merge_clock([s(1, 0, 6), s(2, 6, 12), s(3, 12, 18)], [s(2, 6, 12.4)]) == [s(1, 0, 6), s(2, 6, 12.4), s(3, 12, 18)]


def test_a_second_answer_numbered_afresh_takes_no_good_shot():
    from whatifs import paintform as PFo
    s = lambda n, a, b: {"n": n, "t0": a, "t1": b, "lines": [n]}
    got = PFo.merge_clock([s(1, 0, 6), s(2, 6, 12), s(3, 12, 18)], [s(1, 12, 18)])
    assert [(x["t0"], x["n"]) for x in got] == [(0, 1), (6, 2), (12, 1)]


@pytest.mark.parametrize("gone", [CW.Away("503"), RuntimeError("connection reset")])
def test_a_whole_film_of_missing_shots_is_asked_in_parts(setting, gone):
    import re
    setting("PAINTED_ON", "TRUE")
    script, v = _film(90)
    rows = PF.paper_shots(script, v)
    old = [_shot(i, safe=True) for i in range(1, 91)]
    asked = []

    def ask(role, prompt, system="", max_tokens=0, episode=None, step=""):
        ns = [int(n) for n in re.findall(r"shot (\d+): line", prompt)]
        asked.append(len(ns))
        if len(asked) == 3:
            raise gone
        return {"shots": [_shot(n) for n in ns]}
    got = PP.shots_missing(rows, script["painted"]["sheets"], old, list(range(90)), None, ask, clock=v["clock"])
    assert asked == [PP.PART_LINES, PP.PART_LINES, 10] and sorted(got) == list(range(80))      # what was answered is kept


# ------------------------------------------------------------------ a shot that cannot be planned is safe, and is counted
def _unplannable(monkeypatch):
    real = PP.plan

    def plan(shot, files, sheets_list=None):
        if shot.get("broken"):
            raise ValueError("cannot be planned")
        return real(shot, files, sheets_list)
    monkeypatch.setattr(PP, "plan", plan)


def test_a_shot_that_cannot_be_planned_is_counted_though_its_line_speaks(painted, monkeypatch, tmp_path):
    _unplannable(monkeypatch)
    script, v = _film()
    monkeypatch.setattr(PP, "shots", lambda *a, **k: [_shot(i, broken=True) if i == 2 else _shot(i) for i in range(1, 15)])
    assert _go(painted, script, v, tmp_path, None, FRIDAY) == "waits" and script["painted"]["safe"] == [1]


def test_a_mend_whose_new_shot_cannot_be_planned_is_not_taken(painted, monkeypatch):
    _unplannable(monkeypatch)
    script, v = _film()
    script["painted"].update(shots=[_shot(i) for i in range(1, 15)], plans=[{} for _ in range(14)])
    monkeypatch.setattr(CF, "_pays", lambda *a: None)
    monkeypatch.setattr(PP, "shots", lambda *a, **k: [_shot(i, camera="lean", broken=True) for i in range(1, 15)])
    assert PF.replan(painted, script, [2], v=v) == [] and script["painted"]["plans"][2] == {}
