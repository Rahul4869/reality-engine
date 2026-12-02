"""FX-E - the independent readers' findings of group E (N/CR_MG_E.md, SILENTFAIL_MG_E.md, TESTGAP_MG_E.md): the growth allowance sees every paid call of an
optimizer round and of the craft cards' replay; a round that stops leaves its row; the replay is a line of the month; a doctor reply with no edits list is no
clean script; the hook card is judged on the line that aired; doctor_learned never fails for a measure that could not run; the optimizer's duel and rewrite
checks are pinned. Fake models, planted rows, fixed times passed in, no keys, no network."""
import datetime as dt, os
import pytest
from whatifs import core, models as MDL, costguard as CG, governor as GOV, contract as CON, doctor as DOC
from whatifs.core import store, iso
from whatifs.org import learning as LRN, craftbook as CARDS
from tests.test_v12_learn_14b import Rig, widen, _open_exam, _made_shorts, NEWTEXT, NOW, DAY
from tests.test_v12_craftbook_f309 import _case, _vid, T0

REASON = "the opening names the stake in its first line"


@pytest.fixture(autouse=True)
def loop_on():
    core.set_setting("LEARN_LOOP_ON", "TRUE")


def _bill(monkeypatch, inr=2.0):
    """Every real `ask` leaves the Cost_Log row a paid call leaves: models.cost(..., role=getattr(_CUR, "task", "")) - the role as the call set it."""
    ra, rows = MDL.ask, []
    def ask(role, *a, **k):
        out = ra(role, *a, **k)
        rows.append({"ts": iso(), "episode_id": k.get("episode") or "", "item": "claude_sonnet", "provider": "anthropic", "units": 1, "inr": inr, "basis": "measured",
                     "role": getattr(MDL._CUR, "task", "")})
        return out
    monkeypatch.setattr(MDL, "ask", ask)
    return rows


def _growth(): return GOV.month_spend_of(GOV._prefixes("GROWTH_ITEMS"))


# ------------------------------------------------------------------ money: the growth allowance sees the whole round (CR 2, SF 1, TG 1)
def test_every_paid_call_of_an_optimizer_round_counts_as_growth(monkeypatch, setting):
    _open_exam(setting); _made_shorts(6); widen("short"); monkeypatch.setattr(LRN, "OPT_SITES", {})
    monkeypatch.setattr(GOV, "extras_allowed", lambda est, kind="extra", ref=None: (True, "ok"))
    rows = _bill(monkeypatch)
    got = LRN.optimize(NOW, store()); n = core.S("OPT_BRIEFS", int)
    assert len(got) == 1 and got[0]["state"] in ("adopted", "refused") and len(rows) == 1 + 4 * n, (got, len(rows))
    assert {r["role"] for r in rows} == {"optimizer", "optimizer:short_writer", "optimizer:jury_claude"}, {r["role"] for r in rows}
    store().append("Cost_Log", rows)
    assert _growth() == pytest.approx(2.0 * len(rows))                                                  # all 25 calls, not the reflection alone
    assert getattr(MDL._CUR, "task", "") and getattr(MDL.COST_AS, "name", "") == ""                     # the label ends with the round


# ------------------------------------------------------------------ money: a round that stops leaves its row (CR 4, SF 3)
def test_a_round_that_stops_after_paying_leaves_a_failed_row_that_closes_the_week(monkeypatch):
    rig = Rig(monkeypatch); widen("hook")
    def broke(b, text, ep): raise RuntimeError("all models failed")
    rig.site["write"] = broke
    got = LRN.optimize(NOW, store())
    assert [r["state"] for r in got] == ["failed"] and "the round stopped: RuntimeError: all models failed" in got[0]["reason"] and got[0]["cost_inr"] == core.S("OPT_ROUND_EST_INR", float)
    assert LRN.rounds_28d(store(), "hook", NOW) == 1 and rig.asks == ["optimizer"]                      # it counts toward OPT_ROUNDS_MAX
    assert any((core.parse_iso(r["ts"])).isocalendar()[:2] == NOW.isocalendar()[:2] for r in store().rows(LRN.OPT_TAB))      # the daily gate's own test: the week is closed
    assert any("round 1 failed - the round stopped" in l for l in LRN._opt_lines(store(), NOW))


# ------------------------------------------------------------------ money: the replay is a line of the month (CR 3, SF 6, TG 2; DESIGN_F309 TO VERIFY (e))
def test_the_replay_is_a_line_of_the_month(monkeypatch):
    from tests.paid_calls import watch
    line = [l for l in CG._org_lines() if l["key"] == "card_replay"][0]
    assert line["n"] == round(len(CARDS.TEXT_OF) * 20 * 30 / 90, 2) == round(40 / 3, 2) and line["unit_inr"] == 3.0
    monkeypatch.setattr(CARDS, "now_utc", lambda: NOW)
    monkeypatch.setattr(GOV, "extras_allowed", lambda est, kind="extra", ref=None: (True, "ok"))
    _case(); _vid(0, 0.02); _vid(1, 0.05, good=True)
    c = watch(monkeypatch); rows = _bill(monkeypatch)
    assert len(CARDS.replay(store(), T0 + 5 * DAY)) == 1
    assert dict(c) == line["calls"] == {"text:jury": 2, "text:jury_flash": 2, "text:jury_claude": 2}, dict(c)      # ONE pair buys what the line says (measured)
    assert {r["role"] for r in rows} == {"card_replay:jury", "card_replay:jury_flash", "card_replay:jury_claude"}
    store().append("Cost_Log", rows); assert _growth() == pytest.approx(2.0 * 6)                       # the growth allowance sees the replay's spend
    core.set_setting("CARD_CALIB_ON", "FALSE"); assert not [l for l in CG._org_lines() if l["key"] == "card_replay"]


def test_a_replay_the_governor_refuses_is_said(monkeypatch):
    said = []
    monkeypatch.setattr(CARDS, "now_utc", lambda: NOW); monkeypatch.setattr(CARDS, "log", lambda m, *a, **k: said.append(m), raising=False)
    monkeypatch.setattr(GOV, "extras_allowed", lambda est, kind="extra", ref=None: (False, "growth allowance used (Rs 500 of Rs 500)"))
    _case(); _vid(0, 0.02); _vid(1, 0.05, good=True)
    assert CARDS.replay(store(), T0 + 5 * DAY) == [] and said == ["card replay paused: growth allowance used (Rs 500 of Rs 500)"]


def test_two_equal_numbers_are_no_pair():
    assert CARDS.pairs([("2026-10-02", "Y1", "a", 0.0), ("2026-10-03", "Y2", "b", 0.0)], set(), 0.1) == []
    assert len(CARDS.pairs([("2026-10-02", "Y1", "a", 0.0), ("2026-10-03", "Y2", "b", 0.04)], set(), 0.1)) == 1


# ------------------------------------------------------------------ the hook card is judged on the line that aired (SF 5)
def test_the_hook_cards_aired_text_is_the_hook_labs_applied_line():
    st = store()
    st.append("Episodes", [{"episode_id": "EH1", "title": "t", "yt_id": "YH1"}, {"episode_id": "EH2", "title": "t", "yt_id": "YH2"}])
    st.append("Show_Log", [{"episode_id": "EH1", "opening_line": "the writer's first line"}, {"episode_id": "EH2", "opening_line": "the writer's own opening"}])
    st.append("Hook_Candidates", [{"episode_id": "EH1", "line": "a lab line that lost", "chosen": "", "applied": ""},
                                  {"episode_id": "EH1", "line": "the lab's line the viewer heard first", "chosen": "TRUE", "applied": "TRUE"},
                                  {"episode_id": "EH2", "line": "chosen but never applied", "chosen": "TRUE", "applied": ""}])
    assert CARDS.TEXT_OF["hook"]("YH1", st) == "the lab's line the viewer heard first"
    assert CARDS.TEXT_OF["hook"]("YH2", st) == "the writer's own opening"                              # no applied line: the room's line opened the video


# ------------------------------------------------------------------ a doctor reply with no edits list is no clean script (SF 4)
def test_an_unreadable_doctor_reply_is_never_logged_as_a_clean_script(setting, monkeypatch):
    from tests.test_v12_v4c_4 import _open as _open_doctor, SC, NOW as DOC_NOW
    _open_doctor(setting, monkeypatch)
    real = MDL.ask; reply = [{"edit": [{"line": 1}]}]
    monkeypatch.setattr(MDL, "ask", lambda role, *a, **k: reply[0] if role == "doctor" else real(role, *a, **k))
    got = DOC.read(SC, "p", "EPU0"); assert got == [] and got.readable is False
    DOC.run(SC, "EPU1", now=DOC_NOW)
    assert [r for r in store().rows("Doctor_Notes") if r["episode_id"] == "EPU1"] == []
    reply[0] = {"edits": []}; got = DOC.read(SC, "p", "EPU2"); assert got == [] and got.readable is True
    DOC.run(SC + "\nOne more line.", "EPU3", now=DOC_NOW)
    assert [r["type"] for r in store().rows("Doctor_Notes") if r["episode_id"] == "EPU3"] == ["none"]      # a read reply with no edit: the clean mark, as before


# ------------------------------------------------------------------ doctor_learned never fails for a measure that could not run (CR 1)
def _grad(t, state):
    store().append("Candidates", [{"id": f"C-{t}", "ts": iso(NOW), "kind": "machine", "title": f"doctor note: {t}", "how": "{}", "sources": "[]", "policy": "{}",
                                   "filed_by": "D10", "state": state, "ticket": "", "note": ""}])


def test_a_trial_that_started_after_the_write_never_fails_doctor_learned():
    _grad("slow_beat", "running since 2026-12-01"); room = {"drafts": ["a"], "winner": "a", "scores": [1.0]}
    assert LRN.running_since("slow_beat") == "2026-12-01" and LRN.running_since("unpaid_setup") == ""
    res, why = CON.p_doctor_learned({"d": {"room_v2": room, "doctor_learned": {"types": [], "found": {}, "at": "2026-11-28", "on": True}}})
    assert res == CON.NA and "after this script was written" in why, why                               # the script was written before the trial ran
    res, why = CON.p_doctor_learned({"d": {"room_v2": room, "doctor_learned": {"types": [], "found": {}, "at": "2026-12-03", "on": True}}})
    assert res == CON.FAIL and "slow_beat" in why                                                       # the trial ran when it was written: a real miss
    res, why = CON.p_doctor_learned({"d": {"room_v2": room, "doctor_learned": {"types": [], "found": {}, "at": "2026-12-03", "on": False}}})
    assert res == CON.NA and "switched off" in why
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "episode.py"), encoding="utf-8").read()
    assert '"ladder", "room_v2", "doctor_learned"):' in src                                             # a pre-produced script carries its record into production's gate


# ------------------------------------------------------------------ the duel's rules (TG 3) and the rewrite's code checks (TG 4)
def test_a_brief_counts_only_when_both_orders_agree(monkeypatch):
    rig = Rig(monkeypatch); widen("hook")
    def judge(a, b, ep):
        rig.judged.append(ep); i = int(ep.split("-j")[1][:-1])
        if i < 3: return "first"                                                                       # a judge with pure position bias on three briefs
        return "first" if "NEWTEXT" not in a else "second"                                             # the other three prefer the old text in both orders
    rig.site["judge"] = judge
    got = LRN.optimize(NOW, store())
    assert [(r["state"], r["wins_new"], r["wins_old"]) for r in got] == [("refused", 0, 3)], got


def test_no_brief_to_duel_on_is_refused_and_no_text_goes_live(monkeypatch):
    rig = Rig(monkeypatch); widen("hook"); rig.site["briefs"] = lambda n: []
    got = LRN.optimize(NOW, store())
    assert [(r["state"], r["reason"]) for r in got] == [("refused", "no brief of the card to duel on")] and store().rows(LRN.TEXT_TAB) == [] and rig.judged == []


def test_only_the_new_drafts_meet_the_gates(monkeypatch):
    rig = Rig(monkeypatch, gates=()); widen("hook"); rig.site["gates"] = lambda d: ["too_long"] if "NEWTEXT" in d else []
    assert [(r["state"], r["reason"]) for r in LRN.optimize(NOW, store())] == [("refused", "broke too_long")]
    rig.site["gates"] = lambda d: ["too_long"] if "NEWTEXT" not in d else []
    got = LRN._opt_round("title", store(), NOW)
    assert got["state"] == "adopted", got                                                               # an OLD draft that breaks a gate never refuses the rewrite


@pytest.mark.parametrize("text,why", [("x" * 39, "the rewrite is not 40 to 1200 characters"), ("y" * 1201, "the rewrite is not 40 to 1200 characters"),
                                      ("Open on the stake, then run a giveaway in the first line of every Short.", "the rewrite holds a thing the rulebook bans"),
                                      (NEWTEXT, "the rewrite is the live text")])
def test_the_rewrite_is_data_until_code_checks_it(monkeypatch, text, why):
    from whatifs import playbook as PB
    rig = Rig(monkeypatch); widen("hook"); seen = []
    LRN.card_set("hook", NEWTEXT, "seed", store(), NOW - 30 * DAY)
    monkeypatch.setattr(MDL, "ask", lambda role, system, prompt, *a, **k: (seen.append(prompt), {"text": text})[1])
    assert ("giveaway" not in text) or PB.BAD.search(text)
    got = LRN.optimize(NOW, store())
    assert [(r["state"], r["reason"]) for r in got] == [("refused", why)] and rig.judged == [] and LRN.card_text("hook") == NEWTEXT
    assert seen[0].index("DATA (") < seen[0].index(REASON)                                              # the judged reasons reach the model only as DATA


# ------------------------------------------------------------------ the Short site wins only with the line it APPLIED (TG 5, the Short half)
def test_a_short_challengers_line_the_seat_refused_never_wins_its_duel(monkeypatch, setting):
    from whatifs import shorts2 as SH, room2 as R2
    from whatifs.org import shortseat as SEAT
    from tests.test_v12_learn_b8b import _lane
    _lane(monkeypatch, setting); duels = []
    monkeypatch.setattr(LRN, "duel", lambda card, ep, makers, info, texts, win=None, judge="": duels.append((ep, win)))
    monkeypatch.setattr(MDL, "challenger", lambda card, key, now=None: card == "short")
    monkeypatch.setattr(MDL, "ask", lambda role, system, prompt, *a, **k: {"line": "Nobody noticed the clock stopped."})
    monkeypatch.setattr(R2, "jury", lambda items, rubric, ctx, ep, stage, **k: (1, {"scores": [0.0, 1.0], "notes": {0: ["the first sentence is plain"]}}))      # the jury prefers the challenger's line
    monkeypatch.setattr(SEAT, "script_issues", lambda sc, fmt, hist: ["too_long: the first line"] if "Nobody" in str(sc) else [])      # ... and the seat refuses it
    sc = {"title": "T", "promise": "P", "beats": [{"line": "The sea left at noon."}, {"line": "It came back at dusk."}]}
    out = SH._first_line_contest(sc, "S1", [], {"premise": "What if the sea left?"}, "EPSG1")
    assert out["beats"][0]["line"] == "The sea left at noon." and duels == [("EPSG1", None)], duels      # the refused line is never the duel's win (never a gold example)
    monkeypatch.setattr(SEAT, "script_issues", lambda sc, fmt, hist: [])
    out = SH._first_line_contest(sc, "S1", [], {"premise": "What if the sea left?"}, "EPSG2")
    assert out["beats"][0]["line"] == "Nobody noticed the clock stopped." and duels[-1] == ("EPSG2", 1)          # applied: it wins
