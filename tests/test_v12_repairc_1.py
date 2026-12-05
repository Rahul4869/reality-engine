"""v12 B7c step 1 (issue 52) - the second ask: a judged creative run none of whose citations is found in its final answer asks its own model ONCE
more to quote that answer, through the same doorway as its first call, before the citation gate can hold the video. Only a quote code finds counts;
a second miss, an empty list or a failed call hold exactly as before. No wall clock is read: every module the tests reach reads ONE fixed clock and
the ids come from a counter (CR-B7c 7); the loop is switched on by the fixture."""
import datetime as dt, itertools, sys
import pytest
from whatifs import core, models as M, fakes as FK, costguard as CG
from whatifs.org import palace as P, registry as REG, runner as RUN, wraps as WR, cite as CITE, canon as CANON

MIN = dt.timedelta(minutes=1)
NOW = dt.datetime(2026, 10, 5, 6, 0, tzinfo=dt.timezone.utc)      # CR-B7c 7: the ONE clock of these tests, fixed
_N = itertools.count(1)
def st(): return core.store()
def EP(k=0): return "EP" + (NOW - dt.timedelta(days=1) + (next(_N) + k) * MIN).strftime("%Y%m%d%H%M")      # ids from a counter, born before NOW
def DRAFT(): return "DRAFT" + (NOW - dt.timedelta(days=1) + next(_N) * MIN).strftime("%Y%m%d%H%M")

def _clock(monkeypatch, t):
    """CR-B7c 7: ONE clock for every module the tests reach - core's `now_utc` and each whatifs module's imported copy read `t`."""
    def fixed(): return t
    fixed.b7c_wall = getattr(core.now_utc, "b7c_wall", core.now_utc)
    for name, mod in list(sys.modules.items()):
        f = getattr(mod, "now_utc", None) if name == "whatifs" or name.startswith("whatifs.") else None
        if f is not None and (f is fixed.b7c_wall or hasattr(f, "b7c_wall")): monkeypatch.setattr(mod, "now_utc", fixed)

def _wall_back():
    """A module first imported during a test took the fixed clock from core: it gets the wall clock back, so no later test inherits a frozen one."""
    for name, mod in list(sys.modules.items()):
        f = getattr(mod, "now_utc", None) if name == "whatifs" or name.startswith("whatifs.") else None
        if hasattr(f, "b7c_wall"): setattr(mod, "now_utc", f.b7c_wall)
def row(dept, trig, ep): return CITE._latest(st().rows("Sessions"), dept, trig, ep)
def act(r): return CITE._receipt(r, "ACT")

@pytest.fixture(autouse=True)
def _loop(monkeypatch):
    core.set_setting("ORG_SINCE", "2026-01-01T00:00:00Z")          # every episode id of these tests is born under the organisation
    core.set_setting("REPAIR_LOOP_ON", "TRUE")                     # the older suite runs with the loop off (conftest OLD_REPAIR)
    _clock(monkeypatch, NOW)
    yield
    _wall_back()

def room_fn(b):
    spine = M.ask("showrunner", "SHOWRUNNER RULES", "Choose the case.", fake_key="showrunner")
    bible = M.ask("bible", "BIBLE RULES", "Write the bible.", fake_key="bible")
    script = M.ask("writer", "WRITER RULES", "Write the narration.", fake_key="writer")
    return {"spine": spine, "bible": bible, "script": script}

def creative_episode(ep):
    room = RUN.work("D4", "write", ep, room_fn, measure=WR.m_room)
    RUN.work("D5", "package", ep, lambda b: M.ask("packager", "PACKAGER RULES", "Package.", fake_key="packager"), measure=WR.m_pkg)
    RUN.work("D6", "plan", ep, lambda b: M.ask("director", "DIRECTOR RULES", "Shot list.", fake_key="director").get("shots", []), measure=WR.m_shots)
    CANON.record(ep, room, RUN.last_session("D4", "write", ep))
    return room

def d5(ep, n=1):
    """One D5 'package' run whose act makes `n` packager calls; (its ACT receipt, the output it ended with)."""
    got = {}
    def fn(b):
        for i in range(n): got["o"] = M.ask("packager", "PACKAGER RULES", f"Package {i}.", fake_key="packager")
        return got["o"]
    RUN.work("D5", "package", ep, fn, measure=WR.m_pkg)
    return act(row("D5", "package", ep)), got["o"]

def miss(monkeypatch, second="found", first=None, seen=None):
    """The packager's first answers cite nothing that is found; the second ask (its system starts with AGAIN_SYS) is answered by the compliant
    offline model ('found'), uncited ('miss'), or by a function of (res, system). Every other call cites as the offline model does."""
    real = FK.fake_cite
    def stub(res, system):
        s = str(system or "")
        if CITE.AGAIN_SYS[:10] in s:
            if seen is not None: seen.append(s)
            return real(res, system) if second == "found" else (res if second == "miss" else second(res, system))
        if isinstance(res, dict) and res.get("titles"): return first(res, system) if first else res
        return real(res, system)
    monkeypatch.setattr(FK, "fake_cite", stub)

def d5_problems(ep): return [p for p in CITE.episode_issues(ep, "cited")["problems"] if p.startswith("D5 'package'")]

def test_a_miss_is_asked_once_more_and_the_quote_is_found(monkeypatch):
    ep = EP(); miss(monkeypatch); creative_episode(ep)
    a = act(row("D5", "package", ep))
    assert a["applied"] and a.get("again") == 1
    assert d5_problems(ep) == []

def test_a_run_with_nothing_citable_is_never_asked(monkeypatch):
    monkeypatch.setattr(P, "is_limit", lambda r: True)              # a playbook of LIMIT lines only: nothing can be cited
    seen = []; miss(monkeypatch, seen=seen); a, _o = d5(EP())
    assert a["citable"] == 0 and seen == [] and a["model_calls"] == 1 and "again" not in a

def test_the_second_ask_shows_the_final_answer_word_for_word(monkeypatch):
    real_reply = FK.fake_reply; prompts = []
    def spy(key, prompt):
        if key == "cite_again": prompts.append(prompt)
        return real_reply(key, prompt)
    monkeypatch.setattr(FK, "fake_reply", spy)
    miss(monkeypatch); _a, o = d5(EP())
    text = CITE.flat(o)
    assert text.strip() and len(prompts) == 1 and prompts[0].startswith(CITE.AGAIN) and prompts[0].endswith(text)

@pytest.mark.parametrize("cell", ["CITE_AGAIN_ON", "REPAIR_LOOP_ON"])
def test_off_no_second_ask(monkeypatch, cell):
    core.set_setting(cell, "FALSE")
    seen = []; miss(monkeypatch, seen=seen); a, _o = d5(EP())
    assert seen == [] and a["model_calls"] == 1 and "again" not in a and not a["applied"]

def test_still_a_miss_is_asked_once_never_twice_and_the_gate_holds_as_before(monkeypatch):
    ep = EP(); seen = []; miss(monkeypatch, second="miss", seen=seen); creative_episode(ep)
    a = act(row("D5", "package", ep))
    assert len(seen) == 1 and not a["applied"] and a.get("again") == 1
    assert d5_problems(ep) and "no verified citation" in d5_problems(ep)[0]

def test_the_second_asks_citations_are_read_first_past_sixty_old_ones(monkeypatch):
    def twenty(res, system):
        ids = [i for i, _s, _t in FK._PB_LINE.findall(str(system))]
        return dict(res, applied_items=[{"id": ids[k % len(ids)], "where": f"words this packager never wrote in any answer number {k}"} for k in range(CITE.MAX_CITES)])
    miss(monkeypatch, first=twenty); a, _o = d5(EP(), n=3)
    assert a["cited"] > CITE.MAX_CITES * 3 and a["applied"] and a.get("again") == 1

def test_the_found_quote_is_on_the_receipt_as_applied(monkeypatch):
    miss(monkeypatch); a, o = d5(EP())
    where = {c["id"]: c["where"] for c in a["citations"]}
    assert a["applied"] and all(where.get(i) and CITE.found(where[i], CITE.tokens(CITE.flat(o))) for i in a["applied"])

def test_the_second_ask_carries_the_playbook_and_its_cost_is_the_runs(monkeypatch):
    real_ask = M.ask
    def paid(*a, **k):                                               # CR-B7c 8 (b): the second ask costs Rs 2.50, through the cost taps every paid call reaches
        out = real_ask(*a, **k)
        if k.get("fake_key") == "cite_again":
            for tap in list(core.COST_TAPS): tap(2.5, "test", "cite_again")
        return out
    monkeypatch.setattr(M, "ask", paid)
    a0, _o = d5(EP())                                                # a clean run: one call, nothing asked again
    seen = []; miss(monkeypatch, seen=seen); a1, _o = d5(EP(1))
    assert a0["model_calls"] == 1 and "again" not in a0
    assert len(seen) == 1 and "PALACE CITATIONS" in seen[0] and a1["model_calls"] == a0["model_calls"] + 1
    assert a1["cost_inr"] == round(a0["cost_inr"] + 2.5, 2) and a1["cost_inr"] > a0["cost_inr"]      # the run's own cost carries its second ask

def test_the_receipt_says_a_second_ask_was_made(monkeypatch):
    miss(monkeypatch, second="miss"); a, _o = d5(EP())
    assert a["again"] == 1

def test_the_checks_words_say_a_second_ask_was_made(monkeypatch):
    ep = EP(); miss(monkeypatch, second="miss"); creative_episode(ep)
    ps = d5_problems(ep)
    assert ps and "no verified citation" in ps[0] and ps[0].endswith(" after a second ask")

def test_a_run_no_gate_judges_is_never_asked(monkeypatch):
    monkeypatch.setattr(REG, "CREATIVE_RUNS", (("D4", "write"), ("D6", "plan")))     # D5 'package' stays a prompt-mode run that no gate judges
    seen = []; miss(monkeypatch, seen=seen); a, _o = d5(EP())
    assert a["citable"] > 0 and seen == [] and a["model_calls"] == 1 and "again" not in a

def test_a_draft_no_gate_judges_is_never_asked_though_every_citation_missed(monkeypatch):
    real = CITE.verify
    def none_found(*a, **k):                                         # CR-B7c 3: every citation of every run is "not found"
        r = real(*a, **k); return r if r is None else dict(r, verified=[])
    monkeypatch.setattr(CITE, "verify", none_found)
    seen = []; miss(monkeypatch, seen=seen)
    d = DRAFT(); RUN.work("D4", "draft", d, room_fn, measure=WR.m_room)
    a = act(row("D4", "draft", d))
    assert a["citable"] > 0 and seen == [] and "again" not in a       # D4 'draft' is a prompt run that no gate judges (REG.CREATIVE_RUNS)
    ep = EP(); RUN.work("D4", "write", ep, room_fn, measure=WR.m_room)
    assert len(seen) == 1 and act(row("D4", "write", ep)).get("again") == 1      # the department's judged run IS asked

def test_the_second_ask_has_its_line_in_the_cost_model():
    long_ = {x["key"]: x for x in CG.lines("long")}
    assert long_["cite_again"]["n"] == len(REG.CREATIVE_RUNS) == 3 and long_["cite_again"]["unit_inr"] == core.S("PRICE_CITE_AGAIN_INR", float) == 6.0      # RULINGS_U3e 4
    assert {x["key"]: x for x in CG.lines("ladder")}["cite_again"]["n"] == long_["cite_again"]["n"] and long_["cite_again"]["calls"] == {t: None for t in CG.TEXT}
    assert "cite_again" in {x["key"] for x in CG.lines("ladder")} and "cite_again" not in {x["key"] for x in CG.lines("short", fmt="S1")}
    core.set_setting("REPAIR_LOOP_ON", "FALSE")
    assert "cite_again" not in {x["key"] for x in CG.lines("long")}

def test_an_adopted_draft_is_never_asked_again(monkeypatch):
    d = DRAFT()
    room = RUN.work("D4", "draft", d, room_fn, measure=WR.m_room); sid = RUN.last_session("D4", "draft", d)
    seen = []; miss(monkeypatch, seen=seen)
    ep = EP(); RUN.work("D4", "write", ep, lambda b: dict(room, script="A different narration, none of the draft's own lines are kept in it at all."), measure=WR.m_room, adopt=sid)
    a = act(row("D4", "write", ep))
    assert a["adopted"] == str(sid) and seen == [] and "again" not in a

def test_a_ghost_in_the_second_ask_is_never_counted(monkeypatch):
    ghost = "PI-00000000AA"
    miss(monkeypatch, second=lambda res, system: dict(res, applied_items=[{"id": ghost, "where": " ".join(str(res.get("answer") or "").split()[:10])}]))
    a, _o = d5(EP())
    assert a.get("again") == 1 and not a["applied"] and ghost in a["ghost"]

def test_a_failed_second_ask_holds_as_before_and_is_logged(monkeypatch):
    real_reply = FK.fake_reply; logs = []
    def boom(key, prompt):
        if key == "cite_again": raise RuntimeError("the model is away")
        return real_reply(key, prompt)
    monkeypatch.setattr(FK, "fake_reply", boom)
    real_log = RUN.log
    monkeypatch.setattr(RUN, "log", lambda msg, *a, **k: (logs.append(str(msg)), real_log(msg, *a, **k))[1])
    miss(monkeypatch); a, _o = d5(EP())
    assert a["ok"] and "again" not in a and not a["applied"] and RUN._ACTIVE == []      # CR-B7c 5: an ask that raised is no second ask; 8 (e): nothing is left on the taps' stack
    assert any("the second ask for citations failed" in m for m in logs)

def test_a_second_ask_that_raised_or_never_ran_is_not_called_one(monkeypatch):
    real_reply = FK.fake_reply
    def boom(key, prompt):
        if key == "cite_again": raise RuntimeError("the model is away")
        return real_reply(key, prompt)
    monkeypatch.setattr(FK, "fake_reply", boom)
    ep = EP(); miss(monkeypatch); creative_episode(ep)
    ps = d5_problems(ep)
    assert ps and "no verified citation" in ps[0] and not ps[0].endswith(" after a second ask")      # CR-B7c 5: the hold he reads never says a second ask was made
    class NoKey: spec = {}; cites = []
    assert RUN._cite_again(NoKey(), "an answer", "") == -1                                          # no key task: the ask never ran
