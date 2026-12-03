"""v12 B6b step 10 - he and Strategy are heard (the redesign's section 6): his "not good" verdict with a line of his words, and a candidate the arm
book parked because nothing in the pipeline could execute it, are each taken up ONCE as an idea; only what the two families draft from the closed menu
can stand; the Council writes neither tab; the sources are a table (B7 and B9 add a row each). No clock: times are passed."""
import datetime as dt, json
import pytest
from whatifs import core, cli as CLI, models as M, contract as CON
from whatifs.org import memos as MEM, palace as PAL, strategy as STR, verdicts as VER
try: from whatifs.org import council as COUNCIL
except ImportError: COUNCIL = None          # red on the step's base: every test fails on its own

D = dt.timedelta(days=1)
URL = "https://support.google.com/youtube/answer/1311392"
WORDS = "The opening drags and the voice is far too flat for a case like this one."
def NOW(): return core.now_utc()

@pytest.fixture(autouse=True)
def _council_sits():
    core.set_setting("INVEST_CASE_ON", "TRUE")      # v12 B10 K8e: the Council is tested at real mode's value (core.py INVEST_CASE_ON TRUE)
    core.set_setting("COUNCIL_ON", "TRUE"); core.set_setting("ORG_SINCE", core.iso(NOW() - 30 * D)); core.set_setting("OWNER_VERDICT_ON", "TRUE")
    PAL.add({"kind": "policy_rule", "key": "policy|seat", "title": "YouTube's rule on inauthentic content", "summary": "YouTube demonetises mass-produced, repetitive content.",
             "departments": ["all"], "stages": ["all"], "topic_tags": ["policy", "youtube"], "priority": 2,
             "evidence": [{"source": "YouTube Help", "url": URL, "date": core.iso()[:10], "type": "official", "finding": "TEST: the sentence a filer would quote."}]}, "council", status="accepted")
    yield                                  # the Council LOADs only with knowledge it is served (tests/test_v12_council_8.py POLICY)

def st(): return core.store()
def round_(): return CLI.council_round()
def decisions(ref): return [m for m in MEM.rows() if m["type"] == "decision_memo" and m["from_dept"] == "C" and (m["links"] or {}).get("item") == ref]
def issues(d): return COUNCIL.decision_issues(d, {x["id"]: x for x in MEM.rows()}, st())
def spy(monkeypatch):
    seen, real = [], M.ask
    def ask(role, system, prompt, **kw):
        seen.append((role, prompt)); return real(role, system, prompt, **kw)
    monkeypatch.setattr(M, "ask", ask); return seen
def verdict(ref, word, text, title="The lighthouse case"):
    st().append(VER.TAB, [{"ref": ref, "title": title, "text": text, "seen": core.iso()[:10], "asked": core.iso()[:10], "verdict": word}])
def cands(): return [dict(r) for r in st().rows(STR.CAND)]
POL = {"url": URL, "date": core.iso()[:10], "sentence": "TEST: the sentence a filer would quote from the policy page."}
SRC = [{"url": "https://www.example.org/retention-study", "date": core.iso()[:10]}]


def test_his_not_good_line_is_heard_once(monkeypatch):
    seen = spy(monkeypatch)
    verdict("V-1", "not good", WORDS); verdict("V-2", "good", WORDS + " Keep it."); verdict("V-3", "bad", "Flat.")  # the control: one word of his is not a line (DESIGN 1487; RULINGS_U3i 1: "Too flat." is heard now - test_his_short_line_is_heard)
    o = COUNCIL.others(st(), NOW()); assert [i["ref"] for i in o] == ["verdict:V-1"] and o[0]["text"] == WORDS and o[0]["memo"] is None
    assert COUNCIL.due()
    round_()
    drafts = [p for r, p in seen if r.startswith("council_draft")]; jury = [p for r, p in seen if r in ("council_claude", "council_gemini")]
    assert drafts and all(WORDS in p for p in drafts)          # his words reach the two families that draft (the jury's block shows ABOUT + the option: _block)
    for p in jury:
        b = p[p.index("=== "):]
        assert "owner" not in b.lower() and "His " not in b and "verdict" not in b.lower()
    assert jury and all("THE IDEA AS WRITTEN" not in p for p in jury)          # RUL-U2i 6: the jury sees ABOUT + the option, never the idea's own text
    (d,) = decisions("verdict:V-1"); assert issues(d) == [] and d["body"]["memos_cited"] == ["verdict:V-1"]
    assert COUNCIL.others(st(), NOW()) == [] and CON.p_council_held({})[0] == "PASS"
    round_(); assert len(decisions("verdict:V-1")) == 1


def test_a_parked_candidate_is_heard_once_and_a_filed_one_never(monkeypatch):
    core.set_setting("STRATEGY_ON", "TRUE")
    p = STR.file({"kind": "subject", "title": "Cases from the lighthouse logs of the 1890s", "sources": SRC, "policy": POL}, NOW())
    f = STR.file({"kind": "machine", "title": "Say the promise in the first line", "sources": SRC, "policy": POL,
                  "how": {"lever_class": "C", "target": "rulebook:writer", "value": {"rule": "Say the promise in the first line of every long video."}}}, NOW())
    assert p["state"] == COUNCIL.PARKED and f["state"] == "filed"
    o = COUNCIL.others(st(), NOW()); assert [i["ref"] for i in o] == [f"cand:{p['id']}"]
    round_()
    (d,) = decisions(f"cand:{p['id']}"); assert issues(d) == [] and CON.p_council_held({})[0] == "PASS"
    assert COUNCIL.others(st(), NOW()) == [] and not decisions(f"cand:{f['id']}")
    if d["links"].get("candidate"):                                       # a drafted trial that stood: a NEW candidate filed by the Council
        new = [r for r in cands() if r["id"] == d["links"]["candidate"]]; assert new and new[0]["filed_by"] == "C" and new[0]["id"] not in (p["id"], f["id"])


def test_the_council_writes_neither_his_verdicts_nor_the_parked_row():
    core.set_setting("STRATEGY_ON", "TRUE")
    verdict("V-1", "not good", WORDS)
    p = STR.file({"kind": "subject", "title": "Cases from the lighthouse logs of the 1890s", "sources": SRC, "policy": POL}, NOW())
    before_v = [dict(r) for r in st().rows(VER.TAB)]; before_p = [r for r in cands() if r["id"] == p["id"]]
    round_()
    assert [dict(r) for r in st().rows(VER.TAB)] == before_v and [r for r in cands() if r["id"] == p["id"]] == before_p
    assert decisions("verdict:V-1") and decisions(f"cand:{p['id']}")


def test_the_sources_are_a_table():
    assert [n for n, _f in COUNCIL.SOURCES] == ["verdict", "arm_book", "repair"]          # a later batch that adds a source moves this pin BY DESIGN (v12 B7 step 5: + "repair")


def test_his_verdict_waits_when_no_drafter_answers(monkeypatch):
    """Code review 1 finding 6 (RULINGS_U2l): his "not good" line has no option of its own - when no drafter's reply was read it is NOT decided (nothing was
    looked for): it waits and is heard in a later session; with drafting off it waits the same way and is never closed on a switch."""
    ask0, last0, seen = M.ask, M.last_call, {}
    def ask(role, system, prompt, **kw): seen["role"] = role; return ask0(role, system, prompt, **kw)
    monkeypatch.setattr(M, "ask", ask)          # both families' drafts NOT counted (as tests/test_v12_council_7.py:111 does it for one family)
    monkeypatch.setattr(M, "last_call", lambda: dict(last0(), role="cheap") if str(seen.get("role") or "").startswith("council_draft") else last0())
    def rows(ref): return [r for r in st().rows(COUNCIL.LOG) if r.get("kind") == "decision" and r.get("item_ref") == ref]
    verdict("V-9", "not good", WORDS); round_()
    assert rows("verdict:V-9") == [] and "verdict:V-9" in [i["ref"] for i in COUNCIL.others(st(), NOW())]
    monkeypatch.setattr(M, "ask", ask0); monkeypatch.setattr(M, "last_call", last0)          # the drafters mended: the next session decides it
    for s in st().rows("Sessions"):
        if s.get("dept") == "C": st().update("Sessions", "id", s["id"], {"started": core.iso(NOW() - 8 * D)})
    round_(); assert len(rows("verdict:V-9")) == 1
    verdict("V-8", "not good", WORDS + " Again."); core.set_setting("COUNCIL_DIVERGE_ON", "FALSE")
    assert COUNCIL.others(st(), NOW()) == [] and "verdict:V-8" not in COUNCIL._heard(st()) and [r for r in st().rows(VER.TAB) if r["ref"] == "V-8"]


def test_a_decision_row_whose_memo_never_left_leaves_his_words_unheard():
    """Code review 1 finding 7 (c) (RULINGS_U2l): a "decision" Log row makes his words heard only when its decision memo was stored (self-healing)."""
    verdict("V-7", "not good", WORDS)
    st().append(COUNCIL.LOG, [{"ts": core.iso(), "session_id": "S-TEST", "kind": "decision", "item_ref": "verdict:V-7", "decision": "M-NEVERSTORED"}])
    assert "verdict:V-7" in [i["ref"] for i in COUNCIL.others(st(), NOW())]
    d = MEM.write(COUNCIL._decision("verdict:V-7", "TEST: his line", "No change: the test's stored decision.", "TEST: the set-up of a stored decision.", "none", [],
                                    ["verdict:V-7"], {"item": "verdict:V-7"}))
    st().append(COUNCIL.LOG, [{"ts": core.iso(), "session_id": "S-TEST", "kind": "decision", "item_ref": "verdict:V-7", "decision": d["id"]}])
    assert "verdict:V-7" not in [i["ref"] for i in COUNCIL.others(st(), NOW())]


def test_his_short_line_is_heard():
    """Code review 1 finding 14 (RULINGS_U2l 14; RULINGS_U3d 3; RULINGS_U3i 1): a "not good" line of his with two words and at least 8 characters is an idea
    ("boring intro", "too long", "Too flat."); one word ("boring", "terrible", "unwatchable"), or two words under 8 characters ("so dull" = 7), is not."""
    verdict("V-11", "bad", "boring intro"); verdict("V-12", "bad", "boring"); verdict("V-13", "bad", "terrible"); verdict("V-14", "bad", "Too flat.")
    verdict("V-15", "bad", "unwatchable"); verdict("V-16", "bad", "too long"); verdict("V-17", "bad", "so dull")
    refs = [i["ref"] for i in COUNCIL._his_verdicts(st(), NOW())]
    assert sorted(refs) == ["verdict:V-11", "verdict:V-14", "verdict:V-16"]


def test_a_memo_is_judged_before_a_source_at_the_same_urgency():
    """Code review 1 test gap 28, second half (FIX-B6b-e): room for ONE idea, a P2 creative memo and a parked candidate (a P2 source whose ref "cand:" sorts
    before "memo:") -> the memo is judged (the `i["memo"] is None` key of the ideas' sort); the candidate waits for the next session."""
    core.set_setting("STRATEGY_ON", "TRUE"); core.set_setting("COUNCIL_MAX_ITEMS", "1")
    p = STR.file({"kind": "subject", "title": "Cases from the lighthouse logs of the 1890s", "sources": SRC, "policy": POL}, NOW()); assert p["state"] == COUNCIL.PARKED
    m = MEM.write({"type": "creative_memo", "from_dept": "D5", "to_depts": ["C"], "urgency": "P2", "subject": "An idea from the packager c28",
                   "body": {"idea": "Open every case file on a single object the viewer sees first (idea c28).", "kind": "idea", "rationale": "The owner named objects as a breakout flavour."},
                   "owner_visible": False, "dedupe_key": "creative|c28"})
    assert [i["ref"] for i in COUNCIL.others(st(), NOW())] == [f"cand:{p['id']}"]
    round_()
    assert len(decisions(f"memo:{m['id']}")) == 1 and decisions(f"cand:{p['id']}") == []


# ---- READERS_B6b_sf 2 and 3, READERS_B6b_tg TG5 (job FIX-B6b-f) ----
def test_his_verdict_waits_when_a_drafter_keys_its_reply_off_no_ballot_letter(monkeypatch):
    """READERS_B6b_sf 2: a drafter whose reply has drafts under no ballot letter ("a", "IDEA A") was not read: his "not good" line waits, and the keys are counted."""
    real = M.ask
    def ask(role, system, prompt, **kw):
        out = real(role, system, prompt, **kw)
        if str(role).startswith("council_draft") and isinstance(out, dict): out = dict(out, drafts={str(l).lower() + "x": d for l, d in (out.get("drafts") or {}).items()} or {"a": {}})
        return out
    monkeypatch.setattr(M, "ask", ask)
    verdict("V-9", "not good", WORDS); round_()
    assert [r for r in st().rows(COUNCIL.LOG) if r.get("kind") == "decision" and r.get("item_ref") == "verdict:V-9"] == []
    assert "verdict:V-9" in [i["ref"] for i in COUNCIL.others(st(), NOW())]


def test_his_verdict_waits_when_no_drafter_drafts(monkeypatch):
    """READERS_B6b_tg TG5: both drafters answer an object with no drafts at all - nothing was drafted, so his line waits."""
    real = M.ask
    def ask(role, system, prompt, **kw):
        out = real(role, system, prompt, **kw)
        return {} if str(role).startswith("council_draft") else out
    monkeypatch.setattr(M, "ask", ask)
    verdict("V-9", "not good", WORDS); round_()
    assert [r for r in st().rows(COUNCIL.LOG) if r.get("kind") == "decision" and r.get("item_ref") == "verdict:V-9"] == []


def test_with_drafting_off_the_session_counts_the_lines_that_wait():
    """READERS_B6b_sf 3: with COUNCIL_DIVERGE_ON FALSE his "not good" lines wait (ruled) - and the session's measures say how many."""
    core.set_setting("COUNCIL_DIVERGE_ON", "FALSE"); verdict("V-8", "not good", WORDS); verdict("V-9", "not good", WORDS + " Again.")
    from tests.test_v12_council_8 import cm
    core.set_setting("STRATEGY_ON", "FALSE"); cm("idea", "c1"); round_()          # a memo in the inbox is what starts a session with drafting off
    from whatifs.org import runner as RUN
    ms = [json.loads(t.get("measures") or "{}") for t in st().rows(RUN.TTAB) if t.get("dept") == "C" and t.get("trigger") == "session"]
    assert ms and ms[-1].get("his_lines_waiting_drafting_off") == 2, (ms, [(r.get("dept"), r.get("trigger"), r.get("status"), r.get("error")) for r in st().rows("Sessions")], [(r.get("dept"), r.get("trigger")) for r in st().rows(RUN.TTAB)])
