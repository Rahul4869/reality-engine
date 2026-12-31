"""Row 6 of the open rows (23 Dec 2026, as the desk changed it at 21:25Z): the plan counts the scripts that will really run on that day at the price one real Short was
billed - a script Rs 31, the rewrite, the jury and the small checks Rs 31 - so 3 scripts are Rs 124 and 7 about Rs 249, until three Shorts of that many scripts have a real
bill; and the writer's brief, the same words in every one of its calls, is cached. Offline."""
import datetime as dt, json

import pytest

from whatifs import core, costguard as CG, formats as FMT, models as M, prompts as P, shorts2 as SH
from whatifs.org import finance as FIN


@pytest.fixture(autouse=True)
def _as_it_ships(setting):
    for k in ("SHORT_SCRIPT_INR", "SHORT_WRITE_REST_INR"): setting(k, core.DEFAULTS[k][0])


def _writing(f="D"): return sum(l["inr"] for l in CG.lines("short", fmt=f) if l["key"] in ("writing", "boost_variants"))

def _bill(sid, inr, scripts, fmt="D"):
    t = core.iso(core.now_utc() - dt.timedelta(days=1)); core.store().append("Specials", [{"ts": t, "id": sid, "kind": "short", "format": fmt, "status": "POSTED", "made": t, "premise": sid, "steps": json.dumps({"scripts": scripts})}])
    core.store().append("Cost_Log", [{"ts": t, "episode_id": sid, "item": "claude_opus", "provider": "anthropic", "units": 1, "inr": inr, "basis": "measured", "role": "short_writer"}])


def test_the_plan_counts_the_scripts_that_really_run_on_that_day(monkeypatch):
    monkeypatch.setattr(FIN, "boost", lambda k, *a: 0); assert _writing() == 124.0
    monkeypatch.setattr(FIN, "boost", lambda k, *a: 4 if k == "THINK_BOOST_VARIANTS" else 0); assert _writing() == 248.0      # the free credit's four more: the one real bill was 249
    assert CG.write_inr("C")["inr"] > 124.0 and CG.write_inr("A")["inr"] == 124.0      # a longer form writes more: never assumed equal, and never under the one real bill


def test_after_three_real_bills_of_that_many_scripts_their_mean_is_counted(monkeypatch):
    monkeypatch.setattr(FIN, "boost", lambda k, *a: 0)
    for i in range(3): _bill(f"SHB7{i}", 260.0, 7)
    assert _writing() == 124.0                                         # three bills of SEVEN scripts say nothing about a day of three
    _bill("SHB31", 100.0, 3); _bill("SHB32", 80.0, 3); assert _writing() == 124.0
    _bill("SHB33", 120.0, 3); assert _writing() == pytest.approx(100.0 * CG.WRITE_MARGIN)
    monkeypatch.setattr(FIN, "boost", lambda k, *a: 4 if k == "THINK_BOOST_VARIANTS" else 0); assert _writing() == pytest.approx(260.0 * CG.WRITE_MARGIN)      # the whole bill of seven, not three plus four more


def test_the_shorts_money_door_asks_the_same_lines_and_0_is_the_older_allowance(setting):
    assert SH.est_inr("A") == round(CG.total(CG.lines("short", fmt="A")), 1)
    setting("SHORT_SCRIPT_INR", "0"); assert CG.write_inr("A")["inr"] == core.S("REPLAN_SHORT_INR", float)


def test_the_writers_brief_is_cached_and_not_a_word_of_it_changes(monkeypatch):
    monkeypatch.setattr(SH, "time_left_min", lambda: None); asked = []; one, rec, toks = M.ask, M.CACHE.record, []
    monkeypatch.setattr(M, "ask", lambda role, system, prompt, *a, **k: (asked.append((role, system)) if role == "short_writer" else None, one(role, system, prompt, *a, **k))[1])
    monkeypatch.setattr(M.CACHE, "record", lambda ep, mid, t, *a: (toks.append(dict(t)), rec(ep, mid, t, *a))[1])
    plain = []; brief = FMT.short_brief; monkeypatch.setattr(FMT, "short_brief", lambda *a, **k: plain.append(brief(*a, **k)) or plain[-1])
    SH.write({"premise": "What if a tornado crossed your road?", "family": "F01"}, "D", "plain", "SHBILL1", [])
    assert SH._STEPS_SEEN["SHBILL1"]["scripts"] == 3                   # on its row: which bills are compared
    assert len(asked) >= 4 and all(str(s).startswith(plain[0]) and isinstance(s, P.Packed) and s.episode for _r, s in asked), len(asked)
    read, wrote = sum(t["read"] for t in toks), sum(t["w5"] + t["w1h"] for t in toks); assert wrote and read >= 3 * wrote, (read, wrote)      # written once, read by every script and every fix


def test_the_month_at_a_scripts_true_price_before_and_after_his_tap(setting, monkeypatch):
    """What row 6 does to the plan (the older money tests keep the older price: tests/test_tools_partb_money.py:_shipped). Before his Rs 20,000 tap the shipped month needs Rs 9,280 (Rs 9,320 until
    23 Dec 2026: nothing is translated, nor paid for it, before the first hit) and even the floor of motion is Rs 1,589 short (RULES 15, V1: the one direction heads every ask, Rs 0.55 a month more); after it December, January and February pay that plan with no clip cut."""
    from tests.test_s1z_fit import _tap, _shipped, _fill, _clock, _forget, DEC, JAN, FEB
    from whatifs import governor as G
    _shipped(setting, monkeypatch); setting("SHORT_SCRIPT_INR", core.DEFAULTS["SHORT_SCRIPT_INR"][0]); setting("LOCALIZE_AFTER_HIT_ON", core.DEFAULTS["LOCALIZE_AFTER_HIT_ON"][0]); _fill(); _clock(monkeypatch, DEC); _forget()
    # 1,589.77 (1,589.83 until 31 Dec 2026): the direction that heads every ask became shorter (data/story/DIRECTION.md, 135 -> 130 tokens), so a form-B stranger look is Rs 5.08, not 5.09
    y = G.yields(DEC); assert G.cap_inr() == 6370 and G.month_need_inr() == 9280 and not y["fits"] and y["bridge"]["short_inr"] == pytest.approx(1589.77, abs=0.01) and G.split(DEC)["fit"] == 12, y
    _tap(monkeypatch, DEC)
    for w in (DEC, JAN, FEB):
        _clock(monkeypatch, w); _forget(); y = G.yields(w); assert G.month_need_inr() == 9280 and y["fits"] and y["bridge"] is None and G.split(w)["fit"] == 12, (w, y)


def test_in_form_d_the_pushs_january_does_not_fit_after_his_tap(setting, monkeypatch):
    """27 Shorts (January by its rate since 25 Dec 2026: the code no longer decides 23 or 27) need Rs 19,890; 23 at a script's true price needed Rs 17,930 (Rs 18,020 while every Short was translated, Rs 15,930 before row 6), over the cap: their clips shrink, none leaves the plan. December and February fit.
    26 Dec 2026 (ruling 28): as shipped January has no count of the push. It is 12 Shorts and fits: need = the cap 11,500 + the hero's seconds (775.2 s at USD 0.035 and Rs 117 = 3,174.44) - what the month's room leaves them
    (10,590 - the reserve 300 - 4 long films x 665.84 x 1.1 - 12 Shorts x 373.17 = 2,882.26) = 11,792.18, up to the next ten. The push's January is held after that, for the month it was written with."""
    from tests.test_s1z_fit import _his, _tap, _clock, _forget, DEC, JAN, FEB
    from whatifs import governor as G
    _his(setting, monkeypatch); setting("SHORT_SCRIPT_INR", core.DEFAULTS["SHORT_SCRIPT_INR"][0]); setting("LOCALIZE_AFTER_HIT_ON", core.DEFAULTS["LOCALIZE_AFTER_HIT_ON"][0]); setting("SHORT_MOTION_ON", "TRUE"); _clock(monkeypatch, DEC); _forget(); _tap(monkeypatch, DEC)
    # JAN 11,830 and FEB 11,520 (11,800 and 11,490 until 31 Dec 2026): a Short's two small Flash looks are now planned at the price of their day (costguard uses models._flash_cells), which doubles on 1 January
    for w, need, fits in ((DEC, 12350, True), (JAN, 11830, True), (FEB, 11520, True)): _clock(monkeypatch, w); _forget(); assert (G.month_need_inr(), G.yields(w)["fits"]) == (need, fits), (w, G.month_need_inr())
    from whatifs import push as PU
    monkeypatch.setattr(PU, "LAST_MONTH", "2027-01"); _clock(monkeypatch, JAN); _forget(); assert (G.month_need_inr(), G.yields(JAN)["fits"]) == (19890, False), G.month_need_inr()      # 27 Shorts: the same two looks each (19,830 before)
