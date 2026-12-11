"""ROLES B1 (his item 636): no meeting holds a video. A gate row about a meeting, a cadence or a record (cell GATE_RECORD_ROWS) never holds or
fails a video - its FAIL is written N/A with its words and the pipeline does the duty itself; the rows about what went INTO the video
(palace_injected, canon_in_brief) stay, are judged before the voice is paid and repair themselves once before they may hold (cell
PRE_VOICE_CHECK_ON). Every check of what a viewer gets is untouched. Each rule is proven with its cell on and with the old value (old bytes)."""
from whatifs import core, contract as CON, shorts2 as SH2

RECORD = ("council_held", "strategy_live", "research_cadence", "learning_due", "dept_contract", "decisions_executed", "takeaways_written", "palace_cited", "short_contract")

def _fail(why): return lambda ctx: (CON.FAIL, why)
def _pass(ctx): return (CON.PASS, "fine")

def _features(monkeypatch, rows):
    monkeypatch.setattr(CON, "FEATURES", [(fid, stage, probe, "promise of " + fid) for fid, stage, probe in rows])

def test_the_shipped_cell_names_the_record_rows_and_never_a_row_about_the_video():
    names = [x.strip() for x in core.DEFAULTS["GATE_RECORD_ROWS"][0].split(",")]
    assert tuple(names) == RECORD
    ids = {f[0] for f in CON.FEATURES}
    assert set(names) <= ids                                                          # no name the gate does not know
    assert not {"palace_injected", "canon_in_brief"} & set(names)                     # what went INTO the video stays a hold
    assert not [n for n in names if n.startswith(("viewer_", "look_")) or n in ("short_look", "short_moving", "short_first", "breakout_bar")]

def test_a_record_row_that_fails_holds_no_long_video_and_is_written_as_a_record(monkeypatch):
    core.set_setting("GATE_RECORD_ROWS", core.DEFAULTS["GATE_RECORD_ROWS"][0])
    _features(monkeypatch, [("council_held", "script", _fail("the Council is 9 days late")), ("strategy_live", "script", _fail("stale 40 h")),
                            ("viewer_promise", "script", _pass)])
    g = CON.run("script", {}, "EPB1A")
    assert g["ok"] and g["failed"] == []
    st = {r["feature"]: (r["status"], r["evidence"]) for r in g["rows"]}
    assert st["council_held"][0] == CON.NA and st["council_held"][1].startswith(CON.RECORD_NOTE) and "9 days late" in st["council_held"][1]
    assert st["strategy_live"][0] == CON.NA and st["viewer_promise"][0] == CON.PASS
    assert CON.failed(g["rows"]) == []                                                # clear_to_post's one expression sees no failure either

def test_a_check_of_what_the_viewer_gets_still_holds_beside_a_record_row(monkeypatch):
    core.set_setting("GATE_RECORD_ROWS", core.DEFAULTS["GATE_RECORD_ROWS"][0])
    _features(monkeypatch, [("takeaways_written", "final", _fail("a takeaway is missing")), ("viewer_floor", "final", _fail("the first minute lost")),
                            ("palace_injected", "final", _fail("the playbook never entered the prompt"))])
    g = CON.run("final", {}, "EPB1B")
    assert not g["ok"] and [f for f, _ in g["failed"]] == ["viewer_floor", "palace_injected"]

def test_the_old_value_holds_the_video_on_a_record_row_as_before(monkeypatch):
    core.set_setting("GATE_RECORD_ROWS", "")
    _features(monkeypatch, [("council_held", "script", _fail("the Council is 9 days late"))])
    g = CON.run("script", {}, "EPB1C")
    assert not g["ok"] and g["failed"] == [("council_held", "the Council is 9 days late")] and g["rows"][0]["status"] == CON.FAIL

def test_the_shorts_gate_carries_one_such_row_and_it_steps_aside_the_same_way(monkeypatch):
    core.set_setting("GATE_RECORD_ROWS", core.DEFAULTS["GATE_RECORD_ROWS"][0])
    shorts = [f[0] for f in CON.FEATURES if f[1] in ("short", "short_file")]
    assert [f for f in shorts if f in RECORD] == ["short_contract"]                   # the one record row of a Short's two gates
    _features(monkeypatch, [("short_contract", "short", _fail("Sound's run wrote no takeaway")), ("short_open", "short", _pass)])
    g = CON.run("short", {}, "SHB1D")
    assert g["ok"] and g["rows"][0]["status"] == CON.NA
    gf = {"ok": True, "failed": [], "rows": [{"feature": "short_moving", "status": CON.PASS, "evidence": "moves"}]}
    assert SH2._not_checked((g, gf)) == ""                                            # a record is no check of the Short: his silence still posts it
    core.set_setting("GATE_RECORD_ROWS", "")
    g0 = CON.run("short", {}, "SHB1E")
    assert not g0["ok"] and g0["failed"][0][0] == "short_contract"

# ------------------------------------------------------------------ before the voice: what went INTO the video
import inspect
from whatifs import episode as EPI, models as M
from whatifs.org import repairs as RP, runner as RUN, wraps as WR, cite as CITE

def _room(b):
    return {"spine": M.ask("showrunner", "SHOWRUNNER RULES", "Choose the case.", fake_key="showrunner"), "bible": M.ask("bible", "BIBLE RULES", "Write the bible.", fake_key="bible"),
            "script": M.ask("writer", "WRITER RULES", "Write the narration.", fake_key="writer")}

def test_before_the_voice_only_the_writers_run_is_judged_never_the_runs_that_come_after_it():
    core.set_setting("ORG_SINCE", "2026-01-01T00:00:00Z")
    ep = "EP" + core.now_utc().strftime("%Y%m%d%H%M")
    RUN.work("D4", "write", ep, _room, measure=WR.m_room)
    whole = CITE.episode_issues(ep, "injected")["problems"]
    assert any("D5 'package' never ran" in p for p in whole)                         # the whole check, before the packager ran
    assert CITE.episode_issues(ep, "injected", only=("D4",))["problems"] == []        # the writer's own run, judged alone
    core.set_setting("PRE_VOICE_CHECK_ON", "TRUE")
    assert [f for f, _ in RP.pre_voice_issues(ep, "no callback here", None)] in ([], ["canon_in_brief"])      # palace_injected never fails for a run that comes after the voice

def _issues(seq, seen):
    def f(ep, script, fmt=None):
        seen.append(script); return seq.pop(0) if seq else []
    return f

def test_a_failing_row_repairs_itself_once_with_the_writer_once_more_before_any_voice(monkeypatch):
    core.set_setting("PRE_VOICE_CHECK_ON", "TRUE")
    seen, calls = [], []
    monkeypatch.setattr(RP, "pre_voice_issues", _issues([[("canon_in_brief", "the continuity debt was not paid")], [("canon_in_brief", "x")], []], seen))
    def rewrite(): calls.append(1); return {"script": {"script": "second script with the callback"}}
    out = RP.before_voice("EPB1F", {"format": "F2"}, {"script": {"script": "first script"}}, None, rewrite)
    assert calls == [1] and out["script"]["script"] == "second script with the callback" and seen[-1] == "second script with the callback"

def test_the_repair_is_never_made_twice_and_what_still_fails_goes_on_to_the_gate(monkeypatch):
    core.set_setting("PRE_VOICE_CHECK_ON", "TRUE")
    seen, calls = [], []
    bad = [("palace_injected", "D4 'write' ran in 'brief' mode")]
    monkeypatch.setattr(RP, "pre_voice_issues", _issues([bad, bad, bad, bad], seen))
    out = RP.before_voice("EPB1G", {}, {"script": {"script": "one"}}, None, lambda: calls.append(1) or {"script": {"script": "two"}})
    assert calls == [1] and out["script"]["script"] == "two"                          # one writer's run more, never a second; no raise: the gate holds it with his card

def test_his_approved_draft_a_launch_pair_video_and_a_bad_bible_are_never_rewritten(monkeypatch):
    core.set_setting("PRE_VOICE_CHECK_ON", "TRUE")
    for took, d, why in ((("draft", {}), {}, "the continuity debt was not paid"), (None, {"salvo": {"role": "flagship"}}, "the continuity debt was not paid"),
                         (None, {}, "the character bible is unsafe: Nana has no voice")):
        calls = []
        monkeypatch.setattr(RP, "pre_voice_issues", _issues([[("canon_in_brief", why)]] * 3, []))
        room = {"script": {"script": "kept"}}
        assert RP.before_voice("EPB1H", d, room, took, lambda: calls.append(1)) is room and calls == []

def test_the_old_value_judges_nothing_before_the_voice(monkeypatch):
    core.set_setting("PRE_VOICE_CHECK_ON", "FALSE")
    asked = []
    monkeypatch.setattr(RP, "pre_voice_issues", lambda *a, **k: asked.append(1) or [("canon_in_brief", "x")])
    room = {"script": {"script": "as before"}}
    assert RP.before_voice("EPB1I", {}, room, None, lambda: asked.append("paid")) is room and asked == []

def test_production_asks_before_the_voice_is_paid():
    src = inspect.getsource(EPI._stage_plan)
    assert src.index("room = RP.before_voice(ep, d, room, took") < src.index('vo = ORG.work("D7", "voice"') and src.index('CANON.record(ep, room') < src.index("RP.before_voice")
