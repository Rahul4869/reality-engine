"""v12 V5 step 8: a counted pattern becomes ONE trial through the arm book's one writer; its policy reading is a page of YouTube's own, its day and
the sentence relied on, read from the Palace item's own record and taken only by the arm book's own door (RULINGS_U2e 1, U2f 2, U1h 3); the one line."""
import datetime as dt, json
import pytest
from whatifs import core, observatory as OBS, aspects as ASP
from whatifs.org import memos as MEM, palace as PAL, strategy as STR

NOW = dt.datetime(2026, 11, 27, 12, 0, tzinfo=dt.timezone.utc)
D = dt.timedelta(days=1)
TR = {t["id"]: t for t in ASP.TRAITS}
URL = "https://support.google.com/youtube/answer/1311392"
Q = "Content that is mass-produced or repetitive is not eligible for monetisation."
SEED = next(x for x in PAL.seed_items()[0] if x.get("kind") == "policy_rule" and any(e.get("url") == URL for e in x.get("evidence") or []))
SHORT = next(t["id"] for t in ASP.TRAITS if t["for"] == "short" and t["rule"])
NORULE = next(t["id"] for t in ASP.TRAITS if t["for"] != "short" and not t["rule"])


def ans(tid, has):
    t = TR[tid]; q = ASP.QUESTIONS[t["q"]]
    if t["test"][0] == "yes": return {t["q"]: bool(has)}
    vals = t["test"][1]; return {t["q"]: vals[0] if has else next(v for v in q["values"] if v not in vals)}

def plant(tid="t29", kind="long"):
    """Ten pairs from six channels, the hit has trait `tid` and its sibling not: a pattern (as test_v12_v5_7's first test)."""
    core.store().append(OBS.TAB, [
        {"id": f"OBP-{tid}-{i:03d}", "week": "2026-W48", "ring": "lane", "chan": "", "chan_h": f"ch{i % 6:02d}", "small": "", "kind": kind,
         "hit_id": f"h{tid}{i:03d}", "sib_id": f"s{tid}{i:03d}", "hit_date": core.iso(NOW - (60 - i) * D), "sib_date": core.iso(NOW - (61 - i) * D),
         "collected": core.iso(NOW - dt.timedelta(minutes=500 - i)), "sheet_hit": json.dumps(ans(tid, True), sort_keys=True),
         "sheet_sib": json.dumps(ans(tid, False), sort_keys=True), "state": "watched", "inr": "0.00", "purged": ""} for i in range(10)])

def pattern(tid="t29", kind="long", web=False):
    """The Observatory's pattern memo on tab Memos (written as the run's memos are); `web` = a research memo of the web."""
    plant(tid, kind); st = core.store()
    rm = MEM.write(OBS.memo_for(tid, OBS.count(st, NOW)[tid], st, NOW), st, NOW)
    if web: st.update("Memos", "id", rm["id"], {"links": json.dumps({"verified": "rnd.verify"})})
    return rm

def assess(rid, verdict="test"):
    """The Board's assessment of a research memo (planted: the Board's own session runs in step 9's rehearsal week)."""
    core.store().append("Memos", [{"id": f"M-AS-{rid}-{verdict}", "type": "assessment_memo", "from_dept": "D3", "to_depts": json.dumps(["C"]),
                                   "subject": f"Assessment ({verdict})", "body": json.dumps({"verdict": verdict}), "constraints": "{}",
                                   "links": json.dumps({"research": rid}), "evidence": "[]", "acks": "[]", "resolution": "{}", "escalations": "[]",
                                   "status": "resolved", "level": 0}])

def rule(title="Policy rule one", finding=Q, url=URL, day="2025-07-15", old=None):
    """One accepted policy rule, planted with PAL.add (or replacing `old` with PAL.supersede); its finding lies in the item's record."""
    st = core.store(); it = {k: v for k, v in SEED.items() if k != "id"}
    it.update(title=title, evidence=[{"source": "YouTube Help", "url": url, "date": day, "type": "official", "finding": finding}])
    if old: PAL.supersede(old["id"], it, "build", st=st, now=NOW)
    else: PAL.add(it, "build", status="accepted", st=st, now=NOW)
    return next(r for r in PAL.rows(st) if r["title"] == title)

def cands(): return [r for r in core.store().rows(STR.CAND) if r.get("filed_by") == "observatory"]
def on(v="TRUE"): core.set_setting("OBSERVATORY_ON", v)


def test_a_test_verdict_on_a_pattern_memo_files_one_candidate_through_the_one_writer():
    on(); rm = pattern(); assess(rm["id"]); rule(); st = core.store()
    rows = STR.intake(NOW, st); mine = cands()
    assert len(mine) == 1 and [r["id"] for r in rows] == [mine[0]["id"]]
    r = mine[0]; how = json.loads(r["how"]); src = json.loads(r["sources"])
    assert r["kind"] == "machine" and r["state"] == "filed" and r["title"] == "Observatory: " + TR["t29"]["name"].replace("_", " ")
    assert how["target"] == "playbook:" + TR["t29"]["dept"] and how["count"]["a"] == 10 and 1 <= len(src) <= 6 and all(s["url"].startswith("https://") for s in src)

def test_an_accept_or_a_reject_files_nothing():
    rm = pattern(); assess(rm["id"], "accept"); assess(rm["id"], "reject"); rule()
    assert OBS.tested(core.store(), NOW) == []

def test_a_web_research_memo_with_a_test_verdict_files_nothing():
    rm = pattern(web=True); assess(rm["id"]); rule()
    assert OBS.tested(core.store(), NOW) == []

def test_the_same_assessment_files_once():
    on(); rm = pattern(); assess(rm["id"]); rule(); st = core.store()
    STR.intake(NOW, st); STR.intake(NOW + D, st)
    assert len(cands()) == 1 and len(OBS.tested(st, NOW + D)) == 1

def test_what_the_observatory_files_passes_the_arm_books_own_door():
    rm = pattern(); assess(rm["id"]); rule(); st = core.store()
    cs = OBS.tested(st, NOW); assert len(cs) == 1; c = cs[0]
    assert STR.policy_read(c["policy"]) == c["policy"] == {"url": URL, "date": "2025-07-15", "sentence": Q}
    row = STR.file(c, NOW, st)
    assert not row["state"].startswith("refused") and json.loads(row["policy"]) == c["policy"]

def test_a_finding_with_no_quoted_text_is_no_reading():
    rm = pattern(); assess(rm["id"]); r1 = rule(finding="no quoted text returned by the search tool"); st = core.store()
    assert OBS.policy_reading(st, NOW) == {} and OBS.tested(st, NOW) == []
    rule("Policy rule two", finding="quote: " + Q, old=r1)
    assert OBS.policy_reading(st, NOW)["sentence"] == Q and len(OBS.tested(st, NOW)) == 1

def test_a_reading_without_its_sentence_is_refused(monkeypatch):
    on(); rm = pattern(); assess(rm["id"]); st = core.store(); r = None
    for n, kw in enumerate(({"finding": "Too short."}, {"url": "https://x.org/policy"})):
        r = rule(f"Policy rule {n}", old=r, **kw)
        assert OBS.policy_reading(st, NOW) == {} and OBS.tested(st, NOW) == [] and STR.intake(NOW, st) == [] and cands() == [], kw
    # the third leg, a date in words: the Palace's own gate refuses to store it, and a record that carries it anyway is no reading
    with pytest.raises(PAL.PalaceError): rule("Policy rule 2", old=r, day="15 July 2025")
    monkeypatch.setattr(PAL, "body", lambda iid, st=None: {"evidence": [{"url": URL, "date": "15 July 2025", "type": "official", "finding": Q}]})
    assert OBS.policy_reading(st, NOW) == {} and OBS.tested(st, NOW) == [] and STR.intake(NOW, st) == [] and cands() == []

def test_the_reading_is_the_palaces_newest_official_policy_rule_with_its_page_and_date():
    st = core.store(); later = "Content made from templates gives the impression of mass production and is not monetisable."
    rule("Policy rule old"); new = rule("Policy rule new", finding="quote: " + later, day="2025-09-01")
    assert OBS.policy_reading(st, NOW) == {"url": URL, "date": "2025-09-01", "sentence": later}
    rule("Policy rule new, moved", finding=later, url="https://x.org/policy", day="2025-09-01", old=new)
    assert OBS.policy_reading(st, NOW) == {"url": URL, "date": "2025-07-15", "sentence": Q}

def test_a_policy_rule_past_its_review_date_is_no_reading():
    rm = pattern(); assess(rm["id"]); r = rule(); st = core.store(); late = core.parse_iso(r["review_by"]) + D
    assert OBS.policy_reading(st, NOW)["url"] == URL and len(OBS.tested(st, NOW)) == 1
    assert OBS.policy_reading(st, late) == {} and OBS.tested(st, late) == []

def test_with_no_reading_in_the_palace_the_pattern_waits_and_is_filed_when_one_exists():
    on(); rm = pattern(); assess(rm["id"]); st = core.store()
    assert STR.intake(NOW, st) == [] and cands() == []
    rule(); STR.intake(NOW + D, st)
    assert [r["state"] for r in cands()] == ["filed"]

def test_a_shorts_ending_pattern_is_parked_by_the_arm_books_own_rule():
    on(); rm = pattern(SHORT, "short"); assess(rm["id"]); rule(); STR.intake(NOW, core.store())
    assert [r["state"] for r in cands()] == ["parked: a rulebook trial is judged on long videos only"]

def test_a_pattern_without_a_sentence_of_ours_is_parked_as_nothing_can_run_it():
    on(); rm = pattern(NORULE); assess(rm["id"]); rule(); STR.intake(NOW, core.store())
    assert [r["state"] for r in cands()] == ["parked: nothing in the pipeline can execute it yet"]

def test_the_trials_line_reads_seen_trying_due_and_carries_undo():
    rm = pattern(); assess(rm["id"]); rule(); st = core.store(); t = TR["t29"]
    cand = STR.file(OBS.tested(st, NOW)[0], NOW, st); row, memo = STR.decide_trial(cand, NOW, st)
    assert STR.text_of(row) == (f"Seen: {t['name'].replace('_', ' ')} - in 10 of 10 pairs of other channels' hits against their own normal videos (0 of them Shorts). "
                                f"Trying it in: the rulebook of the {t['dept']}, on the next long videos. Result due: after 8 videos. Nothing to do - tap Undo to stop it.")
    assert STR.text_of(dict(row, numbers=json.dumps({"candidate": "CAN-none"}))).startswith("Strategy decided: ")

def test_the_observatory_off_files_nothing():
    on("FALSE"); rm = pattern(); assess(rm["id"]); rule()
    assert STR._filed(NOW) == [] and STR.intake(NOW, core.store()) == [] and cands() == []
    on(); assert [c["filed_by"] for c in STR._filed(NOW)] == ["observatory"]

def test_the_stand_in_list_is_filed_with_a_real_reading():
    on(); core.set_setting("ARM_STAND_IN_ON", "TRUE"); cs = STR._filed(NOW)
    assert [c["filed_by"] for c in cs] == ["stand-in"] * 3 and all(isinstance(STR.policy_read(c["policy"]), dict) for c in cs)

def test_a_record_that_cannot_be_read_is_no_reading_and_stops_nothing(monkeypatch):
    on(); rm = pattern(); assess(rm["id"]); rule(); st = core.store(); real = PAL.body
    def boom(iid, st=None): raise OSError("the record store did not answer")
    monkeypatch.setattr(PAL, "body", boom)
    assert OBS.policy_reading(st, NOW) == {} and OBS.tested(st, NOW) == [] and STR.intake(NOW, st) == [] and cands() == []
    monkeypatch.setattr(PAL, "body", real); STR.intake(NOW + D, st)
    assert [r["state"] for r in cands()] == ["filed"]

def test_the_policy_reading_asks_the_palaces_guard_and_the_review_day():
    st = core.store(); r = rule()
    assert OBS.policy_reading(st, NOW) == {"url": URL, "date": "2025-07-15", "sentence": Q}                     # (i) as planted
    assert OBS.policy_reading(st, core.parse_iso(r["review_by"]) + D) == {}                                      # (ii) past its review day
    st.update(PAL.TAB, "id", r["id"], {"superseded_by": "x"}); assert OBS.policy_reading(st, NOW) == {}          # (iii) a supersede whose status write was lost
    r2 = rule("Policy rule two", finding="quote: The older rule's own sentence, read on its own page.")
    rule("Policy rule three", finding="quote: The replacing rule's sentence, read on the same page.", old=r2)
    assert OBS.policy_reading(st, NOW)["sentence"] == "The replacing rule's sentence, read on the same page."    # (iv) a proper supersede: the new rule's

# ------------------------------------------------------------------ FIX-V5b: RULINGS_U2i item 2; finding 16
class _Brief:
    memos = []
    def take(self): return {}

def test_a_pattern_with_no_source_left_waits_and_goes_out_later(monkeypatch):
    monkeypatch.setattr(OBS, "now_utc", lambda: NOW); plant(); st = core.store()
    for r in st.rows(OBS.TAB): st.update(OBS.TAB, "id", r["id"], {"hit_id": "", "sib_id": "", "hit_date": "", "sib_date": "", "purged": core.iso(NOW)})
    key = OBS.memo_for("t29", OBS.count(st, NOW)["t29"], st, NOW)["dedupe_key"]
    out = OBS.run(_Brief())
    assert out.output["waiting_patterns"] == ["t29"] and out.output["patterns"] == [] and MEM.find(st, live=False, dedupe_key=key) == []
    st.append(OBS.TAB, [{"id": "OBP-t29-new", "week": "2026-W48", "ring": "lane", "chan": "", "chan_h": "ch04", "small": "", "kind": "long",
                         "hit_id": "ht29new", "sib_id": "st29new", "hit_date": core.iso(NOW - 12 * D), "sib_date": core.iso(NOW - 13 * D),
                         "collected": core.iso(NOW - dt.timedelta(minutes=10)), "sheet_hit": json.dumps(ans("t29", True), sort_keys=True),
                         "sheet_sib": json.dumps(ans("t29", False), sort_keys=True), "state": "watched", "inr": "0.00", "purged": ""}])
    out = OBS.run(_Brief()); m = out.memos[0] if out.memos else {}
    assert out.output["patterns"] == ["t29"] and out.output["waiting_patterns"] == [] and any(str(e.get("url") or "").startswith("https://") for e in m.get("evidence") or [])
    on(); rm = MEM.write(m, st, NOW); assess(rm["id"]); rule()
    assert len(OBS.tested(st, NOW)) == 1                                                # with its dated source it is handed on
    st.update("Memos", "id", rm["id"], {"evidence": json.dumps([e for e in m["evidence"] if not str(e.get("url") or "").strip()])})
    assert OBS.tested(st, NOW) == [] and (STR.intake(NOW, st) or True) and cands() == []

def test_the_arm_books_intake_reads_the_sheet_it_files_to(monkeypatch, tmp_path):
    on(); rm = pattern(); assess(rm["id"]); rule(); st = core.store()
    other = core.LocalStore(str(tmp_path / "other.json")); other.ensure_tabs()
    monkeypatch.setattr(OBS, "store", lambda: other); monkeypatch.setattr(STR, "store", lambda: other)
    rows = STR.intake(NOW, st)
    assert [r for r in rows if r.get("filed_by") == "observatory"] == cands() and len(cands()) == 1 and other.rows(STR.CAND) == []


def test_a_sent_pattern_whose_pairs_are_purged_never_waits(monkeypatch):
    """FIX-V5c (CODEREVIEW_V5_2 2, 6 f): a pattern already sent is never told as waiting when its pairs are purged; one never sent still waits."""
    monkeypatch.setattr(OBS, "now_utc", lambda: NOW); core.flush_log(); plant(); st = core.store(); n0 = len(st.rows("Run_Log"))
    out = OBS.run(_Brief()); assert out.output["patterns"] == ["t29"], out.output
    MEM.write(out.memos[0], st, NOW); plant(SHORT, "short")
    for r in st.rows(OBS.TAB): st.update(OBS.TAB, "id", r["id"], {"hit_id": "", "sib_id": "", "hit_date": "", "sib_date": "", "purged": core.iso(NOW)})
    out = OBS.run(_Brief())
    assert out.output["waiting_patterns"] == [SHORT] and out.measures["obs_waiting"] == 1 and out.output["patterns"] == [], (out.output, out.measures)
    core.flush_log(); assert not [r for r in st.rows("Run_Log")[n0:] if "pattern t29 waits" in json.dumps(r, default=str)]

def test_the_trials_line_reads_the_candidate_on_the_callers_sheet(tmp_path):
    """FIX-V5c (CODEREVIEW_V5_2 6 d): text_of reads the candidate on the Sheet it is given, not the main one."""
    rm = pattern(); assess(rm["id"]); rule(); st = core.store()
    cand = STR.file(OBS.tested(st, NOW)[0], NOW, st); row, memo = STR.decide_trial(cand, NOW, st)
    other = core.LocalStore(str(tmp_path / "other.json")); other.ensure_tabs()
    other.append(STR.CAND, [dict(next(c for c in st.rows(STR.CAND) if c.get("id") == cand["id"]))])
    st.update(STR.CAND, "id", cand["id"], {"filed_by": "arm"})
    assert STR.text_of(row, other).startswith("Seen: ") and STR.text_of(row).startswith("Strategy decided: ")

def test_a_pattern_whose_sources_have_no_date_is_not_handed_on():
    """FIX-V5c (CODEREVIEW_V5_2 6 i): a source with its url but no date is no dated source."""
    on(); rm = pattern(); assess(rm["id"]); rule(); st = core.store()
    assert len(OBS.tested(st, NOW)) == 1
    ev = MEM.get(rm["id"], st)["evidence"]
    st.update("Memos", "id", rm["id"], {"evidence": json.dumps([dict(e, date="") if isinstance(e, dict) else e for e in ev])})
    assert OBS.tested(st, NOW) == []
