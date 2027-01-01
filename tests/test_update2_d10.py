"""UPDATE2 D10 (Duet 20D findings 5, 8, 9; words only). (a) The Strategy card never says "infx" or "needs 0 of its own Shorts" when a format's
median is 0: "no views yet on format <X>". (b) The scoreboard's dates are his kind ("Mon 1 Feb 2027", "Mon 16 Nov"), never "01 Feb 2027" or "by our
reading of 2026-11-16". (c) A tap's answer that is not a success starts with notify.UNDONE ("Not done: "), never after "Done: "; no "Done: done:".
Fake mode."""
import datetime as dt
from whatifs import core, notify as NT, scoreboard as SB, eleven as EL, builds as BLD, governor as G
from whatifs.org import strategy as STR

NOW = dt.datetime(2026, 11, 16, 4, 0, tzinfo=dt.timezone.utc)


def test_a_format_with_no_views_yet_is_said_in_plain_words(setting):
    for k in ("S1", "S2", "S3"): setting("SHORT_SHARE_" + k, "0")
    setting("SHORT_SHARE_A", "40"); setting("SHORT_SHARE_B", "30"); setting("SHORT_SHARE_C", "30"); setting("STRATEGY_ON", "TRUE")
    n0 = core.now_utc() - dt.timedelta(days=60)
    oth = [("A" if i % 2 else "B", n0 + dt.timedelta(hours=i), 90.0 + i) for i in range(16)]
    mine = [("C", n0 + dt.timedelta(hours=20 + i), 0.0) for i in range(8)]
    assert STR.judge_arms("SHORT_ARMS", "SHORT_SHARE_", oth + mine, 8, 16, 8, "Shorts", floor_in_ten=STR.SHORT_FLOOR_IN_TEN) >= 1
    rows = [r for r in core.store().rows("Decisions") if r["key"] == "SHORT_SHARE_C"]
    assert rows
    for r in rows:
        said = r["why"] + " | " + STR.text_of(dict(r, prediction="{}"))
        assert "no views yet on format C" in said and "infx" not in said and "needs 0 " not in said and " inf" not in said, said


def _plant(*rows): core.store().append("Scoreboard", [dict({"src": "test"}, **r) for r in rows])
def _cards(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "ypp_tier"]


def test_the_scoreboard_says_his_kind_of_date(setting):
    setting("STRATEGY_ON", "TRUE"); setting("YPP_FIRST_BARS", core.DEFAULTS["YPP_FIRST_BARS"][0]); setting("SMALL_STEP_FROM", "")      # job 95 (3): no date for the 500 step here
    _plant({"date": "2026-10-19", "subs": 12, "hours": 4.5, "shorts_90": 60000}, {"date": "2026-11-16", "subs": 40, "hours": 12.5, "shorts_90": 200000})
    s = SB.line(NOW)
    assert "The bars rise on Mon 1 Feb 2027: 8,000 hours" in s and "01 Feb" not in s, s
    _plant({"date": "2026-11-16", "subs": 520, "hours": 3010.0, "shorts_90": 10})
    assert SB.apply_now(NOW) and "by our reading of Mon 16 Nov:" in _cards()[0]["text"] and "2026-11-16" not in _cards()[0]["text"], _cards()


def test_the_one_bar_card_says_his_kind_of_date_too(setting):
    setting("STRATEGY_ON", "TRUE"); setting("YPP_FIRST_BARS", "")                       # the old value: the one bar's card (scoreboard.apply_now)
    _plant({"date": "2026-11-17", "subs": 1100, "hours": 4100.0, "shorts_90": 10})
    assert SB.apply_now(NOW + dt.timedelta(days=1))
    t = _cards()[0]["text"]; assert "by our reading of Tue 17 Nov:" in t and "2026-11-17" not in t, t


def test_an_answer_that_did_not_do_it_starts_with_not_done():
    assert EL._budget_answer({}, "BUDGETSET lots").startswith(NT.UNDONE)
    assert EL._budget_answer({}, f"BUDGETSET {int(G.cells_most_inr()) + 1000}").startswith(NT.UNDONE)
    ok = EL._budget_answer({}, f"BUDGETSET {int(G.cells_most_inr())}")
    assert ok == f"the month's budget is Rs {int(G.cells_most_inr()):,}" and not ok.lower().startswith("done"), ok      # shown as "Done: the month's ..."
    assert BLD._on_wait_answer({}, "DROP NOSUCHKEY") == NT.UNDONE + "it was no longer waiting"
