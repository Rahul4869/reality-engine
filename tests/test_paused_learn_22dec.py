"""22 Dec 2026: the daily learning job paid for AI while the channel was PAUSED (his cost log: Rs 5 to 77 a day from 16 to 22 December). Paused = no paid call of
its own; the free readings go on; what was skipped is not marked done, so it runs by itself after his Resume."""
import datetime as dt
import sys
import pytest
import time_machine
from whatifs import core, cli, fakes as FK, models as M

SUNDAY = dt.datetime(2026, 12, 20, 15, 0, tzinfo=dt.timezone.utc)      # the weekly steps are due too
ASKERS = ("research_synth", "outlier_video", "technique_intake", "rnd_research", "board", "premise_bank")      # who asked in this job on 22 Dec 2026, paused (measured with the code before)

def _learn(monkeypatch, seen):
    real = FK.fake_reply
    monkeypatch.setattr(FK, "fake_reply", lambda k, p, *a, **kw: (seen.append(k), real(k, p, *a, **kw))[1])
    monkeypatch.setattr(M, "_LEARN_SAID", set(), raising=False)
    monkeypatch.setitem(core.JOB, "name", "job"); monkeypatch.setattr(sys, "argv", ["cli", "learn"]); cli.main()

def test_paused_the_whole_learning_job_asks_nothing_paid_and_after_resume_it_all_runs(monkeypatch, setting):
    seen = []; setting("PAUSED", "TRUE")
    with time_machine.travel(SUNDAY, tick=True): _learn(monkeypatch, seen)
    assert seen == []
    st = core.store(); runs = {(r["dept"], r["trigger"]): r["status"] for r in st.rows("Sessions")}
    assert runs[("D2", "daily")] == "ok" and runs[("D10", "daily")] == "ok" and runs[("D5", "rescue")] == "ok"      # the free part of the job ran
    assert not st.rows("Outlier_Lab")      # no video is filed as seen that nobody watched
    setting("PAUSED", "FALSE")
    with time_machine.travel(SUNDAY + dt.timedelta(hours=2), tick=True): _learn(monkeypatch, seen)      # his Resume, the same day: nothing was stamped as done
    assert [k for k in ASKERS if k not in seen] == []

def test_the_free_readings_go_on_while_paused(monkeypatch, setting):
    from whatifs import smallwatch as SWT, brain as BRN, observatory as OBS, demand as DMD, caretaker as CTK, scoreboard as SB
    ran = []; setting("PAUSED", "TRUE")
    for mod, name in ((SWT, "purge"), (SWT, "run"), (OBS, "purge"), (DMD, "run"), (BRN, "daily"), (SB, "keep"), (CTK, "backup"), (CTK, "backup_proof")):
        monkeypatch.setattr(mod, name, lambda *a, _n=f"{mod.__name__}.{name}", **k: ran.append(_n))
    with time_machine.travel(SUNDAY, tick=True): _learn(monkeypatch, [])
    assert sorted(set(ran)) == sorted(["whatifs.smallwatch.purge", "whatifs.smallwatch.run", "whatifs.observatory.purge", "whatifs.demand.run", "whatifs.brain.daily",
                                       "whatifs.scoreboard.keep", "whatifs.caretaker.backup", "whatifs.caretaker.backup_proof"])

@pytest.mark.parametrize("door,shut", [
    (lambda: M.ask("flash", "s", "p", fake_key="research_synth"), "raises"), (lambda: M.ask_batch("premise_bank", "s", "p", fake_key="premise_bank"), "raises"),
    (lambda: M.ask_watch("critic", "s", "p", []), "raises"), (lambda: M.ask_vision("s", "p", []), None), (lambda: M.ask_video("s", "p", "https://www.youtube.com/watch?v=x"), None),
    (lambda: M.ask_sheet("s", "p", "https://www.youtube.com/watch?v=x"), (None, 0.0))])
def test_every_ai_door_is_shut_to_the_paused_learning_job_and_to_no_other(monkeypatch, setting, door, shut):
    """The lock behind the quiet skips: a step written later, that forgets the pause, still pays nothing."""
    asked = []; real = FK.fake_reply
    monkeypatch.setattr(FK, "fake_reply", lambda k, p, *a, **kw: (asked.append(k), real(k, p, *a, **kw))[1])
    monkeypatch.setattr(FK, "fake_sheet", lambda *a: (asked.append("sheet"), "{}")[1]); monkeypatch.setattr(FK, "fake_watch", lambda *a, **k: (asked.append("watch"), "{}")[1])
    monkeypatch.setitem(core.JOB, "name", "learn"); setting("PAUSED", "TRUE")
    if shut == "raises":
        with pytest.raises(M.LearnPaused): door()
    else: assert door() == shut
    assert asked == []
    for job, pause in (("learn", "FALSE"), ("special", "TRUE"), ("tick", "TRUE")):      # running: open. Paused: his chat, his trial and the tick are not the learning job's calls
        monkeypatch.setitem(core.JOB, "name", job); setting("PAUSED", pause); n = len(asked); door(); assert len(asked) == n + 1, (job, pause)

def test_the_steps_that_stamp_their_day_or_month_do_not_stamp_it_while_paused(monkeypatch, setting):
    """A refused call would use up the audit's tries of the month, retire a strategy with nothing in its place, or close the day for viewers' questions."""
    from whatifs import insights as INS, premise as PR, manage as MNG
    from whatifs.org import risk as RK, audit as AUD, learning as LRN
    monkeypatch.setitem(core.JOB, "name", "learn"); setting("PAUSED", "TRUE")
    for k in ("PREMORTEM_ON", "AUDITOR_ON", "OPTIMIZER_ON", "COMMENT_MINING_ON", "COMMENT_AI_DRAFTS_ON"): setting(k, "TRUE")
    st = core.store(); st.append("Comment_Queue", [{"comment_id": "c1", "kind": "question", "status": "QUEUED", "text": "What if the moon was gone for a day?"}])
    for i in range(3): st.append("Strategies", [{"dimension": "zz", "name": f"s{i}", "definition": "d", "status": "ACTIVE", "plays": 9, "score_sum": 9 * (0.1 if i == 0 else 0.9), "score_n": 9}])
    before = {k: core.S(k) for k in ("COMMENT_MINING_DAY", "COMMENT_DRAFTS_DAY", "PREMORTEM_MONTH")}; dec = len(st.rows("Decisions"))
    assert INS.mine_comments() == 0 and INS.ai_drafts() == 0 and PR.regenerate_bank() == 0
    assert RK.premortem() is None and AUD.run() is None and LRN.optimize() == []; MNG._evolve()
    assert {k: core.S(k) for k in before} == before and len(st.rows("Decisions")) == dec
    assert [r["status"] for r in st.rows("Strategies") if r["dimension"] == "zz"] == ["ACTIVE"] * 3


def test_the_two_wires_every_paid_question_leaves_by_are_shut_too(monkeypatch, setting):
    """The drift book's looks and a group's warm-up call go straight to the wire, past the doors above (found 22 Dec 2026 by a second, whole search)."""
    went = []
    class R: status_code = 200; text = "{}"; headers = {}
    monkeypatch.setattr(M.requests, "post", lambda url, **k: went.append(url) or R()); monkeypatch.setattr(FK.FAKE_ANTHROPIC, "post", lambda *a: went.append("claude") or R())
    wires = (lambda: M._post({}, {}), lambda: M._gemini("gem_flash", "s", "p", 1, 0.0, False, False))
    monkeypatch.setitem(core.JOB, "name", "learn"); setting("PAUSED", "TRUE")
    for w in wires:
        with pytest.raises(M.LearnPaused): w()
    assert went == []
    for job, pause in (("learn", "FALSE"), ("special", "TRUE")):
        monkeypatch.setitem(core.JOB, "name", job); setting("PAUSED", pause); n = len(went)
        for w in wires:
            try: w()
            except M.LearnPaused: raise
            except Exception: pass      # an empty answer is no reply: only that the call left matters here
        assert len(went) >= n + 2, (job, pause)

def test_the_weekly_look_at_the_search_tool_waits_for_his_resume_and_is_never_called_blind(monkeypatch, setting):
    from whatifs import drift as DR
    asked = []; monkeypatch.setattr(DR, "_ask_search", lambda tool: asked.append(tool) or (500, "down"))
    row = next(r for r in DR.BOOK if r["probe"] in ("probe_search_tool", DR.probe_search_tool)); monkeypatch.setattr(DR, "BOOK", [row])
    for k in ("DRIFT_ON", "DRIFT_PROBES_ON", "PAUSED"): setting(k, "TRUE")
    monkeypatch.setitem(core.JOB, "name", "learn"); was = DR._state()
    assert DR.run(row["when"]) == [] and asked == [] and DR._state() == was      # nothing asked, nothing written: it is still due
    setting("PAUSED", "FALSE"); DR.run(row["when"]); assert len(asked) == 1 and row["id"] in DR._state()
