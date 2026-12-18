"""JOB 25 PART A (5) MACHINE TIME and (6) NOTHING STALE ON HIS SCREEN - red tests under a faked clock (time_machine). Each test plays the code as it is
and fails where a line on his screen, his morning message or his WhatsApp still shows a date that has passed or a matter that is settled. No network."""
import datetime as dt, json
import time_machine
from whatifs import core, machine_time as MT, notify as NT, digests as DG

UTC = dt.timezone.utc


def _at(y, m, d, h=0, mi=0): return time_machine.travel(dt.datetime(y, m, d, h, mi, tzinfo=UTC), tick=False)

def _screens(monkeypatch, setting):
    from whatifs import publish as PUB
    setting("TWO_SCREENS_ON", "TRUE"); monkeypatch.setattr(PUB, "email", lambda *a, **k: True)

def _plant(setting, now, used, limit="24"):
    """The machine-time count as the tick leaves it: `used` USD this month, counted 1 hour before `now`."""
    setting("MACHINE_LIMIT_USD", limit)
    setting("MACHINE_TIME_STATE", json.dumps({"m": now.strftime("%Y-%m"), "day": now.date().isoformat(), "done": {}, "usd": {"base": used, "prod": 0.0, "test": 0.0},
                                              "days": {}, "live": 0.0, "avg": {"produce": [], "short": [], "checks": []}, "at": core.iso(now - dt.timedelta(hours=1)),
                                              "behind": False, "err": "", "last": {}}))

def _open_texts(kind=None):
    return [r["text"] for r in core.store().rows("Owner_Actions") if r.get("status") in ("OPEN", "QUEUED") and (kind is None or r["kind"] == kind)]


# ------------------------------------------------------------------ (6) the machine-time alarm of 5 Dec ("every job stops on about 9 Dec")
def test_machine_time_alarm_of_9_dec_still_in_his_morning_message_on_17_dec_and_in_january(monkeypatch, setting):
    """His morning message still opens with the machine-time alarm "every job stops on about 9 Dec" on 17 Dec and in January, after he raised the limit and the month renewed."""
    _screens(monkeypatch, setting)
    t5 = dt.datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
    with _at(2026, 12, 5, 12):
        _plant(setting, t5, 23.0)                                                           # USD 1.00 left of 24: 4 days at 0.25 a day -> "about 9 Dec"
        assert "2026-12:base" in MT.watch(t5)
    assert any("stops on about 9 Dec" in t for t in _open_texts("pipeline_stop"))
    t17 = dt.datetime(2026, 12, 17, 3, 30, tzinfo=UTC)                                     # 09:00 IST, the morning message
    with _at(2026, 12, 17, 3, 30):
        _plant(setting, t17, 23.0, limit="40")                                              # he tapped Budget +5 USD: USD 17 left, the month carries every job
        assert MT.reading(t17)["fresh"] and MT.room("produce", t17)[0] is True
        head17 = DG.head("daily", t17)
    with _at(2027, 1, 5, 3, 30):
        head_jan = DG.head("daily", dt.datetime(2027, 1, 5, 3, 30, tzinfo=UTC))
    assert "Machine time is nearly used" not in head17, head17                              # the alarm's own first words (the head cuts it at 120 characters)
    assert "Machine time is nearly used" not in head_jan, head_jan


# ------------------------------------------------------------------ (5) the Money tab's red "Held" tag
def test_money_tab_keeps_the_red_held_tag_after_room_is_back(monkeypatch, setting):
    """The Money tab keeps a red "Held" beside machine time for the rest of the month after one hold on 10 Dec, though a fresh count shows room and nothing waits."""
    _screens(monkeypatch, setting)
    with _at(2026, 12, 10, 12):
        MT.held("produce", "USD 0.50 of machine time is left this month")
    t20 = dt.datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
    with _at(2026, 12, 20, 12):
        _plant(setting, t20, 2.0, limit="40")                                               # USD 38 left: every job fits
        r = MT.reading(t20)
        assert r["fresh"] and MT.room("produce", t20) == (True, "") and json.loads(core.S("MACHINE_HELD_BUILDS") or "[]") == []
    assert r["tag"] == "", r["tag"]


# ------------------------------------------------------------------ (6) "This week: spend Rs 644 of Rs 5800"
def test_advisor_card_calls_the_whole_months_spend_this_week(setting):
    """The Sunday advisor card says "This week: spend Rs 644" when all of it was spent on 1 Dec, weeks before that week."""
    core.store().append("Cost_Log", [{"ts": "2026-12-01T10:00:00Z", "episode_id": "EP1", "item": "still", "provider": "fal", "units": "1", "inr": "644", "basis": "measured"}])
    core._base["v"] = None
    with _at(2026, 12, 20, 6):                                                               # Sunday 20 Dec (week 51)
        from whatifs import caretaker as CTK
        CTK.advisor()
    text = next(r["text"] for r in core.store().rows("Owner_Actions") if r["kind"] == "advisor")
    assert "This week: spend Rs 644" not in text, text


# ------------------------------------------------------------------ (6) "Your all-in Rs 6,500 is the most"
def test_budget_line_says_6500_is_the_most_while_the_month_has_rs_7200(monkeypatch, setting):
    """With December's cap set to Rs 7,200 his money line reads "Rs 7,200 this month ... Your all-in Rs 6,500 is the most", which contradicts itself."""
    from whatifs import governor as G
    setting("MONTH_CAP_OVERRIDES", "2026-12=7200")                                          # the push's December (5,800 + 1,400) or his own one-month cap
    monkeypatch.setattr(G, "yields", lambda now=None: {"off": frozenset({"clip_sound"}), "bridge": None})
    monkeypatch.setattr(G, "budget_figure", lambda now=None: G.cells_most_inr())           # its own upper bound (Rs 6,375): the line's words do not depend on it
    with _at(2026, 12, 17, 3, 30):
        assert round(G.limit_inr()) == 7200
        G.yield_tell()
    text = next(t for t in _open_texts("budget"))
    assert "Rs 6,500 is the most" not in text, text


# ------------------------------------------------------------------ (6) "credit line ends 2026-12-09" (the month's recharge advice and the expiry line)
def test_money_group_still_says_the_credit_line_ends_9_dec_after_it_ended(monkeypatch, setting):
    """On 11 Dec his Money list still says the Claude credit line "ends 2026-12-09", two days after it ended."""
    _screens(monkeypatch, setting)
    for k, v in (("STRATEGY_ON", "TRUE"), ("RECHARGE_ADVICE_ON", "TRUE"), ("CREDIT_WINDOW_MAX_D", "35"),
                 ("CLAUDE_CREDIT_LINES", json.dumps([{"usd": 100, "from": "2026-11-10", "until": "2026-12-09"}]))): setting(k, v)
    from whatifs.org import finance as FIN
    with _at(2026, 12, 2, 4):
        FIN.forget(); told = FIN.morning(dt.datetime(2026, 12, 2, 4, 0, tzinfo=UTC))
    assert any("2026-12-09" in t or "09 Dec 2026" in t for t in told), told
    with _at(2026, 12, 11, 4):
        shown = [r["text"] for r in NT.group_rows("money", dt.datetime(2026, 12, 11, 4, 0, tzinfo=UTC))]
    assert not [t for t in shown if "2026-12-09" in t or "09 Dec 2026" in t], shown


# ------------------------------------------------------------------ (6) a credit line that ended 13 Dec, as a late duty
def test_late_duty_of_13_dec_still_needs_him_in_late_january(monkeypatch, setting):
    """A dated duty about the credit line that ended on 13 Dec still stands on his "Needs you" list on 20 Jan, five weeks after its day passed."""
    _screens(monkeypatch, setting); setting("DUTIES_ON", "TRUE")
    core.store().append("Duties", [{"date": "2026-12-13", "what": "the Claude credit line ends: use what is left of it", "where": "", "cells": "", "done": "", "told": "",
                                    "late": "", "was": "", "every": ""}])
    from whatifs.org import duties as DUT
    with _at(2026, 12, 14, 4):
        DUT.sweep()
    with _at(2027, 1, 20, 4):
        late = [r["text"] for r in NT.needs() if "2026-12-13" in str(r.get("text"))]
    assert late == [], late


# ------------------------------------------------------------------ (6) after a month's end: December's lines in January
def test_decembers_machine_time_percent_line_is_listed_in_january(monkeypatch, setting):
    """On 3 Jan his Money list still says "90% of this month's USD 24 used" - December's machine time read as January's."""
    _screens(monkeypatch, setting)
    t28 = dt.datetime(2026, 12, 28, 12, 0, tzinfo=UTC)
    with _at(2026, 12, 28, 12):
        _plant(setting, t28, 22.0, limit="24"); MT.watch(t28)
    assert any("90% of this month" in t for t in _open_texts("machine_time"))
    with _at(2027, 1, 3, 4):
        shown = [r["text"] for r in NT.group_rows("money", dt.datetime(2027, 1, 3, 4, 0, tzinfo=UTC))]
    assert not [t for t in shown if "of this month's USD" in t], shown

def test_decembers_budget_line_is_listed_on_1_january_in_a_pause(monkeypatch, setting):
    """Paused over the month's end, on 1 Jan his Money list still shows December's "Rs 5,800 this month does not pay every new tool" line."""
    from whatifs import governor as G
    _screens(monkeypatch, setting)
    monkeypatch.setattr(G, "yields", lambda now=None: {"off": frozenset({"clip_sound"}), "bridge": None})
    monkeypatch.setattr(G, "budget_figure", lambda now=None: G.cells_most_inr())
    with _at(2026, 12, 20, 6):
        G.yield_tell()
    assert any("this month does not pay" in t for t in _open_texts("budget"))
    setting("PAUSED", "TRUE")
    with _at(2027, 1, 1, 6):                                                                # 11:30 IST on 1 Jan; the paused tick runs neither yield_tell nor the expiries
        shown = [r["text"] for r in NT.group_rows("money", dt.datetime(2027, 1, 1, 6, 0, tzinfo=UTC))]
    assert not [t for t in shown if "this month does not pay" in t], shown
