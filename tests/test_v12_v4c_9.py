"""v12 V4c step 9 - the department line (owner's item 139): five departments, ONE viewer number each from tab Analytics; the one furthest below its own median
gets the memo and the next change; he hears of it only when the weakest link changes. Switch: DEPT_LINE_ON. No clock: every time is an offset from NOW."""
import datetime as dt, json
import pytest
from whatifs import core, notify as NT, dash as DASH
from whatifs.core import iso
from whatifs.org import risk as RISK, execute as EX, memos as MEM

NOW = dt.datetime(2026, 11, 18, 12, 0, tzinfo=dt.timezone.utc)      # a fixed past Wednesday

@pytest.fixture(autouse=True)
def _on(monkeypatch):
    core.set_setting("DEPT_LINE_ON", "TRUE"); core.set_setting("STRATEGY_ON", "TRUE")
    sent = []
    monkeypatch.setattr(NT, "send", lambda kind, text, *a, **k: sent.append((kind, text)) or "x")
    return sent

def vid(st, k, ctr=0.05, kind="real", ret30=0.6, rel=0.8, shorts=100, ep=None, views=1000):
    """Video k (0 = oldest): one Analytics row pulled k days after the first."""
    row = {c: "" for c in core.TABS["Analytics"]}
    ep = ep or f"v{k}"
    row.update(episode_id=ep, yt_id=ep, pulled=iso(NOW - dt.timedelta(days=60 - k)), ctr=ctr, ctr_kind=kind, ret30=ret30, rel_avg=rel, from_shorts=shorts, views=views)
    st.append("Analytics", [row])

def level(st, n=10, **last4):
    """n videos, every number level; the newest four take the given values (ctr=..., ret30=...)."""
    for k in range(n): vid(st, k, **(last4 if k >= n - 4 else {}))

def dl_rows(st): return [r for r in RISK._rows(st) if r["key"] == "dept_line"]

def test_the_weakest_department_gets_the_memo_and_he_gets_one_line(_on):
    sent = _on; st = core.store(); level(st, 10, ctr=0.035)                                  # packaging 30% under its median, the rest level
    ln = RISK.dept_line(NOW, st)
    assert ln["weakest"] == "D5" and ln["numbers"]["D5"]["ratio"] == 0.7
    assert ln["numbers"]["D4"]["ratio"] == 1.0 and "unknown" in ln["numbers"]["D2"]          # D2: no Palace item of D2 names a video yet
    n, memos = RISK.run(NOW, st)
    assert len(dl_rows(st)) == 1 and n == 1
    pm = [m for m in memos if m["dedupe_key"] == "risk|dept_line"]
    assert len(pm) == 1 and pm[0]["to_depts"] == ["D5"] and pm[0]["from_dept"] == "D1"
    assert [k for k, _t in sent] == ["dept_line"]
    assert "Packaging is now the weakest link: click-through 3.5% against our median 5% over the last 4 videos. It gets the next change." in sent[0][1]
    n2, memos2 = RISK.run(NOW + dt.timedelta(days=1), st)                                    # the same reading a day later: nothing more
    assert n2 == 0 and len(dl_rows(st)) == 1 and len(sent) == 1 and not [m for m in memos2 if m["dedupe_key"] == "risk|dept_line"]

def test_the_line_speaks_again_only_when_the_weakest_changes(_on, monkeypatch):
    sent = _on; st = core.store(); level(st, 10)
    seq = ["D5", "D5", "D4"]; mk = lambda w: {"numbers": {d: {"now": 0.035, "median": 0.05, "ratio": 0.7, "n": 10} for d in ("D5", "D4")}, "weakest": w}
    monkeypatch.setattr(RISK, "dept_line", lambda now=None, st=None: mk(seq[0]))
    RISK.run(NOW, st); assert len(dl_rows(st)) == 1 and len(sent) == 1
    vid(st, 10); RISK.run(NOW + dt.timedelta(days=1), st)                                     # a newer video, the same weakest link: not a word
    assert len(dl_rows(st)) == 1 and len(sent) == 1
    seq[0] = "D4"; vid(st, 11); RISK.run(NOW + dt.timedelta(days=2), st)                      # the weakest link changed: the line speaks again
    assert len(dl_rows(st)) == 2 and len(sent) == 2 and sent[1][1].startswith("Opening is now the weakest link")
    assert RISK.dept_words(dl_rows(st)[-1]).startswith("The five: packaging 3.5% (median 5%)")

def test_a_proxy_click_through_is_never_compared(_on):
    st = core.store()
    for k in range(10): vid(st, k, ctr=0.001 if k >= 6 else 0.05, kind="proxy")             # the last four are far below, but a proxy is no click-through
    ln = RISK.dept_line(NOW, st)
    assert ln["numbers"]["D5"] == {"unknown": "no real click-through yet"} and ln["weakest"] is None

def test_too_few_videos_is_unknown_not_zero(_on):
    st = core.store(); level(st, 7, ret30=0.2)                                               # 4 new, only 3 older: no median yet
    ln = RISK.dept_line(NOW, st)
    assert ln["numbers"]["D4"] == {"unknown": "too few videos have this number"} and ln["weakest"] is None
    assert RISK.dept_line(NOW, core.store())["numbers"]["D14"] == {"unknown": "too few videos have this number"}      # not a zero, not a ratio

def test_one_unverified_change_a_department(_on):
    st = core.store(); wr = RISK._row({"id": "dept_line"}, {"point": "D5|v9", "kind": "dept_line", "numbers": {"to": "D5"}}, "watch", "x", NOW); st.append("Decisions", [wr])
    def flying(tid, dept, ref):
        r = {c: "" for c in core.TABS[EX.TAB]}
        r.update(id=tid, change_id="LC-" + tid, lever_class="B", dept=dept, target="JOKE_EVERY_SEC_LONG", state="applied", applied_at=iso(NOW), created=iso(NOW), updated=iso(NOW), undo="[]", attempts="1", decision_ref=ref)
        st.append(EX.TAB, [r])
    def ticket(to, ref=None, tag=""):
        b = {"lever_class": "B", "target": "JOKE_EVERY_SEC_LONG", "value": 10, "acceptance_test": "the next video passes its check", "rollback": "put the earlier value back"}
        if ref: b["decision_ref"] = ref
        return MEM.write({"type": "ticket", "from_dept": "C", "to_depts": [to], "subject": f"Change JOKE_EVERY_SEC_LONG for the next videos{tag}", "body": b, "done_when": "verified or rolled back"})
    flying("fly1", "D5", wr["id"])
    t = ticket("D5", wr["id"], " (the line's)")
    assert EX.apply(MEM.get(t["id"])) == "queued"
    assert "the department line allows one unverified change a department" in EX._get(t["id"], core.store())["note"]
    other = ticket("D4", wr["id"], " (another department)")                                    # D4 has no change in the air
    EX.apply(MEM.get(other["id"])); assert "department line allows" not in (EX._get(other["id"], core.store()) or {"note": ""})["note"]
    plain = ticket("D5", None, " (no decision_ref)")                                          # a ticket that is not the line's is not held by it
    EX.apply(MEM.get(plain["id"])); assert "department line allows" not in EX._get(plain["id"], core.store())["note"]

def test_the_snapshot_carries_the_five_numbers(_on):
    st = core.store(); level(st, 10, ctr=0.035)
    pl = DASH._plan(True)
    assert set(pl["dept_line"]["numbers"]) == {"D5", "D4", "D13", "D14", "D2"} and pl["dept_line"]["weakest"] == "D5" and pl["dept_line"]["src"] == "Analytics"
    assert DASH._plan(False)["dept_line"] == {}


def test_research_is_unknown_until_a_video_records_its_finding(_on):
    st = core.store(); level(st, 10, views=700)                                           # the newest four 30% lower on views; the Palace is empty
    ln = RISK.dept_line(NOW, st)
    assert ln["numbers"]["D2"] == {"unknown": "no video is recorded as having used a research finding yet"} and ln["weakest"] is None

def test_the_line_clears_when_no_department_is_weakest(_on, monkeypatch):
    sent = _on; st = core.store(); level(st, 10)
    seq = ["D5"]; mk = lambda w: {"numbers": {d: {"now": 0.035, "median": 0.05, "ratio": 0.7, "n": 10} for d in ("D5", "D4")}, "weakest": w}
    monkeypatch.setattr(RISK, "dept_line", lambda now=None, st=None: mk(seq[0]))
    def live(): return [m for m in MEM.find(st, type="problem_memo", from_dept="D1") if m.get("dedupe_key") == "risk|dept_line"]
    def write(memos):
        for m in memos:
            if m["dedupe_key"] == "risk|dept_line": MEM.write(m)
    n, memos = RISK.run(NOW, st); write(memos)
    assert len(live()) == 1 and live()[0]["to_depts"] == ["D5"]
    seq[0] = "D4"; vid(st, 10); n, memos = RISK.run(NOW + dt.timedelta(days=1), st); write(memos)
    assert len(live()) == 2 and len({m["id"] for m in live()}) == 2 and len(sent) == 2
    seq[0] = None; n, memos = RISK.run(NOW + dt.timedelta(days=2), st)
    cleared = [r for r in dl_rows(st) if r["state"] == "judged"]
    assert n == 1 and len(cleared) == 1 and cleared[0]["why"].startswith("dept_line cleared") and live() == [] and len(sent) == 2
    n2, _m = RISK.run(NOW + dt.timedelta(days=3), st)                                      # the same reading a day later: nothing more
    assert n2 == 0 and len([r for r in dl_rows(st) if r["state"] == "judged"]) == 1

def test_a_shorts_reading_never_enters_a_long_video_median(_on, monkeypatch):
    st = core.store(); level(st, 10)
    for k in range(4):
        row = {c: "" for c in core.TABS["Analytics"]}
        row.update(episode_id=f"s{k}", yt_id=f"s{k}", pulled=iso(NOW - dt.timedelta(days=10 - k)), views=200, engaged_views=100, days=3, data_note="ok (short)")
        st.append("Analytics", [row])
    monkeypatch.setattr(RISK, "_d2_episodes", lambda st: {f"v{k}" for k in range(10)} | {f"s{k}" for k in range(4)})
    line = RISK.dept_line(NOW, st)
    assert line["numbers"]["D2"]["ratio"] == 1.0 and line["numbers"]["D2"]["n"] == 10 and line["weakest"] is None
    assert RISK._newest_video(st, NOW) == "v9"

def test_the_lines_memo_tags_its_departments_tickets_by_itself(_on):
    st = core.store(); level(st, 10, ctr=0.035)                                              # packaging (D5) is the weakest
    n, memos = RISK.run(NOW, st); wid = dl_rows(st)[0]["id"]
    def ticket(k, tag, at):      # a knowledge ticket of the Council to D5 (D5 has no setting lever that moves without his tap)
        it = {"kind": "technique", "title": f"A packaging technique number {k}", "summary": "Put the strongest claim of the video in the title so that the viewer knows what is promised.", "departments": ["D5"], "stages": ["packaging"],
              "evidence": [{"source": "a dated study", "date": "2026-06-01", "type": "measured"}]}
        return MEM.write({"type": "ticket", "from_dept": "C", "to_depts": ["D5"], "subject": f"Accept packaging technique {k}{tag}",
                          "body": {"lever_class": "A", "target": f"palace:packaging-{k}", "value": it, "acceptance_test": "the next video passes its check", "rollback": "retire the item"},
                          "done_when": "verified or rolled back"}, st, at)
    before = ticket(0, " (before)", NOW - dt.timedelta(hours=1))
    for m in memos:
        if m["dedupe_key"] == "risk|dept_line": MEM.write(m, st, NOW)                          # Strategy files Out.memos: the memo exists from NOW on
    t1 = ticket(1, " (first)", NOW + dt.timedelta(hours=1)); t2 = ticket(2, " (second)", NOW + dt.timedelta(hours=1)); now = NOW + dt.timedelta(hours=2)
    r1 = EX.apply(MEM.get(t1["id"], st), st=st, now=now); assert r1 not in ("queued", "refused"), EX._get(t1["id"], st)["note"]
    assert EX._get(t1["id"], st)["decision_ref"] == wid                                        # written by the engine, not by a model or a hand
    assert EX.apply(MEM.get(t2["id"], st), st=st, now=now) == "queued"
    assert "the department line allows one unverified change a department" in EX._get(t2["id"], st)["note"] and EX._get(t2["id"], st)["decision_ref"] == wid
    EX.apply(MEM.get(before["id"], st), st=st, now=now); assert EX._get(before["id"], st)["decision_ref"] == ""      # written before the memo: not the line's
