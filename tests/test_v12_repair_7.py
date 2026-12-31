"""v12 B7 step 7 - a repeated class becomes a failure lesson in the playbooks (DESIGN_B7 step 7 + RULINGS_U2j item 1): a check of the SHOW that
held FAILURE_LESSON_MIN videos inside FAILURE_LESSON_DAYS is ONE accepted failure lesson for its owner and, at the script gate, the writers (D4),
counted from the memos and written in the check's own promise and the measured words; its summary is built to fit the Palace's SUMMARY_MAX, a
refused lesson is said with its reason, and it is served at its readers' own home stages. The Council writes it before it takes up findings."""
import datetime as dt
import pytest
from whatifs import core, contract as CON
from whatifs.org import memos as MEM, palace as PAL, repairs as RP, registry as REG, rnd as RND, board as BRD, wraps as WR, DEPARTMENTS
from whatifs.org import council as COUNCIL

T0 = dt.datetime(2026, 11, 20, 12, 0, tzinfo=dt.timezone.utc)
FID = "one_story"                                                   # a SCRIPT-stage show check whose owner is D5 (registry.CHECK_OWNER), not D4
TAIL = "Meet the promise before the gate."

@pytest.fixture(autouse=True)
def loop(setting):
    setting("REPAIR_LOOP_ON", "TRUE"); setting("ORG_ON", "TRUE"); setting("PALACE_ON", "TRUE")
    return setting

def _failed(eps, fid=FID, stage="script", now=T0, words=None):
    st = core.store(); out = []
    for ep in eps:
        m = WR.gate_memo(ep, stage, fid, words or f"the test's measured words for {ep}"); m["evidence"][0]["date"] = core.iso(now)[:10]      # the test's clock
        out.append(MEM.write(m, st, now)["id"])
    return out

def _row(fid=FID, stage="script", st=None): return PAL.get(PAL.item_id(f"fl:{fid}:{stage}"), st or core.store())

def _served(dept, stage, iid, st): return iid in PAL.playbook(dept, stage, st=st, now=T0, record=False)["items"]

def test_a_class_that_held_three_videos_becomes_one_lesson_the_writers_are_served():
    st = core.store(); _failed(["EP1", "EP2", "EP3"])
    done = RP.lessons(st, T0)
    iid = PAL.item_id(f"fl:{FID}:script"); r = _row(st=st)
    assert done == [{"id": iid, "result": "added"}] and r is not None
    assert r["kind"] == "failure_lesson" and r["status"] == "accepted" and r["review_by"] == ""      # "never" is stored as "" (palace.check)
    assert r["departments"] == sorted({REG.check_owner(FID), "D4"}) and r["title"] == f"Own data: {FID} held 3 videos in 30 days"
    assert _served("D4", "writing", iid, st)                        # the writers' playbook at the script stage serves it

def test_two_videos_are_not_yet_a_lesson():
    st = core.store(); _failed(["EP1", "EP2"])
    assert RP.lessons(st, T0) == [] and _row(st=st) is None

def test_the_same_class_next_week_updates_the_lesson_never_adds_a_second():
    st = core.store(); _failed(["EP1", "EP2", "EP3"])
    first = RP.lessons(st, T0)
    later = T0 + dt.timedelta(days=7); _failed(["EP4"], now=later)
    second = RP.lessons(st, later)
    iid = PAL.item_id(f"fl:{FID}:script")
    assert first == [{"id": iid, "result": "added"}] and second == [{"id": iid, "result": "updated"}]
    assert sum(1 for r in PAL.rows(st) if "whatifs/org/repairs.py:lessons" in r["applied_in"]) == 1 and "held 4 videos" in _row(st=st)["title"]

def test_a_fault_of_the_organisations_own_checks_is_never_a_writers_lesson():
    st = core.store(); fid = "takeaways_written"
    assert fid in RND.ORG_CHECKS and fid in {f[0] for f in CON.FEATURES}
    _failed(["EP1", "EP2", "EP3"], fid=fid)
    assert RP.lessons(st, T0) == [] and _row(fid, st=st) is None

def test_the_lessons_words_are_the_checks_promise_and_the_measured_evidence():
    st = core.store(); ids = _failed(["EP1", "EP2", "EP3"])
    RP.lessons(st, T0); r = _row(st=st)
    promise = " ".join({f[0]: f[3] for f in CON.FEATURES}[FID].split()).rstrip(".")
    words = BRD._clean(f"contract check {FID}: the test's measured words for EP3")      # gate_memo's what_failed of the last memo, rebuilt here
    head = f"Our own videos failed check {FID} 3 times in 30 days at the script gate. The promise: "
    assert r["summary"].startswith(head + promise[:100]) and r["summary"].endswith(". What was measured: " + words + ". " + TAIL)
    assert [e["source"] for e in r["evidence"]] == [f"Memos:{i}" for i in ids] and r["derived_from"] == [f"Memos:{i}" for i in ids]

def test_the_council_session_writes_the_lessons_before_it_takes_up_findings(monkeypatch):
    st = core.store(); _failed(["EP1", "EP2", "EP3"]); seen = []

    class Stop(Exception): pass

    class Brief:
        session_id = "S-TEST"; memos = []
        def take(self): return {}

    def findings(st_, now_):
        seen.append(_row(st=st_)); raise Stop()
    monkeypatch.setattr(COUNCIL, "now_utc", lambda: T0); monkeypatch.setattr(COUNCIL, "findings", findings)
    with pytest.raises(Stop): COUNCIL.session(Brief())
    assert len(seen) == 1 and seen[0] is not None and seen[0]["status"] == "accepted"

def test_a_lesson_of_the_longest_promise_and_long_measured_words_is_taken():
    f = max((f for f in CON.FEATURES if f[0] not in RND.ORG_CHECKS), key=lambda f: len(f[3]))
    st = core.store(); _failed(["EP1", "EP2", "EP3"], fid=f[0], stage=f[1], words="w" * 5 + " measured" * 66)
    done = RP.lessons(st, T0); r = _row(f[0], f[1], st)
    assert done == [{"id": PAL.item_id(f"fl:{f[0]}:{f[1]}"), "result": "added"}] and r is not None
    assert len(r["summary"]) <= PAL.SUMMARY_MAX and r["summary"].startswith(f"Our own videos failed check {f[0]} 3 times in 30 days at the {f[1]} gate. The promise: ")
    assert " ".join(f[3].split())[:40] in r["summary"] and r["summary"].endswith(TAIL)
    assert max(len(x[0]) for x in CON.FEATURES) <= 40                # the room for the two free parts stays above 150 characters

def test_a_lesson_the_palace_refuses_is_said_with_its_reason(monkeypatch):
    st = core.store(); _failed(["EP1", "EP2", "EP3"]); logs = []; real = PAL.check

    def check(item, now=None):
        c, p = real(item, now)
        return c, (p + ["planted refusal"]) if str((item or {}).get("key") or "").startswith("fl:") else p
    monkeypatch.setattr(PAL, "check", check); monkeypatch.setattr(RP, "log", lambda msg, level="INFO", *a, **k: logs.append((level, msg)))
    done = RP.lessons(st, T0); iid = PAL.item_id(f"fl:{FID}:script")
    assert [d["result"] for d in done] == ["refused"] and _row(st=st) is None
    warn = [m for lv, m in logs if lv == "WARN"]
    assert len(warn) == 1 and iid in warn[0] and "planted refusal" in warn[0]

def test_the_lesson_is_served_at_its_readers_own_stages():
    owner = REG.check_owner(FID)
    assert owner != "D4" and {f[0]: f[1] for f in CON.FEATURES}[FID] == "script"
    st = core.store(); _failed(["EP1", "EP2", "EP3"]); RP.lessons(st, T0)
    iid = PAL.item_id(f"fl:{FID}:script"); r = _row(st=st)
    assert r["stages"] == sorted({DEPARTMENTS[owner][1], "writing"}) and "all" not in r["stages"]
    assert _served("D4", "writing", iid, st) and _served(owner, DEPARTMENTS[owner][1], iid, st)
    assert not _served("D4", "ideation", iid, st)

def test_failure_lessons_do_not_follow_the_repair_switch(setting):
    """RULINGS_U2k 6 (b): step 7's switch is FAILURE_LESSON_MIN (DESIGN_B7 610), not REPAIR_LOOP_ON - the same class files its one lesson with the loop off."""
    import datetime as dt_
    from whatifs import core as C_
    from whatifs.org import memos as M_, repairs as R_, wraps as W_
    setting("ORG_ON", "TRUE"); setting("PALACE_ON", "TRUE"); setting("REPAIR_LOOP_ON", "FALSE")
    t = dt_.datetime(2026, 11, 20, 12, 0, tzinfo=dt_.timezone.utc); st = C_.store()
    for ep in ("EP1", "EP2", "EP3"):
        m = W_.gate_memo(ep, "script", "one_story", f"the test's measured words for {ep}"); m["evidence"][0]["date"] = C_.iso(t)[:10]; M_.write(m, st, t)
    a = R_.lessons(st, t)
    assert [d.get("result") for d in a] == ["added"]
    setting("REPAIR_LOOP_ON", "TRUE"); assert len(R_.lessons(st, t)) == 1
