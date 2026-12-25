"""v12 B7c step 2 (issue 115) - a Short past its tries on a platform is ONE memo of its own (from D9 to D9, on his list), closed only by its own
release sheet; he is told which Short and where; his Keep is one more try inside the sending window, and past the window the memo closes itself.
The harness is tests/test_v12_release.py's own (the stand-in platform and publish.FAKE_FAULTS). No wall clock is read: every time is passed, and
every module the tests reach reads ONE fixed clock (CR-B7c 7). The loop is switched on by the fixture."""
import datetime as dt, os, shutil, sys
import pytest
from whatifs import core, shorts2 as SH, release as REL, publish as PUB, notify as NT
from whatifs.org import memos as MEM, schemas as SC

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 10, 5, 6, 0, tzinfo=UTC)        # fixed and in the past: the runner checks a memo's evidence date against its own clock (never in the future)
H = dt.timedelta(hours=1); DAY = dt.timedelta(days=1)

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

@pytest.fixture(autouse=True)
def _loop(monkeypatch):
    core.set_setting("ORG_SINCE", "2026-01-01T00:00:00Z")          # every Short of these tests is born under the organisation
    core.set_setting("REPAIR_LOOP_ON", "TRUE")                     # the older suite runs with the loop off (conftest OLD_REPAIR)
    PUB.FAKE_FAULTS.clear(); _clock(monkeypatch, NOW + 3 * H)
    yield
    PUB.FAKE_FAULTS.clear(); _wall_back()

def _short(monkeypatch, setting, sid, premise, now=NOW):
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    core.store().append("Premise_Bench", [{"bench_id": "B0", "premise": premise, "headline": premise, "family": "", "ptype": "collective", "status": "READY", "claude_score": 9,
                                           "gemini_score": 9, "combined": 9, "added": core.iso()}])      # the release harness's own bench row: a row older than the bench's days is stale (it reads the one fixed clock)
    setting("SHORTS_REVIEW_FIRST_N", "0")
    from tests.conftest import OLD_CLIPS, OLD_MOTION          # K1 (MEND list): only a fully checked Short reaches Publishing - made on the SHIPPED clip
    for k in list(OLD_CLIPS) + list(OLD_MOTION): setting(k, core.DEFAULTS[k][0])      # and motion cells, its file gate runs (as tests/test_v12_motion.py)
    r = SH.run(force=True, now=now, episode_id=sid)
    assert str(next((x for x in core.store().rows("Specials") if x["id"] == sid), {}).get("made") or "").strip(), r
    return r

def _recs(sid): return {r["platform"]: r for r in REL.records(sid)}
def _row(sid): return next(r for r in core.store().rows("Specials") if r["id"] == sid)
def _made(sid): return core.parse_iso(_row(sid)["made"])
def _mine(sid, live=True): return [m for m in MEM.find(live=live, type="problem_memo", from_dept="D9") if str(m["dedupe_key"]).split("#")[0] == f"release|missing|{sid}"]
def _ids(sid): return [m["id"] for m in _mine(sid)]
def _cards(mid): return [r for r in NT.open_rows() if r.get("kind") == "org_stuck" and str(r.get("dedupe_key") or "").startswith(f"org_stuck|{mid}|")]
def _runs(sid, trig): return sum(1 for s in core.store().rows("Sessions") if s.get("episode_id") == sid and s.get("trigger") == trig)
def _set(sid, p, **kw): core.store().update_where("Release_Sheet", {"id": sid, "platform": p}, kw)
def _window(sid): return _made(sid) + (core.S("LADDER_WINDOW_DAYS", int) + 2) * DAY

def _count(monkeypatch):
    """Counts the uploads that really leave for a platform."""
    n = {"youtube": 0, "instagram": 0, "facebook": 0}
    for key, name in (("youtube", "yt_upload"), ("instagram", "ig_reel"), ("facebook", "fb_reel")):
        real = getattr(PUB, name)
        def wrap(*a, _real=real, _k=key, **k): n[_k] += 1; return _real(*a, **k)
        monkeypatch.setattr(PUB, name, wrap)
    return n

def _past_tries(monkeypatch, setting, sid, premise, fail=("instagram",)):
    """A Short whose `fail` platforms refuse every upload: three passes (RELEASE_TRIES_MAX) and they are FAILED without an id."""
    for p in fail: PUB.FAKE_FAULTS[p] = {"fail": True}
    _short(monkeypatch, setting, sid, premise)
    REL.settle(NOW + H); REL.settle(NOW + 2 * H)
    assert all(_recs(sid)[p]["state"] == REL.FAILED and not _recs(sid)[p]["native_id"] for p in fail), _recs(sid)
    return sid

# ------------------------------------------------------------------ 1. the memo: one, of its own Short, naming where
def test_a_reel_past_its_tries_is_one_memo_of_its_own_short_naming_where(monkeypatch, setting):
    sid = _past_tries(monkeypatch, setting, "SHB7C01", "What if the Moon left tonight?")
    ms = _mine(sid); assert len(ms) == 1, ms
    m = ms[0]; hook = REL._hook(_row(sid))[:60]
    assert m["dedupe_key"] == f"release|missing|{sid}" and m["from_dept"] == "D9" and m["to_depts"] == ["D9"] and m["owner_visible"] and m["episode_id"] == ""
    assert hook and f"\"{hook}\"" in m["subject"] and sid in m["subject"] and "Instagram Reels" in m["subject"] and "YouTube" not in m["subject"], m["subject"]
    assert m["body"]["short"] == sid and m["body"]["platforms"] == ["instagram"] and m["body"]["error_class"] == REL.MISSING and REL.missing(sid) == ["instagram"]
    assert int(m["level"]) == 2 and m["links"]["trigger"] == "short_publish"          # straight to his level: the department used its tries, the Council cannot upload
    REL.short(sid, now=NOW + 3 * H)                                                   # a fourth call: the same memo, never a second one
    assert [x["id"] for x in _mine(sid, live=False)] == [m["id"]] and _ids(sid) == [m["id"]]

def test_the_next_clean_short_never_closes_another_shorts_memo(monkeypatch, setting):
    a = _past_tries(monkeypatch, setting, "SHB7C1", "What if the Moon left tonight?")      # SHB7C1 / SHB7C10: one key is the start of the other
    PUB.FAKE_FAULTS.clear(); b = "SHB7C10"; _short(monkeypatch, setting, b, "What if rain fell upward?", now=NOW + 3 * H)
    assert all(r["native_id"] for r in _recs(b).values()) and _runs(b, "release_gate") == 1
    assert len(_mine(a)) == 1 and REL.missing(a) == ["instagram"] and _mine(b) == []      # THE ISSUE: the next clean Short closed another Short's memo

def test_a_later_run_of_the_same_step_never_closes_it_while_a_platform_is_missing(monkeypatch, setting):
    real = PUB.yt_upload; monkeypatch.setattr(PUB, "yt_upload", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("YouTube start 400: invalidTitle (offline stand-in)")) if PUB._fault("youtube", "fail") else real(*a, **k))      # Job 67 part 9: the stand-in's 503 now waits (it says nothing against the film); a plain 400 still ends after its tries
    sid = _past_tries(monkeypatch, setting, "SHB7C03", "What if the Moon left tonight?", fail=("youtube", "instagram"))
    m = _mine(sid)[0]; assert sorted(m["body"]["platforms"]) == ["instagram", "youtube"]
    assert MEM._on_answer({}, f"KEEP {m['id']}").startswith(f"kept: {sid} is sent once more to ")
    PUB.FAKE_FAULTS["youtube"] = {"processing": True}                                  # YouTube goes up and waits for its processing; Instagram refuses again
    REL.settle(NOW + 4 * H)
    r = _recs(sid); assert r["youtube"]["state"] == REL.OPEN and r["youtube"]["native_id"] and r["instagram"]["state"] == REL.FAILED, r
    assert _ids(sid) == [m["id"]]                                                     # the run finished and emitted nothing: the memo is live

# ------------------------------------------------------------------ 2. he is told once, which Short and where
def test_he_is_told_once_which_short_is_missing_where(monkeypatch, setting):
    PUB.FAKE_FAULTS["instagram"] = {"fail": True}; sid = "SHB7C04"; _short(monkeypatch, setting, sid, "What if the Moon left tonight?")
    REL.settle(NOW + H); s2 = "SHB7C05"; _short(monkeypatch, setting, s2, "What if rain fell upward?", now=NOW + H)      # a second Short, one pass behind
    REL.settle(NOW + 2 * H); assert _recs(sid)["instagram"]["state"] == REL.FAILED and _recs(s2)["instagram"]["state"] == REL.RETRY
    m = _mine(sid)[0]; hook = REL._hook(_row(sid))[:60]
    assert int(m["level"]) == 2 and _cards(m["id"]) == []
    MEM.watchdog(now=NOW + 3 * H)
    c = _cards(m["id"]); assert len(c) == 1 and hook in c[0]["text"] and sid in c[0]["text"] and "Instagram Reels" in c[0]["text"], c
    MEM.watchdog(now=NOW + 3 * H + 10 * dt.timedelta(minutes=1))                     # a second pass in the same hour sends none
    assert len([r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith(f"org_stuck|{m['id']}|")]) == 1
    real = MEM.REG.runnable                                                           # the Council runs (V18) from before the second memo is written: its level is no longer skipped
    monkeypatch.setattr(MEM.REG, "runnable", lambda d: True if d == "C" else real(d))
    REL.settle(NOW + 3 * H); assert _recs(s2)["instagram"]["state"] == REL.FAILED
    m2 = _mine(s2)[0]; assert int(m2["level"]) == 2, m2                               # after ONE pass at his level, through the Council, nothing raised

# ------------------------------------------------------------------ 3. his Keep is one more try; the memo closes only by its own sheet
def test_his_keep_sends_it_once_more_and_the_memo_closes_when_it_is_up(monkeypatch, setting):
    sid = _past_tries(monkeypatch, setting, "SHB7C06", "What if the Moon left tonight?")
    m = _mine(sid)[0]; gates = _runs(sid, "release_gate"); PUB.FAKE_FAULTS.clear()
    said = MEM._on_answer({}, f"KEEP {m['id']}")
    assert said == f"kept: {sid} is sent once more to Instagram Reels at the next pass; you are told again if it still does not go up", said
    assert _recs(sid)["instagram"]["state"] == REL.RETRY and not any(str(r["checked"] or "").strip() for r in _recs(sid).values())
    assert REL.settle(NOW + 4 * H) == [sid]
    r = _recs(sid)["instagram"]; assert r["state"] == REL.DONE and r["native_id"], r
    done = MEM.get(m["id"]); res = done["resolution"]
    assert done["status"] == "resolved" and res["kind"] == "repair_verified" and res["ref"].startswith(f"Release_Sheet:{sid}:instagram"), done
    assert _runs(sid, "release_gate") == gates + 1 and _mine(sid) == []              # the gate judged the whole sheet again

def test_his_keep_buys_one_more_try_not_three(monkeypatch, setting):
    sid = _past_tries(monkeypatch, setting, "SHB7C07", "What if the Moon left tonight?")
    m = _mine(sid)[0]; MEM._on_answer({}, f"KEEP {m['id']}"); REL.settle(NOW + 4 * H)
    r = _recs(sid)["instagram"]; assert r["state"] == REL.FAILED and int(float(r["tries"])) == core.S("RELEASE_TRIES_MAX", int) and not r["native_id"], r

def test_the_memo_stays_open_while_its_own_sheet_says_failed(monkeypatch, setting):
    sid = _past_tries(monkeypatch, setting, "SHB7C08", "What if the Moon left tonight?")
    m = _mine(sid)[0]; MEM._on_answer({}, f"KEEP {m['id']}"); REL.settle(NOW + 4 * H)
    assert _recs(sid)["instagram"]["state"] == REL.FAILED and _ids(sid) == [m["id"]]          # the same pass: the memo is live
    MEM._on_answer({}, f"KEEP {m['id']}"); setting("META_ON", "FALSE")                        # the platform is disconnected after his Keep
    REL.settle(NOW + 5 * H)
    r = _recs(sid)["instagram"]; assert r["state"] == REL.OFF and not r["native_id"] and REL.missing(sid) == [] and _ids(sid) == [m["id"]], r
    monkeypatch.setattr(REL, "records", lambda sid=None: [])                                  # a tab that could not be read is NOT up
    assert REL._missing_settle(sid)(None, None) == [] and _ids(sid) == [m["id"]]

# ------------------------------------------------------------------ 4. past the sending window
def test_past_the_window_his_keep_sends_nothing_and_says_so(monkeypatch, setting):
    sid = _past_tries(monkeypatch, setting, "SHB7C09", "What if the Moon left tonight?")
    m = _mine(sid)[0]; _clock(monkeypatch, _window(sid))
    said = MEM._on_answer({}, f"KEEP {m['id']}"); assert said.startswith("kept, but nothing more is sent"), said
    r = _recs(sid)["instagram"]; assert r["state"] == REL.FAILED and str(r["checked"] or "").strip() and not r["native_id"], r

def test_past_the_window_the_memo_closes_itself_and_his_card_is_cleared(monkeypatch, setting):
    sid = _past_tries(monkeypatch, setting, "SHB7C11", "What if the Moon left tonight?")
    b = _past_tries(monkeypatch, setting, "SHB7C12", "What if rain fell upward?")
    m = _mine(sid)[0]; mb = _mine(b)[0]
    _set(b, "instagram", native_id="FAKE_IG_SHB7C12")                                        # its named platform HAS an id while its memo is still live
    setting("TWO_SCREENS_ON", "TRUE"); MEM.watchdog(now=NOW + 3 * H); assert len(_cards(m["id"])) == 1
    REL.settle(NOW + 4 * H)
    assert _ids(sid) == [m["id"]] and _ids(b) == [mb["id"]] and len(_cards(m["id"])) == 1    # inside the window: live, his card open
    assert REL._missing_past({sid: _row(sid), b: _row(b)}, NOW + 4 * H) == 0
    now2 = _window(sid); n = _count(monkeypatch)
    assert REL._missing_past({b: _row(b)}, now2) == 1 and _ids(sid) == [m["id"]] and _ids(b) == []      # CR-B7c 8 (c): a `made` without one live memo's Short - the others still close
    REL.settle(now2)
    done = MEM.get(m["id"]); res = done["resolution"]
    assert done["status"] == "resolved" and res["by"] == "D9" and res["kind"] == "episode_closed" and res["ref"].startswith(f"Release_Sheet:{sid}:instagram"), done
    assert n == {"youtube": 0, "instagram": 0, "facebook": 0} and _recs(sid)["instagram"]["state"] == REL.FAILED and not _recs(sid)["instagram"]["native_id"]
    rb = MEM.get(mb["id"]); assert rb["status"] == "resolved" and rb["resolution"]["kind"] == "repair_verified", rb
    MEM.watchdog(now=now2); assert _cards(m["id"]) == []
    REL.settle(now2); assert MEM.get(m["id"])["resolution"] == res and REL._missing_past({sid: _row(sid), b: _row(b)}, now2) == 0      # closes nothing more

def test_settle_past_the_window_closes_both_shorts_in_one_pass(monkeypatch, setting):
    """READERS_B7bc_tg 2: `settle` itself hands `_missing_past` every row - a Short whose platform has an id and one without close in the same pass."""
    sid = _past_tries(monkeypatch, setting, "SHB7C13", "What if the Moon left tonight?")
    b = _past_tries(monkeypatch, setting, "SHB7C14", "What if rain fell upward?")
    m = _mine(sid)[0]; mb = _mine(b)[0]
    _set(b, "instagram", native_id="FAKE_IG_SHB7C14")
    now2 = _window(sid); _count(monkeypatch)
    REL.settle(now2)
    assert MEM.get(mb["id"])["resolution"]["kind"] == "repair_verified" and MEM.get(m["id"])["resolution"]["kind"] == "episode_closed"

# ------------------------------------------------------------------ 5. what is never missing
def test_not_connected_and_does_not_fit_are_never_missing(monkeypatch, setting):
    setting("META_ON", "FALSE"); sid = "SHB7C13"; _short(monkeypatch, setting, sid, "What if the Moon left tonight?")
    assert _recs(sid)["instagram"]["state"] == REL.OFF and _recs(sid)["facebook"]["state"] == REL.OFF and REL.missing(sid) == [] and _mine(sid) == []
    setting("META_ON", "TRUE"); real = REL.fit
    monkeypatch.setattr(REL, "fit", lambda platform, p, small=None: ["longer than this platform takes (test)"] if platform == "facebook" else real(platform, p, small))
    b = "SHB7C14"; _short(monkeypatch, setting, b, "What if rain fell upward?", now=NOW + H)
    assert _recs(b)["facebook"]["state"] == REL.SKIPPED and REL.missing(b) == [] and _mine(b) == []

def test_a_reel_that_is_up_but_could_not_be_finished_is_not_missing(monkeypatch, setting):
    sid = "SHB7C15"; _short(monkeypatch, setting, sid, "What if the Moon left tonight?")
    _set(sid, "instagram", state=REL.FAILED, checked=""); assert _recs(sid)["instagram"]["native_id"]      # up (it has its id), its release could not be finished
    REL.short(sid, now=NOW + H)
    assert REL.missing(sid) == [] and _mine(sid) == [] and REL.again(sid, NOW + H) == ""

def test_a_short_still_being_tried_is_not_reported_yet(monkeypatch, setting):
    PUB.FAKE_FAULTS["instagram"] = {"fail": True}; PUB.FAKE_FAULTS["facebook"] = {"fail": True}
    sid = "SHB7C16"; _short(monkeypatch, setting, sid, "What if the Moon left tonight?")
    _set(sid, "facebook", state=REL.FAILED, tries=core.S("RELEASE_TRIES_MAX", int))
    REL.settle(NOW + H)
    r = _recs(sid); assert r["facebook"]["state"] == REL.FAILED and r["instagram"]["state"] == REL.RETRY and REL.missing(sid) == ["facebook"] and _mine(sid) == [], r
    REL.settle(NOW + 2 * H)
    ms = _mine(sid); assert len(ms) == 1 and sorted(ms[0]["body"]["platforms"]) == ["facebook", "instagram"], ms
    assert "Facebook Reels" in ms[0]["subject"] and "Instagram Reels" in ms[0]["subject"]

def test_off_no_memo_no_card(monkeypatch, setting):
    setting("REPAIR_LOOP_ON", "FALSE")
    sid = _past_tries(monkeypatch, setting, "SHB7C17", "What if the Moon left tonight?")
    assert REL.missing(sid) == ["instagram"] and _mine(sid) == [] and REL.again(sid, NOW + 3 * H) == ""
    MEM.watchdog(now=NOW + 3 * H); assert not [r for r in NT.open_rows() if r.get("kind") == "org_stuck"]
    cls = [x for x in MEM.find(type="problem_memo", from_dept="D8") if str(x["dedupe_key"]).startswith("gate|release|")]
    assert cls and MEM._on_answer({}, f"KEEP {cls[0]['id']}") == "kept: it stays on the list and you will be told again if it is still stuck"      # HEAD's sentence

def test_his_drop_leaves_the_sheet_failed_and_closes_the_memo(monkeypatch, setting):
    sid = _past_tries(monkeypatch, setting, "SHB7C18", "What if the Moon left tonight?")
    m = _mine(sid)[0]; n = _count(monkeypatch)
    assert MEM._on_answer({}, f"DROP {m['id']}") == "dropped"
    assert MEM.get(m["id"])["status"] == "rejected" and _mine(sid) == [] and _recs(sid)["instagram"]["state"] == REL.FAILED
    REL.settle(NOW + 4 * H); assert n == {"youtube": 0, "instagram": 0, "facebook": 0} and _recs(sid)["instagram"]["state"] == REL.FAILED

# ------------------------------------------------------------------ 6. the longest memo is still written (RULINGS_U2f item 1.2)
def test_a_short_missing_everywhere_still_gets_its_memo(monkeypatch, setting):
    sid = "SHB7C19"; _short(monkeypatch, setting, sid, "What if the Moon left tonight?")
    for p in REL.PLATFORMS: _set(sid, p, state=REL.FAILED, native_id="", checked="", note="N" * 150)      # every platform never went up; each note 150 characters (set through the harness)
    core.store().update("Specials", "id", sid, {"yt_id": "", "ig": "", "fb": ""}); shutil.rmtree(os.path.join(core.WORK, "_platform"), ignore_errors=True)      # ... so its row has no address and the channel no such film: else it was put up by hand (row B2) or is found there and never sent twice
    REL.short(sid, now=NOW + H)
    ms = _mine(sid); assert len(ms) == 1, [x["dedupe_key"] for x in MEM.find(type="problem_memo")]
    b = ms[0]["body"]
    assert len(b["what_failed"]) <= 400 and "N" * 100 in b["what_failed"] and b["short"] == sid and sorted(b["platforms"]) == sorted(REL.PLATFORMS), b
    assert len(REL.PLATFORMS) <= SC.TYPES["problem_memo"]["body"]["properties"]["platforms"]["maxItems"]
    mm = REL._missing_emit(sid, NOW + H)(None, None)[0]
    assert SC.check_memo(mm, NOW + H)[1] == [] and "body.short must be string" in SC.check_memo(dict(mm, body=dict(mm["body"], short=7)), NOW + H)[1]      # the field is checked

# ------------------------------------------------------------------ 7. CODEREVIEW_B7c_1 findings 4 and 8, RULINGS_U3e 5
def test_a_longer_ids_memo_is_never_closed_by_a_clean_short_whose_id_starts_it(monkeypatch, setting):
    a = _past_tries(monkeypatch, setting, "SHB7C20", "What if the Moon left tonight?")              # CR-B7c 8 (a): the memo is on the LONGER id
    PUB.FAKE_FAULTS.clear(); b = "SHB7C2"; _short(monkeypatch, setting, b, "What if rain fell upward?", now=NOW + 3 * H)
    assert all(r["native_id"] for r in _recs(b).values()) and REL._missing_memo(b) is None
    assert len(_mine(a)) == 1 and REL.missing(a) == ["instagram"] and _mine(b) == []                # SHB7C20's memo stays live

def test_the_sending_window_ends_after_exactly_its_days(monkeypatch, setting):
    sid = _past_tries(monkeypatch, setting, "SHB7C21", "What if the Moon left tonight?")
    m = _mine(sid)[0]; t0 = _made(sid); W = max(1, core.S("LADDER_WINDOW_DAYS", int))            # CR-B7c 8 (d): at exactly W days inside, one day more outside
    assert REL.again(sid, t0 + (W + 1) * DAY).startswith("kept, but nothing more is sent") and _recs(sid)["instagram"]["state"] == REL.FAILED
    assert REL._missing_past({sid: _row(sid)}, t0 + W * DAY) == 0 and _ids(sid) == [m["id"]]
    assert REL.again(sid, t0 + W * DAY).startswith(f"kept: {sid} is sent once more") and _recs(sid)["instagram"]["state"] == REL.RETRY
    assert REL._missing_past({sid: _row(sid)}, t0 + (W + 1) * DAY) == 1 and _ids(sid) == []

def test_a_short_whose_row_cannot_be_read_is_not_told_as_too_old(monkeypatch, setting):
    """RUL-MU2fix 27: a missing Specials row is told as what it is ("could not be read"), never as "older than" the window."""
    sid = _past_tries(monkeypatch, setting, "SHB7C27", "What if the Moon left tonight?")
    monkeypatch.setattr(REL, "_short_row", lambda s: None)
    said = REL.again(sid, NOW + H)
    assert said == f"kept, but nothing more is sent: the made date of {sid} could not be read." and "older" not in said, said

def test_his_keep_is_stored_when_the_one_more_try_fails(monkeypatch, setting):
    sid = _past_tries(monkeypatch, setting, "SHB7C22", "What if the Moon left tonight?")
    m = _mine(sid)[0]
    def broken(*a, **k): raise RuntimeError("the sheet cannot be written")
    monkeypatch.setattr(REL, "again", broken)                                                     # CR-B7c 4
    logs = []; real_log = MEM.log; monkeypatch.setattr(MEM, "log", lambda msg, *a, **k: (logs.append(str(msg)), real_log(msg, *a, **k))[1])
    said = MEM._on_answer({}, f"KEEP {m['id']}"); k = MEM.get(m["id"])
    assert said == f"kept: it stays on the list, but {sid} could not be sent once more (RuntimeError) - you will be told again if it is still stuck", said      # RULINGS_U3j 4: the pin moves; the reply no longer hides the failed retry
    assert any(f"{m['id']}: his Keep is stored, the one more try was not: RuntimeError: " in x for x in logs), logs                    # READERS_B7bc_tg 3: the WARN is written
    assert "kept by the owner" in str(k["owner_notified"]) and k["status"] not in SC.TERMINAL and _ids(sid) == [m["id"]], k

def test_the_release_gates_class_memo_is_not_his_line():
    m = MEM.write(REL._gate_emit("SHB7C23")({"failed": [("release_sheet", "a row the platform did not keep")]}, None)[0])
    assert not m["owner_visible"]                                     # RULINGS_U3e 5 (V15): D9's work; the Short's own NeverWentUp memo is his ONE line
