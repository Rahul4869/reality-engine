"""v12 B9 - THE MISSING TESTS OF CODEREVIEW_B9_1 finding 15 (parts a to k; part l is a NEEDS RULING in TYPED_B9): each pins a line of the desk that a planted fault
used to leave alive - the clock's words, the morning head's desk line, LATE's third reason, the K4 edges, the cells' non-default values, the CAME line in the
brief, the Board's D3 filter, apply-now's urgency and road, the memos line, the maker's usable line, the page's click line. Times are passed as `now=`
or fixed by monkeypatch; no clock and no randomness."""
import datetime as dt, pathlib
import pytest
from whatifs import core, notify as NT, dash as DS, scoreboard as SB, maker as MK
from whatifs.org import desk as DESK

T0 = "2026-11-27T12:00:00Z"
H = dt.timedelta(hours=1)
SEC = dt.timedelta(seconds=1)
ROOT = pathlib.Path(__file__).resolve().parents[1]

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
def _kind(k): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == k]
def _answered(n, at, ts=None):
    """A row answered at `at`: its verdict and reason, its owner memo closed by the desk at that time (the memo's `updated`)."""
    _row(n, ts=ts or core.iso(at - H), due=core.iso(at + H), verdict="TAKEN", how="kept as a standing wish for the look")
    m = DESK._memo(n, f"Input number {n}, please.", "a wish about the look", at); DESK._close(m["id"], n, at)
    core.store().update("Owner_Desk", "n", n, {"memo": m["id"]}); return m["id"]

# ---------------------------------------------------------------- (a) clock()
def test_the_clock_says_not_answered_yet_once_past_its_hour():
    r = {"due": "2026-11-27T04:30:00Z"}; d = T(r["due"])
    assert DESK.clock(r, d) == "due Fri 27 Nov"                                     # on the hour itself: still inside it
    assert DESK.clock(r, d + SEC) == "due Fri 27 Nov, not answered yet: the next run answers it or tells you why"

def test_a_row_with_no_promised_hour_has_no_clock():
    assert DESK.clock({}, T(T0)) == "" and DESK.clock({"due": ""}, T(T0)) == ""

# ---------------------------------------------------------------- (b) brief_line
def test_the_head_line_with_only_a_late_input():
    _row(1, due="2026-11-27T04:30:00Z", late="2026-11-27T06:00:00Z A1")
    assert DESK.brief_line(T(T0)) == "Your desk: 0 answered, 0 waiting, 1 late."

def test_the_head_line_names_the_oldest_of_two_waiting_inputs():
    _row(1, due="2026-11-28T04:30:00Z"); _row(2, due="2026-11-27T04:30:00Z")      # the older hour is the LATER row
    assert DESK.brief_line(T(T0)) == "Your desk: 0 answered, 2 waiting (the oldest is due Fri 27 Nov), 0 late."

# ---------------------------------------------------------------- (c) the page's click line
def test_a_tap_on_a_program_switch_flips_the_program_box_not_the_settings_box():
    page = (ROOT / "mission_control" / "mission_control.html").read_text(encoding="utf-8")
    line = 'box = t.dataset.box === "program" ? S.program : S.settings, nv = !box[k]'
    assert page.count(line) == 1 and page.count('data-box="program"') == 1      # the switch row names the box; the click reads the same box

# ---------------------------------------------------------------- (d) LATE's third reason
def test_a_late_input_with_no_reason_on_its_row_is_told_the_third_reason():
    assert DESK.late_reason({"how": ""}) == ("its answer could not be written yet", "it is weighed again at the next run")
    _row(1, due=core.iso(T(T0) - 2 * H))
    assert DESK.late(T(T0)) == ["1"]
    cards = _kind("desk_late"); assert len(cards) == 1, cards
    assert "Your input 1 has no answer yet: its answer could not be written yet. What happens next: it is weighed again at the next run." in cards[0]["text"]

# ---------------------------------------------------------------- (e) the K4 edges
def test_an_answer_exactly_two_mornings_old_is_not_yet_said_and_one_second_later_is():
    a = T(T0) - 100 * H; _answered(1, a)
    assert DESK.unsaid(a + 48 * H) == 0 and not _kind("desk_late") and _get(1)["briefed"] == ""
    assert DESK.unsaid(a + 48 * H + SEC) == 1 and len(_kind("desk_late")) == 1 and _get(1)["briefed"]

def test_the_check_fails_only_after_seventy_two_hours():
    a = T(T0) - 100 * H; _answered(1, a)
    assert DESK.issues(a + 72 * H) == []
    assert "input 1 was answered and no message carried the answer to him" in DESK.issues(a + 72 * H + SEC)

def test_an_answer_with_no_line_to_say_makes_no_card_and_no_stamp():
    a = T(T0) - 49 * H; _answered(1, a, ts="2026-11-28T00:00:00Z")                # his row is dated after `now`: the brief's answers do not list it yet
    assert DESK.lines(T(T0)) == []
    assert DESK.unsaid(T(T0)) == 0 and not _kind("desk_late") and _get(1)["briefed"] == ""

# ---------------------------------------------------------------- (f) the two cells at a non-default value
def test_the_answer_hours_cell_sets_the_promised_hour(setting):
    assert DESK._due_of(T(T0)) == T("2026-11-28T03:30:00Z")                        # default: the next morning message (9:00 IST)
    setting("DESK_ANSWER_H", "2"); assert DESK._due_of(T(T0)) == T(T0) + 2 * H

def test_the_grace_cell_sets_when_a_late_notice_is_due(setting):
    setting("DESK_LATE_GRACE_H", "3"); _row(1, due=core.iso(T(T0) - 2 * H))
    assert DESK.late(T(T0)) == [] and not _kind("desk_late")
    assert DESK.late(T(T0) + H) == ["1"] and len(_kind("desk_late")) == 1

def test_the_grace_cell_moves_the_checks_edge(setting):
    setting("DESK_LATE_GRACE_H", "3"); _row(1, due=core.iso(T(T0) - 26 * H))      # edge = 3 + 24 = 27 h past the hour
    assert DESK.issues(T(T0)) == []
    assert "input 1 has no answer a day after its hour and he was not told" in DESK.issues(T(T0) + 2 * H)

def test_the_grace_cell_moves_the_hold_on_the_watchdogs_card(setting):
    setting("DESK_LATE_GRACE_H", "3"); _row(1, memo="M-T1", due=core.iso(T(T0) - 26 * H))
    assert DESK.holds("M-T1", None, T(T0)) is True
    assert DESK.holds("M-T1", None, T(T0) + 2 * H) is False

# ---------------------------------------------------------------- (g) the CAME line reaches the brief
def test_what_came_of_it_reaches_the_briefs_answers():
    _row(1, verdict="ADOPTED", how=f"kept as a standing wish; {DESK.CAME}the channel now makes 8 Shorts a month, as you asked")
    got = DESK.lines(T(T0)); assert len(got) == 1, got
    assert "TAKEN - kept as a standing wish; what came of it: the channel now makes 8 Shorts a month, as you asked." in got[0]

# ---------------------------------------------------------------- (h) owner_view _board
def test_the_board_view_is_d3_assessments_only_and_the_newest_two(monkeypatch):
    from whatifs import owner_view as OV
    from whatifs.org import memos as MEM, board as BRD
    def mk(i, dept, day, typ="assessment_memo"):
        return {"id": i, "subject": f"subject of {i}", "created": f"2026-11-{day}T10:00:00Z", "type": typ, "from_dept": dept, "body": {"memo_ref": "", "verdict": "pass"}}
    ms = [mk("A1", "D3", 20), mk("A2", "D3", 21), mk("A3", "D3", 22), mk("X5", "D5", 25), mk("R3", "D3", 26, "research_memo")]
    monkeypatch.setattr(MEM, "find", lambda *a, **k: list(ms)); monkeypatch.setattr(BRD, "assessment_issues", lambda m: [])
    assert [m["id"] for m in OV._board()] == ["A3", "A2"]

# ---------------------------------------------------------------- (i) apply-now: urgent, and the hours road
def _plant_bar_met():
    core.store().append("Scoreboard", [{"src": "test", "date": "2026-11-27", "subs": 1010, "hours": 4010, "shorts_90": 0}])
    return dt.datetime(2026, 11, 27, 4, 0, tzinfo=dt.timezone.utc)

def test_the_apply_card_is_urgent():
    now = _plant_bar_met(); assert SB.apply_now(now)
    rows = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "ypp_tier"]
    assert len(rows) == 1 and rows[0]["urgent"] == "TRUE" and rows[0]["tier"] == "now", rows

def test_the_apply_card_names_the_hours_road_when_the_hours_met_the_bar():
    now = _plant_bar_met(); SB.apply_now(now)
    text = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "ypp_tier"][0]["text"]
    assert "1,010 of 1,000 subscribers and 4,010.0 of 4,000 long watch hours in 12 months." in text and "Shorts views" not in text, text

# ---------------------------------------------------------------- (j) dash's memos line
def test_the_memos_line_puts_each_number_in_its_place(monkeypatch):
    from whatifs.org import memos as MEM
    monkeypatch.setattr(MEM, "stats", lambda *a, **k: {"live": 5, "overdue": 2, "with_owner": 1})
    assert DS._desk(True)["memos"] == "The organisation's memos: 5 open, 2 past their own clock, 1 at your level"

# ---------------------------------------------------------------- (k) maker.refusal on a usable line
def test_a_usable_line_of_his_is_no_refusal(setting):
    setting("MAKER_LINE_ON", "TRUE"); setting("OWNER_VERDICT_ON", "TRUE")
    st = core.store(); st.append("Ladder", [{"id": "SHP", "topic": "kettles", "title": "Kettle Short", "state": "PROMOTED"}])
    st.append("Owner_Verdicts", [{"ref": "SHP", "kind": "short", "title": "Kettle Short", "topic": "kettles", "maker_line": "I would keep it for one day, then beg for gravity back.",
                                  "line_seen": "2026-11-20T10:00:00Z", "line_used": "", "told": ""}])
    assert MK.refusal({"ladder": "SHP"}) is None
    st.update("Owner_Verdicts", "ref", "SHP", {"maker_line": "Subscribe for more."})
    no = MK.refusal({"ladder": "SHP"}); assert no and no["ref"] == "SHP" and no["why"]
