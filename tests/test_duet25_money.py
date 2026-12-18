"""JOB 25 PART A (3) and (4): no month above his all-in figure, and the Claude credit line, under a faked clock. Every test here FAILS on main 6ea856a:
each is one fault the desk's typists mend. Offline, fake mode, the local Sheet of tests/conftest.py; the clock is time_machine's."""
import datetime as dt, json
import time_machine
from whatifs import core, governor as G, notify as NT
from whatifs.org import finance as FIN

UTC = dt.timezone.utc
AT = lambda y, m, d, h=9, mi=0: dt.datetime(y, m, d, h, mi, tzinfo=UTC)
DUE = {"usd": 200, "from": "2026-12-10", "until": "2027-01-10"}          # the USD 200 line he expects (the line tests/test_pr11_growth.py plants)
OLD_LINE = {"usd": 24.68, "from": "2026-12-05", "until": "2026-12-09"}


def _his_cells(setting):
    """His live cap cells (Rs 5,800 a month for AI and services, his items 548 and 560) and the all-in cells as they ship."""
    for k, v in (("BUDGET_FLOOR_INR", "5800"), ("BUDGET_CEILING_INR", "5800"), ("BUDGET_MODE", "standard"), ("MONTH_CAP_OVERRIDES", ""),
                 ("BUDGET_ALL_IN_INR", core.DEFAULTS["BUDGET_ALL_IN_INR"][0]), ("GITHUB_MONTH_MOST_INR", core.DEFAULTS["GITHUB_MONTH_MOST_INR"][0])):
        setting(k, v)


def _all_in(): return core.S("BUDGET_ALL_IN_INR", float)


# ------------------------------------------------------------------ (3) NO MONTH ABOVE HIS ALL-IN FIGURE
def test_a_carried_breakout_fund_lifts_a_month_above_his_all_in(setting):
    """In a month after one that left money unspent, AI and services may spend Rs 6,800, so with GitHub's machines the month passes his Rs 6,500 all-in."""
    _his_cells(setting)
    for k, v in (("TREASURY_ON", "TRUE"), ("BREAKOUT_FUND_ON", "TRUE"), ("BREAKOUT_FUND_CAP_INR", "1000"), ("RESERVE_CAP_INR", ""),
                 ("LAST_MONTH_CAP_INR", "5800"), ("LAST_MONTH_SPEND_INR", "4500"), ("BREAKOUT_FUND_MONTH", "2027-01")):
        setting(k, v)
    with time_machine.travel(AT(2027, 2, 1, 0, 10), tick=False):                 # 1 Feb: the month's first tick runs the rollover (manage.py 556)
        G.rollover_month()
        cap, gh = G.cap_inr(), core.S("GITHUB_MONTH_MOST_INR", float)
        assert cap + gh <= _all_in(), (f"February: the cap is Rs {cap:,.0f} (Rs 5,800 + a carried breakout fund of Rs {G.breakout_fund_inr():,.0f}); "
                                       f"with GitHub's Rs {gh:,.0f} the month may cost Rs {cap + gh:,.0f}, above his all-in Rs {_all_in():,.0f}")


def test_growth_mode_lifts_a_month_above_his_all_in_by_itself(setting):
    """After a month with Rs 4,000 of revenue the code switches to Growth by itself and lets the month spend Rs 6,925, above his Rs 6,500 all-in."""
    _his_cells(setting); setting("GROWTH_AUTO_ON", "TRUE"); setting("BUDGET_MODE_TAPPED", "FALSE")
    core.store().append("Revenue_Log", [{"month": "2026-12", "source": "affiliate", "inr_received": "4000"}])
    with time_machine.travel(AT(2027, 1, 10), tick=False):
        assert G.budget_mode() == "growth"
        cap, gh = G.cap_inr(), core.S("GITHUB_MONTH_MOST_INR", float)
        assert cap + gh <= _all_in(), (f"January in Growth: the cap is Rs {cap:,.0f} (Rs 5,800 + a quarter of Rs 4,000 revenue); with GitHub's Rs {gh:,.0f} "
                                       f"the month may cost Rs {cap + gh:,.0f}, above his all-in Rs {_all_in():,.0f}")


def test_his_budget_taps_for_github_never_lower_the_cap_so_the_month_passes_his_all_in(setting):
    """After two Budget +5 USD taps GitHub's machines may cost Rs 990 a month, yet the cap stays Rs 5,800 and the month may cost Rs 6,790 against his Rs 6,500."""
    from whatifs import machine_time as MT
    _his_cells(setting); setting("TWO_SCREENS_ON", "TRUE"); setting("MACHINE_LIMIT_USD", "12")
    with time_machine.travel(AT(2027, 1, 10), tick=False):
        MT._answer({"id": "A1"}, "RAISE5"); MT._answer({"id": "A2"}, "RAISE5")     # his two taps: USD 22, i.e. USD 10 of his own GitHub budget over the included 12
        github_inr = max(0.0, core.S("MACHINE_LIMIT_USD", float) - 12.0) * core.S("USD_INR", float)
        cap = G.cap_inr()
        assert cap + github_inr <= _all_in(), (f"GitHub's machines may now cost Rs {github_inr:,.0f} (limit USD {core.S('MACHINE_LIMIT_USD')}), but the cap still "
                                               f"keeps only Rs {core.S('GITHUB_MONTH_MOST_INR', float):,.0f} for them: Rs {cap:,.0f} + Rs {github_inr:,.0f} = "
                                               f"Rs {cap + github_inr:,.0f}, above his all-in Rs {_all_in():,.0f}")


def test_a_pushed_december_shows_an_all_in_below_what_the_month_may_spend(setting):
    """In a December he pushed, his money tile reads a cap of Rs 7,200 while the line under it says his all-in is Rs 6,500, everything included."""
    from whatifs import push as PU, dash as DS
    _his_cells(setting); setting("PUSH_ON", "FALSE"); setting("PUSH_UNTIL", "2027-01-31")
    setting("PUSH_MONEY", core.DEFAULTS["PUSH_MONEY"][0])
    with time_machine.travel(AT(2026, 12, 26), tick=False):                     # a Resume day: he taps Start on the push
        assert PU.start() is True
        m = DS._money(); gh = core.S("GITHUB_MONTH_MOST_INR", float)
        assert m["cap"] + gh <= m["all_in"], (f"the tile: Rs {m['cap']:,} for AI and services; the line under it: \"{m['all_in_line']}\" - the month may "
                                              f"cost Rs {m['cap'] + gh:,.0f}, Rs {m['cap'] + gh - m['all_in']:,.0f} more than the all-in he is shown")


# ------------------------------------------------------------------ (4) THE CLAUDE CREDIT LINE
def test_it_has_arrived_tapped_after_the_last_ask_closed_opens_nothing_and_he_is_never_asked_again(monkeypatch, setting):
    """Paused from 16 Dec and back on 26 Dec, his It has arrived tap on 2 Jan is told the message closed by itself, the USD 200 never counts, and no new ask comes."""
    from whatifs import publish as PUB
    setting("TWO_SCREENS_ON", "TRUE"); monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": True)
    setting("STRATEGY_ON", "TRUE"); setting("CREDIT_WINDOW_MAX_D", core.DEFAULTS["CREDIT_WINDOW_MAX_D"][0])
    setting("CLAUDE_CREDIT_LINES", json.dumps([OLD_LINE])); setting("CLAUDE_CREDIT_PENDING", json.dumps([DUE])); FIN.forget()
    for day in (10, 13, 17):                                                     # days 0, 3 and 7 of the line (the 17th inside his pause: arrivals runs in a pause)
        with time_machine.travel(AT(2026, 12, day), tick=False): assert FIN.arrivals() == 1
    with time_machine.travel(AT(2027, 1, 1, 8), tick=False): NT.expire_defaults()   # the ticks after his Resume close each ask 14 days after it was sent
    with time_machine.travel(AT(2027, 1, 2, 8), tick=False):
        asks = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "credit_line"]
        said = NT.answer(asks[-1]["id"], "ARRIVED"); FIN.forget()
        again = FIN.arrivals()
        assert FIN.lane() is not None, (f"his tap on 2 Jan was told: \"{said}\"; asks sent after it: {again}; the line stays pending "
                                        f"({core.S('CLAUDE_CREDIT_PENDING')}) and every Claude call to 10 Jan counts against his cap")


def test_the_last_days_claude_rows_lose_their_cover_the_day_after_the_line_ends(setting):
    """Claude work the credit paid on 10 Jan after the 09:41 learning job is counted as his own money from 11 Jan, so his month shows Rs 250 he never spent."""
    setting("STRATEGY_ON", "TRUE"); setting("CREDIT_WINDOW_MAX_D", core.DEFAULTS["CREDIT_WINDOW_MAX_D"][0])
    setting("CLAUDE_CREDIT_LINES", json.dumps([OLD_LINE, {"usd": 200, "from": "2026-12-26", "until": "2027-01-10"}]))
    row = lambda ts, inr: {"ts": ts, "episode_id": "EP202701100000", "role": "writer", "item": "claude_writing", "provider": "anthropic", "inr": inr, "basis": "measured"}
    core.store().append("Cost_Log", [row("2027-01-05T10:00:00Z", 600), row("2027-01-10T08:00:00Z", 150)])
    with time_machine.travel(AT(2027, 1, 10, 9, 41), tick=False):                # the daily learning job (learn.yml 41 9 * * *): Finance's watch holds the month's cover
        FIN.forget(); c = FIN.credit()
        setting("CLAUDE_CREDIT_COVERED", json.dumps({"2027-01": c["covered_month"]}))      # what watch writes (finance.py 422-423)
    core.store().append("Cost_Log", [row("2027-01-10T15:00:00Z", 250)])           # a Short's writing later that day, inside the line
    with time_machine.travel(AT(2027, 1, 10, 23, 0), tick=False):
        FIN.forget(); on_the_day = FIN.cover()
    with time_machine.travel(AT(2027, 1, 11, 9, 0), tick=False):
        FIN.forget(); after = FIN.cover()
        assert after >= on_the_day, (f"the credit's cover of January was Rs {on_the_day:,.0f} on 10 Jan at 23:00 and is Rs {after:,.0f} on 11 Jan: "
                                     f"Rs {on_the_day - after:,.0f} of Claude rows dated inside the line now count against his cap")
