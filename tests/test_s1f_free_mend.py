"""JOB 34 fault 4 (REPORT_JOB_34, FOR THE DESK 1; help desk 3, 19 Dec: "fix the check, not the test"). Since T10 (job 26) the free check holds a
script with a TEXT fault before any voice, so the QC mend of 15 Dec never reached it: a Short one rewrite could mend was thrown away, and the five
gate-mend tests of tests/test_qc_mend_15dec.py were green only because their setup set the free check aside. Now the free check's text hold is
mended THERE, before the voice (shorts2._free_mend): these tests run the REAL free check. Fake mode, no keys, no network."""
from whatifs import core
from tests.test_qc_mend_15dec import _a, _short, _specials, _ep, _keys, MOON, T0

STORY = "scene(s) 1 do not show the subject 'a tiny moon'"


def test_a_text_fault_the_free_check_finds_is_mended_before_the_voice_and_the_short_is_made(monkeypatch):
    """The 14 Dec Short (scene 1 does not show the subject) still fails after the writer's fix rounds: the REAL free check holds it before any voice,
    the writer mends exactly the check's words (one rewrite, marked GATE_MEND), the free checks pass, and only then is the ONE voice paid; the short
    gate passes at once and the pictures are reached. No voice was paid for the faulty script."""
    from whatifs import shorts2 as SH
    spy = _short(monkeypatch, _a(1), fixes=[_a(1)], mends=[_a()]); ep = _ep()
    r = SH.run(force=True, now=T0)
    assert spy["voices"] == [("voice", "")], spy["voices"]                                       # the spy sees every contract run: the free check's text-only ones too
    assert spy["gates"] == [("short", ["short_story"]), ("short", []), ("short", []), ("short", [])], spy["gates"]      # free: held; free after the mend; the last free stop; the short gate after the voice
    assert spy["paid"] == ["still"] and r["ok"] is False and "picture paid" in r["why"], r
    assert _keys(spy).count("short_gate_mend") == 1 and {k: m for k, m, e in spy["asks"] if e == ep}["short_gate_mend"] == SH.GATE_MEND
    p = spy["prompts"]["short_gate_mend"][0]
    assert "A FREE CHECK HELD THIS SHORT BEFORE ITS VOICE (mend 1 of 2)" in p and "- short_story: " in p and STORY in p and p.startswith("PREMISE: " + MOON)
    said = [l for l in spy["log"] if "and the free checks ran again" in l]
    assert said == [f"Short {ep}: held by a free check before its voice (short_story), so the writer mended exactly that (try 1 of 2) and the free checks ran again -> passed"], spy["log"]
    assert len(_specials(ep)) == 1


def test_switched_off_the_free_check_holds_as_before_and_nothing_is_paid(monkeypatch):
    """SHORT_GATE_MEND_ON FALSE: T10's road - held before the voice, no mend, no voice, no picture."""
    from whatifs import shorts2 as SH
    spy = _short(monkeypatch, _a(1), fixes=[_a(1)], mends=[_a()], on="FALSE"); ep = _ep()
    r = SH.run(force=True, now=T0)
    assert r["held"] and r["failed"] == ["short_story"] and "short_gate_mend" not in _keys(spy), r
    assert spy["voices"] == [] and spy["gates"] == [("short", ["short_story"])] and spy["paid"] == [] and [x["status"] for x in _specials(ep)] == ["HELD (short_story)"]


def test_the_money_door_refusing_the_mend_holds_the_short_with_one_line_and_nothing_more_paid(monkeypatch):
    from whatifs import shorts2 as SH
    spy = _short(monkeypatch, _a(1), fixes=[_a(1)], mends=[_a()], money=lambda n: (n == 1, "Rs 10 left after this, Rs 900 kept for 1 long slot(s)")); ep = _ep()      # the Short's own door says yes; the mend's says no
    r = SH.run(force=True, now=T0)
    assert r["held"] and r["failed"] == ["short_story"] and "short_gate_mend" not in _keys(spy) and spy["voices"] == [] and spy["paid"] == [] and len(spy["money"]) == 3 and spy["money"][-1] > spy["money"][0], (r, spy["money"])      # the mend's door: the rewrite plus the whole road still to buy
    assert [l for l in spy["log"] if "the month's money refused the mend" in l and "Rs 900 kept" in l], spy["log"]
    assert [x["status"] for x in _specials(ep)] == ["HELD (short_story)"]


def test_tries_used_up_hold_the_short_once_with_the_newest_reason_and_no_voice(monkeypatch):
    """Both rewrites still fail (the second for another scene): held ONCE (one Specials row) with the newest words; two mends; no voice, no picture."""
    from whatifs import shorts2 as SH
    spy = _short(monkeypatch, _a(1), fixes=[_a(1)], mends=[_a(1), _a(2)]); ep = _ep()
    r = SH.run(force=True, now=T0)
    assert r["held"] and r["failed"] == ["short_story"] and _keys(spy).count("short_gate_mend") == 2 == SH.GATE_MEND_TRIES, r
    assert spy["voices"] == [] and spy["paid"] == [] and [x["status"] for x in _specials(ep)] == ["HELD (short_story)"] and len(spy["gates"]) == 3
    assert "scene(s) 2 do not show the subject" in [l for l in spy["log"] if "(try 2 of 2)" in l][0]
    assert "mend 2 of 2" in spy["prompts"]["short_gate_mend"][1]


def test_a_stop_no_rewrite_can_mend_is_never_mended(monkeypatch):
    """The clock, his pause, the topic gate and a process check (short_contract) are never sent to the writer: the hold comes back as it was."""
    from whatifs import shorts2 as SH, models as M
    asked = []; monkeypatch.setattr(M, "ask", lambda *a, **k: asked.append(a) or {})
    core.set_setting("SHORT_GATE_MEND_ON", "TRUE"); sc = _a(1)
    for held in ([("time", "t")], [("paused", "p")], [("topic_gate", "g")], [("topic_void", "v")], [("short_story", "s"), ("short_contract", "c")]):
        spent = []
        assert SH._free_mend(sc, held, "SHFM1", "A", "question", [], {"premise": MOON}, None, spent) == (sc, held) and spent == []
    assert asked == []
