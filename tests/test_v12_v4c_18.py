"""v12 V4c step 18 - MISS B 209 (open issue 238, V4's finish SF15): THE CREDIT'S DAYS ARE DAYS. A day typed without its zero is the same day; a window whose cell is
no day, whose first day is after its last or that is longer than a billing cycle is closed, said once and its cover is never held; an overrun memo that was not
written is read and sent again. A fixed clock passed in, planted Cost_Log rows, no keys, no network, no unseeded randomness."""
import datetime as dt
import json
from whatifs import core, governor as G, notify as NT
from whatifs.core import iso
from whatifs.org import finance as FIN, memos as MEM

UTC = dt.timezone.utc
NOW = dt.datetime(2026, 12, 11, 6, 0, tzinfo=UTC)               # a fixed Friday inside the window below
MK = "2026-12"


def _plant(setting, monkeypatch, frm="2026-12-01", until="2026-12-31", lines=None, now=NOW):
    for mod in (core, FIN, G): monkeypatch.setattr(mod, "now_utc", lambda: now)
    for k, v in {"STRATEGY_ON": "TRUE", "USD_INR": "99", "CREDIT_FLOOR_INR": "2970", "CREDIT_COVER_MONTH_MAX_INR": "3300", "CREDIT_WIDE_ON": "TRUE",
                 "CREDIT_TRUE_ZERO_OK": "TRUE", "CLAUDE_CREDIT_USD_MONTH": "200", "CLAUDE_CREDIT_FROM": frm, "CLAUDE_CREDIT_UNTIL": until,
                 "CLAUDE_CREDIT_LINES": json.dumps(lines) if lines else "", "CREDIT_WINDOW_MAX_D": "35"}.items(): setting(k, v)
    FIN.forget()


def _cost(ts, inr, ep="EPX", provider="anthropic", basis="measured"):
    r = {c: "" for c in core.TABS["Cost_Log"]}
    r.update(ts=ts, episode_id=ep, item="claude_writer", provider=provider, units="1", inr=str(inr), basis=basis, role="writer")
    core.store().append("Cost_Log", [r]); FIN.forget()


def _summary(ep, d, ts):
    r = {c: "" for c in core.TABS["Cost_Log"]}
    r.update(ts=iso(ts), episode_id=ep, item="cost_lines_summary", provider="summary", units="0", inr="0", basis="summary", role="long: " + json.dumps(d))
    core.store().append("Cost_Log", [r]); FIN.forget()


def _said(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]


class _Brief:
    memos = []
    def take(self): pass


def test_a_day_is_parsed_or_none():
    d = dt.date
    assert FIN._day("2026-12-1") == d(2026, 12, 1) and FIN._day("2026-12-01T10:00:00Z") == d(2026, 12, 1) and FIN._day(" 2026-1-5") == d(2026, 1, 5)
    for bad in ("12/1/2026", "2026-13-01", "soon", "", None, "2026-02-30"): assert FIN._day(bad) is None, bad


def test_a_day_typed_without_its_zero_is_the_same_day(setting, monkeypatch):
    _plant(setting, monkeypatch, frm="2026-12-1")
    for ts, inr in (("2026-12-02T10:00:00Z", 100), ("2026-12-05T10:00:00Z", 200), ("2026-12-09T10:00:00Z", 300)): _cost(ts, inr)
    typed = FIN.credit(NOW); assert typed["spent_inr"] == 600 and typed["covered_month"] == 600 and FIN.cover(NOW) == 600
    setting("CLAUDE_CREDIT_FROM", "2026-12-01"); FIN.forget(); zero = FIN.credit(NOW)
    assert typed == zero and typed["until"] == "2026-12-31"
    _cost("2026-12-05T11:00:00Z", 400, ep="CRD-doctor-20261205-0")                         # a line typed "2026-12-1": the wide row of 5 December is inside it
    setting("CLAUDE_CREDIT_LINES", json.dumps([{"usd": 200, "from": "2026-12-1", "until": "2026-12-31"}])); FIN.forget()
    assert len(FIN.wide_rows(NOW)) == 1 and FIN.wide_cover(NOW) == 400


def test_a_mistyped_window_is_closed_and_said(setting, monkeypatch):
    _plant(setting, monkeypatch, until="12/31/2026"); _cost("2026-12-05T10:00:00Z", 700)
    setting("CLAUDE_CREDIT_COVERED", json.dumps({MK: 500}))
    assert FIN.window_issues(NOW) and "12/31/2026" in FIN.window_issues(NOW)[0]
    c = FIN.credit(NOW); assert not c["open"] and c["covered_month"] == 0 and c["spent_inr"] == 0 and FIN.cover(NOW) == 500
    FIN.watch(_Brief()); said = _said("credit_window")
    assert len(said) == 1 and "12/31/2026" in said[0]["text"] and "YYYY-MM-DD" in said[0]["text"] and said[0]["kind"] == "credit_window" and NT.klass("credit_window") == NT.INFORM
    assert json.loads(core.S("CLAUDE_CREDIT_COVERED")) == {MK: 500}                       # the cover is never held from a mistyped window
    later = NOW + dt.timedelta(days=1)
    for mod in (core, FIN, G): monkeypatch.setattr(mod, "now_utc", lambda: later)
    FIN.forget(); FIN.watch(_Brief()); assert len(_said("credit_window")) == 1             # the same text a day later: no second message
    core.store().update("Owner_Actions", "id", said[0]["id"], {"status": "EXPIRED"}); FIN.forget(); FIN.watch(_Brief()); assert len(_said("credit_window")) == 1      # RR-J18 F1: a row closed by itself after INFORM_KEEP_H: the same text is never said again


def test_a_window_longer_than_a_cycle_is_closed_and_said(setting, monkeypatch):
    _plant(setting, monkeypatch, frm="2025-12-01", until="2026-12-31"); _cost("2026-12-05T10:00:00Z", 700)
    assert any("longer than a billing cycle" in w for w in FIN.window_issues(NOW)) and not FIN.credit(NOW)["open"] and FIN.credit(NOW)["covered_month"] == 0
    FIN.watch(_Brief()); said = _said("credit_window")
    assert len(said) == 1 and "CREDIT_WINDOW_MAX_D" in said[0]["text"] and "YYYY-MM-DD" not in said[0]["text"]
    assert json.loads(core.S("CLAUDE_CREDIT_COVERED") or "{}").get(MK) is None             # the month's cover holds nothing from it
    setting("CREDIT_WINDOW_MAX_D", "400"); FIN.forget(); assert FIN.window_issues(NOW) == [] and FIN.credit(NOW)["open"]       # his cell raises the breaker


def test_a_window_typed_right_behaves_as_before(setting, monkeypatch):
    jan = dt.datetime(2027, 1, 6, 6, 0, tzinfo=UTC)
    _plant(setting, monkeypatch, frm="2026-12-10", until="2027-01-10", now=jan)               # V4's planted month of tests/test_v12_strategy.py
    _cost("2026-12-12T10:00:00Z", 900); _cost("2027-01-05T10:00:00Z", 300)
    c = FIN.credit(jan); assert FIN.window_issues(jan) == []
    assert (c["amount_inr"], c["spent_inr"], c["left_inr"], c["covered_month"], c["open"], c["until"]) == (19800, 1200, 18600, 300, True, "2027-01-10")
    assert not FIN.credit(dt.datetime(2027, 1, 11, 6, tzinfo=UTC))["open"]


def test_a_lost_overrun_memo_is_sent_again(setting, monkeypatch):
    _plant(setting, monkeypatch)
    row_ts = iso(NOW - dt.timedelta(hours=3)); _summary("EP1", {"paid": {}, "lines": {}, "unlisted": [], "over": ["hero_clip: 30 paid, 24 estimated"]}, NOW - dt.timedelta(hours=3))
    over = lambda out: [m for m in out.memos if str(m.get("dedupe_key")).startswith("overrun|")]
    first = over(FIN.watch(_Brief()))
    assert [m["dedupe_key"] for m in first] == ["overrun|EP1"] and core.S("FINANCE_SEEN_TS") == row_ts       # its memos are DROPPED: the mark has moved, as today
    second = over(FIN.watch(_Brief()))
    assert [m["dedupe_key"] for m in second] == ["overrun|EP1"]                                # the memo was not in the store: read again
    MEM.write(second[0], core.store(), NOW)                                                    # this time it is written
    assert over(FIN.watch(_Brief())) == [] and core.S("FINANCE_SEEN_TS") == row_ts and json.loads(core.S("FINANCE_PENDING") or "{}") == {}
