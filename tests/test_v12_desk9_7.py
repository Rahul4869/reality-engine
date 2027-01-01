"""v12 B9 step 7 - THE DESK ON BOTH SCREENS (DESIGN_B9 3.L.3; 03 line 130; issues 43, 56, 205): each input's clock on the page, ONE desk line in the
morning head, the time of the message that really went, an answer no message carried said by ONE card (K4), "what came of it" said once.
Times are passed as `now=` or fixed by monkeypatch; no clock and no randomness."""
import datetime as dt, pathlib
import pytest
from whatifs import core, notify as NT, digests as DG, dash as DS, contract as CON, wa as WA, publish as PUB
from whatifs.org import desk as DESK, memos as MEM, strategy as STR, execute as EX, rnd as RND

T0 = "2026-11-27T12:00:00Z"
H = dt.timedelta(hours=1)
def T(s): return core.parse_iso(s)

@pytest.fixture(autouse=True)
def _clock_on(fresh_store, setting, monkeypatch):
    setting("DESK_CLOCK_ON", "TRUE"); setting("STRATEGY_ON", "TRUE"); setting("TWO_SCREENS_ON", "TRUE")
    monkeypatch.setattr(DESK, "now_utc", lambda: T(T0))
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)

def _row(n, **kw):
    r = {"n": n, "ts": "2026-11-26T10:00:00Z", "sha": f"s{n}", "verbatim": f"Input number {n}, please.", "verdict": "", "how": "", "memo": "", "ticket": "",
         "action": "", "briefed": "", "channel": "sheet", "card": "", "ref": f"sheet|s{n}", "due": "", "late": ""}
    r.update(kw); core.store().append("Owner_Desk", [r]); return r
def _get(n): return next(r for r in core.store().rows("Owner_Desk") if str(r.get("n")) == str(n))
def _answered(n, at, **kw):
    """A row answered at `at`: its verdict and reason, its owner memo closed by the desk at that time (the memo's `updated`)."""
    _row(n, ts=core.iso(at - H), due=core.iso(at + H), verdict="TAKEN", how="kept as a standing wish for the look", **kw)
    m = DESK._memo(n, f"Input number {n}, please.", "a wish about the look", at); DESK._close(m["id"], n, at)
    core.store().update("Owner_Desk", "n", n, {"memo": m["id"]}); return m["id"]
def _kind(k): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == k]

def test_the_inputs_carry_their_clock():
    _row(1, verdict="TAKEN", how="kept", due="2026-11-27T04:30:00Z")
    _row(2, due="2026-11-28T04:30:00Z")
    _row(3, due="2026-11-27T04:30:00Z", late="2026-11-27T06:00:00Z A1")
    assert {i["n"]: i["clock"] for i in DS._inputs(True)} == {1: "answered", 2: "due Sat 28 Nov", 3: "late - you were told"}

def test_off_the_inputs_have_no_clock_key(setting):
    _row(1, due="2026-11-28T04:30:00Z"); setting("DESK_CLOCK_ON", "FALSE")
    got = DS._inputs(True)
    assert got and all("clock" not in i for i in got)

def test_the_page_shows_the_clock():
    page = (pathlib.Path(__file__).resolve().parents[1] / "mission_control" / "mission_control.html").read_text(encoding="utf-8")
    assert '${i.clock ? " - " + esc(i.clock) : ""}' in page
    assert '"Kept word for word" : S.desk.line)}' in page      # 1 Jan 2027 (97480c67): his own line alone stands there, the count of the memos is off the page

def test_the_page_gets_the_desks_line_and_the_memos_line(setting):
    _row(1, due="2026-11-28T04:30:00Z")
    d = DS.build_snapshot()["desk"]
    assert d["line"] == DESK.summary() == "0 of 1 inputs answered, 0 told late, 1 waiting inside their hour"
    assert d["memos"].startswith("The organisation's memos: ") and d["memos"].endswith(" at your level") and "late" not in d["memos"]
    setting("DESK_CLOCK_ON", "FALSE")
    assert DS._desk(True) == {"line": "", "memos": ""}

def test_the_head_says_what_waits_and_its_hour():
    _row(1, verdict="TAKEN", how="kept", due="2026-11-27T04:30:00Z")
    _row(2, due="2026-11-28T04:30:00Z")
    h = DG.head("daily", T(T0))
    assert "Your desk: 1 answered, 1 waiting (the oldest is due Sat 28 Nov), 0 late." in h
    assert "Answers to your inputs" not in h

def test_the_head_has_no_desk_line_when_nothing_waits():
    _row(1, verdict="TAKEN", how="kept", due="2026-11-27T04:30:00Z")
    h = DG.head("daily", T(T0))
    assert "Answers to your inputs: 1" in h and "Your desk" not in h

def test_a_full_head_still_carries_the_desk_line(monkeypatch):
    """CODEREVIEW_B9_2 C: the head is cut to 700 characters - the desk line is never the part that is cut (its slot is reserved, the last line)."""
    from whatifs import scoreboard as SB
    monkeypatch.setattr(SB, "line", lambda now=None: "Scoreboard: " + "x" * 690)
    _row(1, due="2026-11-26T04:30:00Z", late="2026-11-26T05:30:00Z the money for reading your inputs is used up")
    h = DG.head("daily", T(T0))
    assert len(h) <= 700 and h.splitlines()[-1].startswith("Your desk:"), h

def test_a_sent_message_is_on_record(monkeypatch, setting):
    monkeypatch.setattr(WA, "push", lambda *a, **k: "")
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    DG._send_new("daily", T(T0))
    assert core.S("DESK_BRIEF_WENT") == T0
    setting("DESK_BRIEF_WENT", "")
    def boom(*a, **k): raise RuntimeError("the mail did not go")
    monkeypatch.setattr(PUB, "email", boom)
    DG._send_new("daily", T(T0) + H)
    assert core.S("DESK_BRIEF_WENT") == ""

def test_an_answer_never_briefed_fails(setting):
    a = T(T0) - 73 * H; _answered(1, a); setting("DESK_BRIEF_WENT", core.iso(a + H))
    assert DESK.unsaid(T(T0)) == 0 and not _kind("desk_late")
    assert "input 1 was answered and no message carried the answer to him" in DESK.issues(T(T0))

def test_a_stored_row_with_no_memo_is_not_judged_by_k4():
    """RULINGS_U3r B (i) (CODEREVIEW_B9_2 B i): K4 judges an ANSWER against its memo's closing time (DESIGN_B9 195, 777-779, typed with `r.get("memo")`).
    Every row with a verdict and no memo is STORED (take 86/91, weigh_row 447/449/453): not an answer (FIX-B9a, `summary`) and with no answer time - so
    no K4 line and no card of `unsaid`, however old; the PASS line names it as kept as stored."""
    _row(1, ts=core.iso(T(T0) - 100 * H), due=core.iso(T(T0) - 90 * H), verdict="STORED", how="Your input 1 is stored; it could not be filed (boom)")
    assert DESK.issues(T(T0)) == [] and DESK.unsaid(T(T0)) == 0 and not _kind("desk_late")
    assert "1 kept as stored (not answered)" in DESK.summary(T(T0))

def test_an_answer_inside_two_mornings_fails_nothing():
    _answered(1, T(T0) - 47 * H)
    assert DESK.issues(T(T0)) == [] and DESK.unsaid(T(T0)) == 0 and not _kind("desk_late")

def test_an_answer_no_message_carried_is_said_by_one_card(setting):
    a = T(T0) - 49 * H; _answered(1, a)
    said = next(x for x in DESK.lines(T(T0)) if x.startswith("Your input 1 ("))
    DESK.tick(T(T0))
    rows = _kind("desk_late")
    assert len(rows) == 1 and rows[0]["text"].startswith(said) and "No morning message has gone since" in rows[0]["text"]
    assert rows[0]["tier"] == "week" and rows[0]["urgent"] != "TRUE"
    assert _get(1)["briefed"] == T0
    DESK.tick(T(T0) + H)
    assert len(_kind("desk_late")) == 1 and DESK.issues(T(T0) + H) == []
    _answered(2, a); setting("DESK_BRIEF_WENT", core.iso(a - H))      # a message went, but BEFORE the answer: it could not carry it
    DESK.tick(T(T0) + 2 * H)
    assert len(_kind("desk_late")) == 2 and _get(2)["briefed"] and DESK.issues(T(T0) + 2 * H) == []

def test_what_came_of_it_is_said_once(monkeypatch):
    text = "make 8 shorts a month"; rec = DESK.recognise(text); assert rec
    _row(1, verbatim=text, verdict="ADOPTED", how="taken", ticket="M-T1", due="2026-11-27T04:30:00Z", briefed="2026-11-26T12:00:00Z")
    monkeypatch.setattr(EX, "state_of", lambda tid, st=None: None)
    monkeypatch.setattr(MEM, "get", lambda mid, st=None, rs=None: {"id": mid, "status": "resolved", "resolution": {"kind": "lever_verified"}})
    monkeypatch.setattr(STR, "_cell", lambda key: str(rec[1]))
    DESK._next_steps(core.store(), T(T0))
    r = _get(1); assert r["how"].count(DESK.CAME) == 1 and r["briefed"] == ""
    assert DESK.CAME + "the channel now makes 8 Shorts a month, as you asked" in r["how"] and "SHORTS_PER_MONTH" not in r["how"]
    core.store().update("Owner_Desk", "ref", "sheet|s1", {"briefed": T0})
    DESK._next_steps(core.store(), T(T0) + H)
    r = _get(1); assert r["how"].count(DESK.CAME) == 1 and r["briefed"] == T0

def test_every_request_the_desk_reads_has_its_plain_words():
    assert {k for _p, k in DESK.PATTERNS} == set(DESK.DONE)
    assert DESK.done_words("SHORTS_PER_WEEK", "1") == "1 Short a week"
    assert DESK.done_words("STANDARD_MAX_LONG_PER_MONTH", "4") == "4 long videos a month"

def test_an_answered_input_is_not_researched_again():
    st = core.store(); _row(1, verdict="TAKEN", how="kept")
    m = DESK._memo(1, "More night sky in the Shorts.", "a wish about the look", T(T0))
    assert any(g["ref"] == m["id"] for g in RND.gaps(st, T(T0)))
    DESK._close(m["id"], 1, T(T0))
    assert not any(g["ref"] == m["id"] for g in RND.gaps(st, T(T0) + H))

def test_the_creative_review_card_has_its_default(monkeypatch):
    monkeypatch.setattr(NT, "DEFAULTS", {}); monkeypatch.setattr(NT, "HANDLERS", {})
    CON.register()
    assert NT.DEFAULTS.get("creative_review") is CON._review_silence

def test_a_silent_hold_card_leaves_an_open_card(monkeypatch):
    monkeypatch.setattr(NT, "now_utc", lambda: T(T0))
    CON.owner_card("EP9", "script", [("hook", "weak")])
    CON._silence_no("EP9", "the final check failed")
    NT.expire_defaults(T(T0) + 30 * 24 * H)
    left = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "contract_hold" and r.get("episode_id") == "EP9" and r.get("status") == "OPEN"]
    sil = [r for r in left if str(r.get("dedupe_key") or "").startswith("silence|EP9")]      # the silence card ITSELF: the owner card's own card stays open too (T-B9-4 DOUBTS)
    assert sil and not sil[0].get("expires_at"), left      # FIX-B9a (CR-B9 item 11): STRICTER - the card itself stays open with no expiry (X7-205 caught)


# ------------------------------------------------------------------ step 7b (DESIGN_B9 3.N.2, issue 43): a Review Board verdict reaches "Research & observations"
def _board_round():
    """The Board's real road, by the harness of its own tests (tests/test_v12_rnd.py `_round`): R&D's daily and weekly runs, then one Board session."""
    from whatifs.org import runner as RUN, board as BRD
    RUN.work("D2", "daily", "", RND.daily); RUN.run("D2", "weekly", RND.deep, budget="org"); return RUN.run("D3", "assess", BRD.assess, budget="org")

def _board_items(o): return [i for i in (o.get("items") or []) if str(i.get("text")).startswith("Review Board: ")]

def test_a_board_verdict_reaches_observations():
    from whatifs import owner_view as OV
    assert _board_round().ok
    ms = MEM.rows(core.store()); am = [m for m in ms if m["type"] == "assessment_memo"]; subj = {m["id"]: m["subject"] for m in ms}
    items = _board_items(OV.observations())
    assert len(am) == 2 and len(items) == 2, (len(am), items)                    # the Board's real road writes two assessments (test_v12_rnd 196); _board shows the newest two
    want = sorted(f"Review Board: {a['body']['verdict']} - {subj[a['body']['memo_ref']]}" for a in am)
    assert sorted(i["text"] for i in items) == want, (items, want)              # the stored verdict, as the code computed it, and what was assessed in words
    assert all(i["kind"] == "observed" and i["src"].startswith("Review Board (the verdict is computed by code") for i in items)
    assert not [a["id"] for a in am for i in items if a["id"] in i["text"]]     # a memo id is never shown to him
    assert "Review Board: " in OV.render("observations", OV.build())

def test_a_verdict_the_code_does_not_confirm_is_not_shown(monkeypatch):
    from whatifs import owner_view as OV
    from whatifs.org import board as BRD
    assert _board_round().ok
    real = MEM.rows
    def forged(st=None):                                                        # the stored scores edited, as the research check's own test does (test_v12_rnd 269)
        return [dict(m, body=dict(m["body"], scores=dict(m["body"]["scores"], impact=1.0))) if m["type"] == "assessment_memo" else m for m in real(st)]
    monkeypatch.setattr(MEM, "rows", forged)
    am = [m for m in MEM.rows(core.store()) if m["type"] == "assessment_memo"]
    assert len(am) == 2 and all(BRD.assessment_issues(a) for a in am)
    assert _board_items(OV.observations()) == []

def test_no_assessment_no_line():
    from whatifs import owner_view as OV
    o = OV.observations()
    assert _board_items(o) == [] and not [i for i in o.get("items") or [] if "Review Board" in str(i)]
    assert o.get("empty") == "Observations start after the first videos have 48-72 hours of analytics."

def test_the_old_send_stamps_both(setting, monkeypatch):
    """FIX-B9a (CR-B9 item 9): both sends stamp the answers shown (strategy.briefed) and keep the time the message went (desk.went), each in its own
    try - a failed write of the time never skips the stamp; the old send keeps the time too."""
    called = []
    monkeypatch.setattr(STR, "briefed", lambda now=None, *a, **k: called.append(now))
    DG._send_old("daily", now=T(T0)); assert core.S("DESK_BRIEF_WENT") == T0 and called == [T(T0)], (core.S("DESK_BRIEF_WENT"), called)
    def boom(now=None): raise RuntimeError("the Settings tab did not answer")
    monkeypatch.setattr(DESK, "went", boom)
    DG._send_old("daily", now=T(T0) + H); DG._send_new("daily", T(T0) + 2 * H)
    assert called == [T(T0), T(T0) + H, T(T0) + 2 * H], called

@pytest.mark.parametrize("sender", ["old", "new"])
def test_a_failed_stamp_never_skips_the_time_it_went(monkeypatch, sender):
    """READERS_B9_tg 4: strategy.briefed and desk.went each have their OWN try in both senders - a raising `briefed` (the stamp) never skips `went`, so
    DESK_BRIEF_WENT is the time the message went (else owner_memos_honoured fails 'no message carried the answer' though one did)."""
    def boom(now=None, *a, **k): raise RuntimeError("the Settings tab did not answer")
    monkeypatch.setattr(STR, "briefed", boom)
    assert core.S("DESK_BRIEF_WENT") == ""
    if sender == "old": DG._send_old("daily", now=T(T0))
    else: DG._send_new("daily", T(T0))
    assert core.S("DESK_BRIEF_WENT") == T0, (sender, core.S("DESK_BRIEF_WENT"))

def test_a_stored_row_is_not_counted_answered():
    """FIX-B9a (CR-B9 item 13): a row kept as STORED (three failed tries) is not an answer - neither on the page nor in the check's PASS line."""
    r = _row(1, verdict="STORED", how="stored word for word; kept as stored after the third try", due=T0)
    assert DESK.clock(r) == "kept as stored - not answered", DESK.clock(r)
    assert DESK.summary() == "0 of 1 inputs answered, 0 told late, 0 waiting inside their hour, 1 kept as stored (not answered)", DESK.summary()

def test_the_silence_card_carries_no_expiry_with_screens_off(setting, monkeypatch):
    """FIX-B9a (CR-B9 item 11, X7-205): the silence card is a hold - it never closes by time, with TWO_SCREENS_ON off too (notify's shaping, which
    drops any expiry of a hold, runs only while it is on)."""
    setting("TWO_SCREENS_ON", "FALSE"); monkeypatch.setattr(NT, "now_utc", lambda: T(T0))
    CON.owner_card("EP8", "script", [("hook", "weak")]); CON._silence_no("EP8", "the final check failed")
    sil = [r for r in core.store().rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith("silence|EP8")]
    assert sil and not sil[0].get("expires_at"), sil
