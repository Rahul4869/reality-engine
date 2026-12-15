"""JOB 24 (the desk, 15 Dec 2026): a second reading of the commits of 15 Dec. A1 - the writer's later rounds are paid only through the Short's money
door; A2 - a repair road (the writer's round, the opening retry, the gate mend, the ear rewrite) starts only when its measured time still leaves
MAKE_MIN minutes of the job for the make; A3 - the features these commits touch, played together. No keys, no network: fake mode."""
import types
from whatifs import core
from tests.test_qc_mend_15dec import _a, _writer, _keys, _short, _specials, _ep, MOON, T0


def _clock(monkeypatch, step_s):
    """Every reading of the Short's monotonic clock moves `step_s` seconds on: each measured writer call and road takes `step_s` seconds."""
    from whatifs import shorts2 as SH
    t = [0.0]
    def mono(): t[0] += step_s; return t[0]
    monkeypatch.setattr(SH, "time", types.SimpleNamespace(monotonic=mono))
    monkeypatch.setattr(SH, "_ROAD_S", {}); monkeypatch.setattr(SH, "_ASK_S", {})


# ---------------------------------------------------------------- A1: the writer's later rounds ask the money door
def test_a1_a_refused_door_stops_the_writers_later_rounds_and_nothing_of_them_is_paid(monkeypatch):
    """BROKEN (77ec094): rounds 2 and 3 of the writer's fix were paid with no door. MENDED: each round from the second asks the Short's own door with
    one writer call; refused = the rounds stop, one line says why, the script as it stands goes on."""
    from whatifs import shorts2 as SH
    spy = _writer(monkeypatch, _a(1), fixes=[_a(1), _a()]); asked = []
    monkeypatch.setattr(SH, "_budget_ok", lambda est: (asked.append(est), (False, "Rs 3 left after this"))[1]); monkeypatch.setattr(SH, "_ASK_S", {})
    lines = []; real_log = SH.log; monkeypatch.setattr(SH, "log", lambda m, *a, **k: (lines.append(str(m)), real_log(m, *a, **k))[1])
    sc = SH.write({"premise": MOON}, "A", "question", "SHA1", [])
    assert _keys(spy).count("short_fix") == 1 and asked == [core.S("SHORT_VARIANT_EST_INR", float)], (_keys(spy), asked)
    assert sc["_write"]["left"] == 1 and [l for l in lines if "round 2 of the writer's fix is not paid - the month's money refused it" in l and "Rs 3 left" in l], lines
    assert [l for l in lines if "the writer's fix ran 1 round(s) of at most 3" in l], lines


def test_a1_an_open_door_lets_the_rounds_run_and_a_breakout_short_asks_the_winners_part(monkeypatch):
    """The door open: rounds 2 and 3 run as before (each asked once). A breakout Short (brk) asks governor.extras_allowed with its kind, never the
    long slots' reserve rule."""
    from whatifs import shorts2 as SH, governor as G
    spy = _writer(monkeypatch, _a(1), fixes=[_a(1), _a(1), _a()]); asked = []; kinds = []
    monkeypatch.setattr(SH, "_budget_ok", lambda est: (asked.append(est), (True, ""))[1]); monkeypatch.setattr(SH, "_ASK_S", {})
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind=None: (kinds.append((est, kind)), (True, ""))[1])
    SH.write({"premise": MOON}, "A", "question", "SHA1B", [])
    assert _keys(spy).count("short_fix") == 3 and len(asked) == 2 and not kinds, (asked, kinds)


def test_a1_a_breakout_shorts_rounds_ask_the_winners_part(monkeypatch):
    from whatifs import shorts2 as SH, governor as G
    spy = _writer(monkeypatch, _a(1), fixes=[_a(1), _a()]); asked = []; kinds = []
    monkeypatch.setattr(SH, "_budget_ok", lambda est: (asked.append(est), (True, ""))[1]); monkeypatch.setattr(SH, "_ASK_S", {})
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind=None: (kinds.append((est, kind)), (True, ""))[1])
    SH.write({"premise": MOON}, "A", "question", "BRK202612030600", [], brk=True)
    assert _keys(spy).count("short_fix") == 2 and not asked and [k for _, k in kinds] == ["breakout"], kinds


# ---------------------------------------------------------------- A2: a repair road starts only when its time still leaves MAKE_MIN for the make
def test_a2_too_little_time_left_skips_the_gate_mend_and_pays_no_voice_for_it(monkeypatch):
    """BROKEN: the repair roads before make() had no clock; the pre-make check then threw away every voice already paid (FAILED time). MENDED: with
    21 minutes left and a road measured at 2 minutes (and the writer's call at 2), a mend would leave under MAKE_MIN (20): it is not tried, no voice is
    paid for it, the Short is held for the gate's own reason as before, one line says why. The writer's later rounds are not tried either."""
    from whatifs import shorts2 as SH
    spy = _short(monkeypatch, _a(1), fixes=[_a(1)], mends=[_a()]); ep = _ep(); _clock(monkeypatch, 120.0)
    monkeypatch.setattr(SH, "time_left_min", lambda: 21.0)
    r = SH.run(force=True, now=T0)
    assert r["held"] and r["failed"] == ["short_story"] and spy["voices"] == [("voice", "")] and "short_gate_mend" not in _keys(spy), (r, spy["voices"])
    assert _keys(spy).count("short_fix") == 1 and [x["status"] for x in _specials(ep)] == ["HELD (short_story)"]
    assert [l for l in spy["log"] if "its gate mend 1 is not tried" in l and f"less than {SH.MAKE_MIN} minutes" in l], spy["log"]
    assert [l for l in spy["log"] if "round 2 of the writer's fix is not tried - too little of the job's time" in l], spy["log"]


def test_a2_enough_time_left_runs_the_mend_as_before(monkeypatch):
    """The same Short with 50 minutes left: the writer's rounds and the gate mend run as before, and the mended Short reaches its pictures."""
    from whatifs import shorts2 as SH
    spy = _short(monkeypatch, _a(1), fixes=[_a(1)], mends=[_a()]); _clock(monkeypatch, 120.0)
    monkeypatch.setattr(SH, "time_left_min", lambda: 50.0)
    r = SH.run(force=True, now=T0)
    assert spy["gates"] == [("short", ["short_story"]), ("short", [])] and spy["paid"] == ["still"] and _keys(spy).count("short_fix") == 3, (spy["gates"], r)


def test_a2_the_opening_retry_and_the_ear_rewrite_ask_the_clock_too(monkeypatch):
    """_road_fits is asked before each opening retry and before the ear's rewrite: too little time = not tried (the hold or the first version as
    before); no clock (a laptop, a test) = tried as before."""
    from whatifs import shorts2 as SH
    monkeypatch.setattr(SH, "_ROAD_S", {"SHX": 120.0}); monkeypatch.setattr(SH, "_ASK_S", {"SHX": 120.0})
    monkeypatch.setattr(SH, "time_left_min", lambda: 23.9); assert SH._road_fits("SHX", "opening retry 1") is False
    monkeypatch.setattr(SH, "time_left_min", lambda: 24.0); assert SH._road_fits("SHX", "opening retry 1") is True
    monkeypatch.setattr(SH, "time_left_min", lambda: None); assert SH._road_fits("SHX", "ear rewrite") is True
    calls = []
    monkeypatch.setattr(SH, "_road_fits", lambda ep, what: (calls.append(what), False)[1])
    monkeypatch.setattr(SH, "_open_retry_once", lambda *a: (_ for _ in ()).throw(AssertionError("paid")))
    monkeypatch.setattr(SH, "_OPEN_RETRIED", set(), raising=False); core.set_setting("SHORT_OPEN_RETRY_ON", "TRUE")
    g = {"ok": False, "failed": [("short_open", "late")]}
    assert SH._open_retry({}, {}, {}, g, "SHX", "A", "q", [], ".", {"premise": MOON}, False)[3] is g and calls == ["opening retry 1"]


# ---------------------------------------------------------------- A3: the features these commits touch, played together
def test_a3_opening_retry_then_gate_mend_each_keeps_its_own_once(monkeypatch):
    """A hold for short_open alone is the opening retry's; when its road comes back held for another check the gate mend takes it, once per id."""
    from whatifs import shorts2 as SH
    g = {"ok": False, "failed": [("short_open", "late")]}
    monkeypatch.setattr(SH, "_GATE_MENDED", set(), raising=False); core.set_setting("SHORT_GATE_MEND_ON", "TRUE")
    seen = []; monkeypatch.setattr(SH, "_gate_mend_once", lambda *a: (seen.append(a[-1]), None)[1])
    assert SH._gate_mend({}, {}, {}, g, "SHY", "A", "q", [], ".", {"premise": MOON}, False)[3] is g and seen == []          # short_open alone: never the gate mend's
    g2 = {"ok": False, "failed": [("short_open", "late"), ("short_story", "scene 1")]}
    SH._gate_mend({}, {}, {}, g2, "SHY", "A", "q", [], ".", {"premise": MOON}, False); assert seen == [1]


def test_a3_the_ear_hears_only_a_passed_short_once(monkeypatch):
    """After a gate mend the ear hears the mended Short only when the gate passed it, and only once per id (_EAR_HEARD)."""
    from whatifs import shorts2 as SH, stranger as STRG
    heard = []; monkeypatch.setattr(STRG, "hear", lambda *a, **k: (heard.append(1), {"status": "pass"})[1]); monkeypatch.setattr(SH, "_EAR_HEARD", set())
    held = {"ok": False, "failed": [("short_story", "x")]}; ok = {"ok": True, "failed": []}
    SH._ear({}, {"wav": "x"}, {}, held, "SHZ", "A", "q", [], ".", {"premise": MOON}, False, {}); assert heard == []
    SH._ear({}, {"wav": "x"}, {}, ok, "SHZ", "A", "q", [], ".", {"premise": MOON}, False, {}); SH._ear({}, {"wav": "x"}, {}, ok, "SHZ", "A", "q", [], ".", {"premise": MOON}, False, {})
    assert heard == [1]


def test_a3_a_file_held_short_counts_as_kept_for_the_stop_and_lost_for_the_make_up(monkeypatch):
    """LOST SHORT with the stop after Shorts held in a row: a FILE_HELD Short is kept (_kept, the stop counts it) and lost (_file_held, the make-up
    counts it) - never made for the month's count."""
    from whatifs import shorts2 as SH
    r = {"id": "SHF", "status": "FILE_HELD (short_scenes)", "file": "drive:abc", "sec": 30}
    monkeypatch.setattr(SH, "_made", lambda x: True)
    assert SH._kept(r) and SH._file_held(r) and not SH._file_held(dict(r, status="HELD (short_look)"))


def test_a3_every_new_door_charges_a_push_or_breakout_short_to_its_own_part(monkeypatch):
    """The push's and the follow-up's Shorts (PSH, BRK ids) are charged to their own part by every door these commits added: push.kind names it."""
    from whatifs import push as PU
    assert PU.kind("BRK202612030600") == "breakout" and PU.kind(PU.EP_PREFIX + "202612030600") != PU.kind("SH202612030600")
