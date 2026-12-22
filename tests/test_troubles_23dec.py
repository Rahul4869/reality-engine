"""TROUBLES_BRIEF of 22 Dec 2026: each trouble the 70-day test life found (DUET/REPORT_LIVESIM.md), one test per rule of its mend. The lives themselves
are `tools/livesim.py --trouble "<its words>"`; what they said is in DUET/REPORT_TROUBLES.md."""
import datetime as dt
import pytest
from whatifs import core, notify as NT
from whatifs.core import store


def rows(kind=None, key=""):
    return [r for r in store().rows("Owner_Actions") if (kind is None or r.get("kind") == kind) and str(r.get("dedupe_key") or "").startswith(key)]

def at(day, hour=9): return dt.datetime.fromisoformat(f"{day}T{hour:02d}:00:00+00:00")


# ------------------------------------------------------------------ trouble 1: Claude's credit ends (10 January 2027)
def _ends(day):
    from whatifs.org import finance as FIN
    FIN.forget(); return FIN.credit_ends(at(day))

def test_he_is_told_7_and_2_days_before_the_credit_ends_each_time_once():
    assert _ends("2027-01-02") == 0 and not rows("recharge")
    assert _ends("2027-01-03") == 1 and _ends("2027-01-03") == 0 and _ends("2027-01-05") == 0
    (c,) = rows("recharge", "credit_end|"); assert NT.asks_him(c), c
    assert "10 January 2027" in c["text"] and "https://platform.claude.com/settings/billing" in c["text"] and "7 days" in c["text"], c["text"]
    assert _ends("2027-01-08") == 1 and _ends("2027-01-09") == 0
    told = rows("recharge", "credit_end|"); assert len(told) == 2 and [NT.asks_him(r) for r in told].count(True) == 1, told      # one card at a time
    assert _ends("2027-01-11") == 0 and len(rows("recharge", "credit_end|")) == 2

def test_a_day_the_clock_missed_is_made_up_for():
    assert _ends("2027-01-04") == 1 and "6 days" in rows("recharge", "credit_end|")[0]["text"]

def test_his_own_lines_say_when_it_ends_and_a_line_he_expects_means_it_does_not(setting):
    setting("CLAUDE_CREDIT_LINES", '[{"usd": 200, "from": "2027-01-11", "until": "2027-02-10"}]')
    assert _ends("2027-01-04") == 0 and _ends("2027-02-03") == 1 and "10 February 2027" in rows("recharge", "credit_end|")[0]["text"]
    setting("CLAUDE_CREDIT_PENDING", '[{"usd": 200, "from": "2027-02-11", "until": "2027-03-10"}]')
    assert _ends("2027-02-08") == 0

def test_a_recharge_he_told_closes_the_card_and_the_second_never_comes():
    from whatifs import dash as D
    assert _ends("2027-01-03") == 1
    assert D.funded("claude", "20")[0] and not [r for r in rows("recharge", "credit_end|") if r["status"] == "OPEN"]
    assert _ends("2027-01-08") == 0 and len(rows("recharge", "credit_end|")) == 1

def test_the_page_that_recharges_itself_needs_no_card(setting):
    setting("AUTO_RELOAD_ON", "TRUE"); assert _ends("2027-01-03") == 0 and not rows("recharge")

def test_both_ticks_ask_it_the_paused_one_and_the_normal_one():
    """The live caller: the clock's tick, in a pause (the pipeline is paused when the credit ends) and out of it."""
    import inspect
    from whatifs import manage as MG
    src = inspect.getsource(MG.tick); assert src.count("FINA.credit_ends()") == 2, "both branches of the tick"

def test_no_card_says_it_will_end_while_one_says_it_ended():
    from whatifs import steward as STW
    assert STW.tell_account("claude", "claude 400: Your credit balance is too low to access the Anthropic API")
    (c,) = rows("recharge"); assert "Your Shorts go on: Google's models write and check them" in c["text"], c["text"]      # true since psyche_g: lived alone, 10 made and 7 public in ten days without Claude
    assert _ends("2027-01-08") == 0

def test_the_two_older_reminders_say_what_really_stops():
    """Without Claude the Shorts go on; without Google or fal nothing new is made. Both said the opposite."""
    import inspect
    from whatifs import manage as MG
    from whatifs.org import finance as FIN
    m, f = inspect.getsource(MG.money_check), inspect.getsource(FIN.morning)
    assert "once the fal or the Google credit runs out" in m and "Without Claude the Shorts go on" in m and "fal or Claude credit" not in m
    assert "If it runs out, no new Short is made" in f and "checks to Claude" not in f
