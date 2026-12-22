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
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est), (False, "Rs 3 left after this"))[1]); monkeypatch.setattr(SH, "_ASK_S", {})      # desk A3: the stand-in takes the run's day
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
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est), (True, ""))[1]); monkeypatch.setattr(SH, "_ASK_S", {})      # desk A3: the stand-in takes the run's day
    monkeypatch.setattr(G, "extras_allowed", lambda est, kind=None: (kinds.append((est, kind)), (True, ""))[1])
    SH.write({"premise": MOON}, "A", "question", "SHA1B", [])
    assert _keys(spy).count("short_fix") == 3 and len(asked) == 2 and not kinds, (asked, kinds)


def test_a1_a_breakout_shorts_rounds_ask_the_winners_part(monkeypatch):
    from whatifs import shorts2 as SH, governor as G
    spy = _writer(monkeypatch, _a(1), fixes=[_a(1), _a()]); asked = []; kinds = []
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est), (True, ""))[1]); monkeypatch.setattr(SH, "_ASK_S", {})      # desk A3: the stand-in takes the run's day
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
    from whatifs import shorthook as SHH
    monkeypatch.setattr(SHH, "free_text", lambda *a, **k: [])            # T10 (job 26): the free check would hold this script before any voice (its own tests: test_m_t10_free_first.py); this test is about the gate mend's clock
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
    from whatifs import shorthook as SHH
    monkeypatch.setattr(SHH, "free_text", lambda *a, **k: [])            # T10 (job 26): the free check would hold this script before any voice (its own tests: test_m_t10_free_first.py); this test is about the gate mend's clock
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


# ---------------------------------------------------------------- B: a Short held at its finished file is mended before it is kept (FILE MEND)
def _made_short(monkeypatch, setting, looks, fmt="A"):
    """A whole offline Short of `fmt` to its finished file; the stranger's looks are `looks` in order (the last again). Spies: every picture's seed
    and words, every clip's picture, the log."""
    from tests.conftest import OLD_CLIPS, OLD_MOTION
    from tests.test_v12_ladder import _quiet, _bench
    from whatifs import shorts2 as SH, stranger as STRG, media as MD
    for k in list(OLD_CLIPS) + list(OLD_MOTION): setting(k, core.DEFAULTS[k][0])
    _quiet(monkeypatch); _bench(MOON); setting("SHORT_FORMAT_FORCE", fmt)
    monkeypatch.setattr(SH, "_FILE_MENDED", set()); monkeypatch.setattr(SH, "_ROAD_S", {}); monkeypatch.setattr(SH, "_ASK_S", {})
    spy = {"stills": [], "clips": [], "looks": 0, "log": []}
    def look(*a, **k):
        spy["looks"] += 1; return looks[min(spy["looks"], len(looks)) - 1]
    monkeypatch.setattr(STRG, "look", look)
    real_still, real_anim = MD.still, MD.animate
    monkeypatch.setattr(MD, "still", lambda prompt, path, ep, seed=None, **k: (spy["stills"].append((str(seed), prompt)), real_still(prompt, path, ep, seed=seed, **k))[1])
    monkeypatch.setattr(MD, "animate", lambda u, img, prompt, path, ep, **k: (spy["clips"].append(path), real_anim(u, img, prompt, path, ep, **k))[1])
    real_log = SH.log; monkeypatch.setattr(SH, "log", lambda m, *a, **k: (spy["log"].append(str(m)), real_log(m, *a, **k))[1])
    return spy


FAIL = {"status": "fail", "why": "3 scenes do not show what the voice says (at most 1); the first scene shows a deformed face or hand or garbled text",
        "line": "a stranger missed three scenes", "answer": {"about": "a tiny moon", "mismatch": [2, 3, 4], "defects": [1]}}
PASS = {"status": "pass", "why": "", "line": "a stranger got it", "answer": {"about": "a tiny moon", "mismatch": [], "defects": []}}


def test_b_a_file_held_short_has_its_named_scenes_made_again_and_goes_on(monkeypatch, setting):
    """BROKEN (15 Dec): the Short was made, every clip paid, then kept for three scenes that did not show the voice's words and a deformed first
    picture - no re-make, a lost place. MENDED: the scenes the stranger named are made again once (new pictures told what was missed, their clips),
    every other picture and clip is kept as paid, the film is judged again and passes; nothing is kept."""
    from whatifs import shorts2 as SH
    spy = _made_short(monkeypatch, setting, [FAIL, PASS])
    r = SH.run(force=True, publish=False, now=T0); ep = r["id"]
    row = _specials(ep)[0]
    assert r.get("ok") and not str(row["status"]).startswith("FILE_HELD") and spy["looks"] == 2, (row["status"], spy["looks"])
    again = [(sd, p) for sd, p in spy["stills"] if sd.endswith("|file")]
    shots = {int(sd.split("|")[1]) for sd, _ in again}
    assert len(shots) >= 4 and 0 in shots and all(SH.PICTURE_NOT_SHOWN.split("{")[0].strip() in p for sd, p in again if int(sd.split("|")[1]) != 0), again
    assert SH.PICTURE_NOT_CLEAN.strip() in dict(again)[f"{ep}|0|file"]
    first = [sd for sd, _ in spy["stills"] if not sd.endswith("|file") and "|eye" not in sd and "|light" not in sd]
    assert len(spy["stills"]) - len(again) >= len(first) and len([c for c in spy["clips"]]) <= 2 * len(set(spy["clips"]))      # each clip bought at most twice: once, and once if its scene was made again
    marks = {x.get("role", "").split(":")[0] for x in core.store().rows("Cost_Log") if x.get("episode_id") == ep}
    assert SH.FILE_MEND in marks, marks
    assert [l for l in spy["log"] if "held at its finished file (short_stranger) - shot(s)" in l] and [l for l in spy["log"] if "after its file mend the gate of the finished file passed it" in l]


def test_b_a_file_mend_that_fails_is_held_once_with_the_newest_reason_and_never_mended_twice(monkeypatch, setting):
    """The failed repair played to the end: the scenes are made again, the stranger still misses them - the Short is FILE_HELD once (one row, one
    special_held card as before), the make-up counts its place lost, and a second run of the same id is not mended again."""
    from whatifs import shorts2 as SH, makeup as MK
    spy = _made_short(monkeypatch, setting, [FAIL])
    r = SH.run(force=True, publish=False, now=T0); ep = r["id"]
    rows = _specials(ep)
    assert len(rows) == 1 and rows[0]["status"] == "FILE_HELD (short_stranger)" and spy["looks"] == 2 and SH._file_held(rows[0]), rows
    assert ep in SH._FILE_MENDED and SH._file_mend({}, {}, {}, ep, ".", False, {"ok": False, "failed": [("short_stranger", "x")]}, FAIL, "A") is None
    assert [l for l in spy["log"] if "after its file mend the gate of the finished file still holds it: short_stranger" in l], spy["log"][-8:]


def test_b_a_file_hold_a_scene_remake_cannot_mend_or_a_refused_door_is_held_as_before(monkeypatch, setting):
    """Only the stranger's named scenes are mended: a hold that includes another check, a look with no scene named, a refused money door or too
    little time = no re-make; SHORT_FILE_MEND_ON FALSE = never."""
    from whatifs import shorts2 as SH
    pl = {"shots": [{"i": 0, "src": "picture", "scene": 0, "picture": "a"}, {"i": 1, "src": "picture", "scene": 1, "picture": "b"},
                    {"i": 2, "src": "frame", "scene": 1, "picture": "b"}, {"i": 3, "src": "same", "of": 1, "scene": 1}, {"i": 4, "src": "loop", "scene": 1}], "seconds": 20}
    st_ = {"ok": False, "failed": [("short_stranger", "x")]}
    assert SH._file_redo(st_, {"answer": {"mismatch": [2], "defects": []}}, pl) == {1: SH.PICTURE_NOT_SHOWN.format(picture="b"), 2: SH.PICTURE_NOT_SHOWN.format(picture="b")}
    pl1 = {"shots": [{k: v for k, v in s.items() if k != "scene"} for s in pl["shots"]]}
    assert SH._file_redo(st_, {"answer": {"mismatch": [2], "defects": []}}, pl1) == {1: SH.PICTURE_NOT_SHOWN.format(picture="b"), 2: ""}      # no scenes: the 2nd own picture, and the shot that continues it
    assert SH._file_redo({"ok": False, "failed": [("short_stranger", "x"), ("short_scenes", "y")]}, FAIL, pl) == {}
    assert SH._file_redo(st_, {"answer": {"mismatch": [], "defects": []}}, pl) == {} and SH._file_redo(st_, {"status": "fail"}, pl) == {}
    monkeypatch.setattr(SH, "_FILE_MENDED", set()); monkeypatch.setattr(SH, "make", lambda *a, **k: (_ for _ in ()).throw(AssertionError("paid")))
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (False, "Rs 2 left")); assert SH._file_mend({}, {}, pl, "SHM", ".", False, st_, FAIL, "A") is None      # desk A3: the stand-in takes the run's day
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, "")); monkeypatch.setattr(SH, "time_left_min", lambda: SH.MAKE_MIN - 1)      # desk A3: the stand-in takes the run's day
    assert SH._file_mend({}, {}, pl, "SHM", ".", False, st_, FAIL, "A") is None
    monkeypatch.setattr(SH, "time_left_min", lambda: None); setting("SHORT_FILE_MEND_ON", "FALSE")
    assert SH._file_mend({}, {}, pl, "SHM", ".", False, st_, FAIL, "A") is None and "SHM" not in SH._FILE_MENDED


# ---------------------------------------------------------------- B: a make that broke after paid clips is made again once (MAKE AGAIN)
def _broken_make(monkeypatch, setting, breaks):
    """A whole offline Short whose clip purchase raises at the purchases named in `breaks` (1-based, counted over the whole job)."""
    from whatifs import shorts2 as SH, media as MD
    spy = _made_short(monkeypatch, setting, [PASS]); monkeypatch.setattr(SH, "_MADE_AGAIN", set())
    setting("SHORTS_PER_MONTH", "8")      # JOB 30 E4 (a dollar is Rs 117, not 99): a month of 12 at the shipped tools is Rs 458 short and its moving seconds give way to the floor (2 clips) - a break on the THIRD clip needs the whole plan, and a month of 8 holds it
    n = [0]; real = MD.animate
    def anim(u, img, prompt, path, ep, **k):
        n[0] += 1
        if n[0] in breaks: raise RuntimeError("fal: 502 bad gateway")
        return real(u, img, prompt, path, ep, **k)                                        # the spy of _made_short records it
    monkeypatch.setattr(MD, "animate", anim); spy["n"] = n
    return spy


def test_b_a_make_that_broke_after_paid_clips_is_made_again_keeping_them_and_goes_on(monkeypatch, setting):
    """DEAD END (65c8fc7): a provider's error on the third clip ended the Short FAILED - the two clips already bought were thrown away and the
    make-up paid a whole new Short. MENDED: made again once in the same job; no clip already made is bought again (the two clips and the sight
    between them are kept); the Short is made and goes on."""
    from whatifs import shorts2 as SH
    spy = _broken_make(monkeypatch, setting, {3})
    r = SH.run(force=True, publish=False, now=T0); ep = r["id"]
    row = _specials(ep)[0]
    assert r.get("ok") and SH._made(row) and not str(row["status"]).startswith(("FAILED", "FILE_HELD")), row["status"]
    assert len(spy["clips"]) == len(set(spy["clips"])), spy["clips"]                     # every clip bought once: the two made before the break are kept
    assert [l for l in spy["log"] if "its make broke (fal: 502 bad gateway) after 3 of 8 shots" in l and "made again once" in l], spy["log"][-6:]
    assert SH.MAKE_AGAIN in {x.get("role", "").split(":")[0] for x in core.store().rows("Cost_Log") if x.get("episode_id") == ep}


def test_b_a_make_that_breaks_again_fails_once_as_before_and_is_never_made_a_third_time(monkeypatch, setting):
    """The failed repair played to the end: it breaks again - the Short is FAILED once (one row), the make-up counts its place lost, nothing
    more is bought; a make held before any clip (nothing paid), a refused money door, too little time or SHORT_MAKE_AGAIN_ON FALSE = no re-make."""
    from whatifs import shorts2 as SH, makeup as MU
    spy = _broken_make(monkeypatch, setting, {3, 4})
    r = SH.run(force=True, publish=False, now=T0); ep = "SH" + T0.strftime("%Y%m%d%H%M")
    rows = _specials(ep)
    assert not r.get("ok") and len(rows) == 1 and str(rows[0]["status"]).startswith("FAILED") and SH._unmade(rows[0]), rows
    assert spy["n"][0] == 4 and len(spy["clips"]) == 2 and ep in SH._MADE_AGAIN, (spy["n"], spy["clips"])      # two bought, the break, the one more try that broke: nothing else
    assert MU.short_lost(T0.strftime("%Y-%m")) == 1
    assert [l for l in spy["log"] if "made again, its make broke again (fal: 502 bad gateway) - it fails as before" in l]
    pl = {"shots": [{"i": 0, "src": "picture", "start": 0, "end": 4}, {"i": 1, "src": "frame", "start": 4, "end": 8}, {"i": 2, "src": "loop", "start": 8, "end": 10}], "seconds": 10}
    monkeypatch.setattr(SH, "make", lambda *a, **k: (_ for _ in ()).throw(AssertionError("paid")))
    import os, tempfile
    wd = tempfile.mkdtemp(); monkeypatch.setattr(SH, "_MADE_AGAIN", set())
    assert SH._make_again({}, {}, pl, "SHN", wd, False, "A", RuntimeError("x")) is None      # nothing made yet: nothing to keep, not made again
    old = os.path.join(wd, "c0.mp4"); open(old, "wb").close(); os.utime(old, (1, 1))
    assert SH._make_again({}, {}, pl, "SHN", wd, False, "A", RuntimeError("x"), since=100.0) is None and not os.path.exists(old)      # a file older than the make is not its own: removed, never kept
    open(old, "wb").close()
    asked = []; monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est), (False, "Rs 2 left"))[1])      # desk A3: the stand-in takes the run's day
    assert SH._make_again({}, {}, pl, "SHN", wd, False, "A", RuntimeError("x")) is None and asked and asked[0] > 0      # the door was asked with what the missing shots can cost: refused
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (True, "")); monkeypatch.setattr(SH, "time_left_min", lambda: 19.0)      # desk A3: the stand-in takes the run's day
    assert SH._make_again({}, {}, pl, "SHN", wd, False, "A", RuntimeError("x")) is None and "SHN" not in SH._MADE_AGAIN      # too little of the job left
    calls = []; monkeypatch.setattr(SH, "make", lambda *a, **k: (calls.append(k.get("redo")), {"path": "p"})[1])
    monkeypatch.setattr(SH, "time_left_min", lambda: 21.0)
    assert SH._make_again({}, {}, pl, "SHN", wd, False, "A", RuntimeError("x")) == {"path": "p"} and calls == [{}]      # the made clips kept, the rest made
    assert SH._make_again({}, {}, pl, "SHN", wd, False, "A", RuntimeError("x")) is None and calls == [{}]          # once per Short
    monkeypatch.setattr(SH, "_MADE_AGAIN", set()); setting("SHORT_MAKE_AGAIN_ON", "FALSE")
    assert SH._make_again({}, {}, pl, "SHN", wd, False, "A", RuntimeError("x")) is None and calls == [{}]


# ---------------------------------------------------------------- T8 of the mends plan of 18 Dec (F14): a request fal refused is never bought again
REFUSED_422 = 'fal result 422: {"detail": [{"type": "literal_error", "loc": ["body", "duration"], "msg": "Input should be \'5\' or \'10\'", "input": "6"}]}'      # clips.refused / media.fal_run's own words


def test_a_make_broken_by_a_refusal_is_not_made_again(monkeypatch):
    """BROKEN (bc864ef): a make that broke on a request fal REFUSED (media.fal_run: "fal result 4xx: ..." or "fal submit 4xx: ...", before any row is
    written) was made again once - the same refused request bought again. MENDED: not made again, the money door not even asked, one line says why.
    An account's answer (401, 402, 403), a time-out (408), a rate limit (429), a provider's 5xx and a bare number elsewhere in the text are made again as before."""
    import os, tempfile, time
    from whatifs import shorts2 as SH
    pl = {"shots": [{"i": 0, "src": "picture", "start": 0, "end": 4}, {"i": 1, "src": "frame", "start": 4, "end": 8}, {"i": 2, "src": "loop", "start": 8, "end": 10}], "seconds": 10}
    wd = tempfile.mkdtemp(); since = time.time() - 60
    open(os.path.join(wd, "c0.mp4"), "wb").close()                                       # a clip the broken make wrote (newer than its start): kept, as run() passes t_make
    asked, calls, lines = [], [], []
    monkeypatch.setattr(SH, "_budget_ok", lambda est, now=None: (asked.append(est), (True, ""))[1])      # desk A3: the stand-in takes the run's day
    monkeypatch.setattr(SH, "make", lambda *a, **k: (calls.append(k.get("redo")), {"path": "p"})[1])
    monkeypatch.setattr(SH, "time_left_min", lambda: 21.0)
    real_log = SH.log; monkeypatch.setattr(SH, "log", lambda m, *a, **k: (lines.append(str(m)), real_log(m, *a, **k))[1])
    def again(err):
        monkeypatch.setattr(SH, "_MADE_AGAIN", set()); asked.clear(); calls.clear(); lines.clear()
        return SH._make_again({}, {}, pl, "SHR", wd, False, "A", RuntimeError(err), since=since)
    for err in (REFUSED_422, 'fal submit 422: {"detail": "duration"}', "fal submit 400: bad request", "fal result 404: no such model"):
        assert again(err) is None and asked == [] and calls == [], (err, asked, calls)
        assert [l for l in lines if "it is not made again - fal refused the request, and the same request is refused again" in l], (err, lines)
    for err in ("fal: 502 bad gateway", "fal submit 401: no key", "fal submit 402: balance exhausted", "fal submit 403: locked", "fal result 408: timeout",
                "fal submit 429: too many requests", "fal: 502 bad gateway after 422 frames"):
        assert again(err) == {"path": "p"} and asked and calls == [{}], (err, asked, calls)
    assert os.path.isfile(os.path.join(wd, "c0.mp4"))
