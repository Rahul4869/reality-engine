"""FAULTS SEEN BEFORE THE WATCHED LIVES (24 Dec 2026, WATCHED_RUNS.md part G): one section a fault. Fake mode, no keys."""
import datetime as dt, json, os, re, sys
import pytest
from whatifs import core, governor as G, silence as SIL, storycold as COLD
from tests.test_years_24dec import D, H, T26, _at, _jan, _z, cards, live, plain      # noqa: F401 - live: the fixture

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def out_on(sid, day, feed):
    core.store().append("Specials", [{"id": sid, "kind": "short", "slate": "story:x", "title": sid, "status": "POSTED", "made": _z(_jan(1)), "sec": "30"}])
    core.store().append("Lifetime", [{"yt_id": "yt" + sid, "video_key": sid, "kind": "short", "published": _z(day), "covered": 4, "days": "[]", "sources": json.dumps({"SHORTS": [[0, feed, 0]]}), "marks": json.dumps({"3": [3.1, feed]})}])


# ------------------------------------------------------------------ G1. a rest is not followed by a second one for the films sent before it
def test_films_sent_before_a_rest_never_start_the_next_one(live):
    for i in (1, 2, 3): out_on(f"A{i}", _jan(i), 10)
    with _at(T26): assert COLD.rest()
    for i in (18, 19, 20): out_on(f"B{i}", _jan(i, 3), 10)      # sent before it, read by YouTube only while it lasted
    with _at(T26 + 14 * D + H): assert not COLD.rest() and not cards("posting_rest", "OPEN") and not COLD.resting()
    for i in (15, 17): out_on(f"C{i}", T26 + i * D, 10)
    with _at(T26 + 19 * D): assert not COLD.rest()                # two after it
    out_on("C18", T26 + 18 * D, 10)
    with _at(T26 + 21 * D): assert COLD.rest() and "again" in cards("posting_rest", "OPEN")[0]["text"]

def test_his_tap_ends_the_rest_and_the_count_begins_at_his_tap(live):
    for i in (1, 2, 3): out_on(f"A{i}", _jan(i), 10)
    with _at(T26): assert COLD.rest()
    with _at(T26 + 2 * D): COLD.end_rest(None, "REST END")
    for i in (3, 4, 5): out_on(f"B{i}", T26 + i * D, 10)
    with _at(T26 + 9 * D): assert COLD.rest()


# ------------------------------------------------------------------ G3. a comma in a money cell
@pytest.mark.parametrize("said, mk, cap", [("2026-12=9,260", "2026-12", 9260), ("2026-12=9,260,2027-01=13,250", "2027-01", 13250), ("2026-12=9260, 2027-01=1,00,000", "2027-01", 100000), ("2026-12=Rs 9,260.50", "2026-12", 9260.5),
                                           ("2026-12=900,2027-01=5226", "2026-12", 900), ("2026-12=900,2027-01=5226", "2027-01", 5226), ("2026-12=9.260,00", "2027-01", None)])
def test_a_months_cap_is_read_with_its_commas(setting, said, mk, cap): setting("MONTH_CAP_OVERRIDES", said); assert G.month_override_inr(mk) == cap

def test_every_reader_of_the_months_money_reads_them(setting):
    from whatifs import allin as ALL, push as PU
    setting("MONTH_CAP_OVERRIDES", "2026-12=9,260,2027-01=13,250"); want = {"2026-12": "9260", "2027-01": "13250"}
    assert ALL._parse(core.S("MONTH_CAP_OVERRIDES")) == PU._parse(core.S("MONTH_CAP_OVERRIDES")) == want

@pytest.mark.parametrize("said, read", [("13,500", 13500.0), ("Rs 13,500", 13500.0), ("\u20b913,500", 13500.0), ("1,00,000", 100000.0), ("13500", 13500.0), ("13500.5", 13500.5)])
def test_a_number_cell_too(setting, said, read): setting("BUDGET_ALL_IN_INR", said); assert core.S("BUDGET_ALL_IN_INR", float) == read and G.unreadable_money() == []

@pytest.mark.parametrize("cell, said", [("BUDGET_ALL_IN_INR", "13.5k"), ("BUDGET_ALL_IN_INR", "13,5"), ("BUDGET_ALL_IN_INR", "nan"), ("MONTH_CAP_OVERRIDES", "2026-12=nine"), ("MONTH_CAP_OVERRIDES", "Dec 2026=9260"), ("OWN_PLANS_INR", "2027-01")])
def test_a_money_cell_that_cannot_be_read_is_told_him_once(live, setting, cell, said):
    assert G.unreadable_money() == []; setting(cell, said); assert [k for k, _v in G.unreadable_money()] == [cell]
    with _at(T26): assert G.tell_unreadable() == 1 and G.tell_unreadable() == 0
    c, = cards("money_cell", "OPEN"); t = c["text"]; plain(t.replace(cell, "")); assert cell in t and said in t and "Settings" in t and "for example" in t
    setting(cell, core.DEFAULTS[cell][0])
    with _at(T26 + H): G.tell_unreadable(); assert not cards("money_cell", "OPEN")      # mended: the card leaves by itself

def test_the_tick_looks_in_a_pause_too():
    import inspect
    from whatifs import manage as MG
    assert "tell_unreadable()" in inspect.getsource(MG.tick)


# ------------------------------------------------------------------ G4. no message sends him to Claude: after 10 January 2027 he has none
def test_no_message_to_him_names_claude_as_a_helper():
    for name in ("whatifs", "tools"):
        for f in sorted(os.listdir(os.path.join(ROOT, name))):
            if f.endswith(".py") and not f.startswith("livesim"):
                t = open(os.path.join(ROOT, name, f), encoding="utf-8").read(); assert not re.search(r"(?i)(open|ask|paste it to) claude\b(?! (code|credit))", t), f

def test_the_alarm_names_the_road_that_stays():
    says = [do for _why, do in SIL.STOPS.values()] + [SIL.MEND]; assert all("On your dashboard" in x.replace("on your", "On your") and "tap Build it" in x for x in says if "mend" in x) and sum("mend" in x for x in says) >= 4
    plain(SIL.MEND)


# ------------------------------------------------------------------ G5. the simulated sellers bill a voice by its seconds, as Google's page does
@pytest.mark.parametrize("at, rate", [("2026-12-29T06:00:00Z", 9.0), ("2027-01-12T06:00:00Z", 18.0)])
def test_the_simulated_google_bills_a_voice_as_its_own_reply_says(at, rate):
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from tools import livesim_world as W
    assert W.voice_usd(core.parse_iso(at).timestamp(), 250) == pytest.approx((250 * rate + 100 * rate / 18) / 1e6)      # ten seconds: 250 tokens of sound, 100 of text at half a dollar, one from January
    src = open(os.path.join(ROOT, "tools", "livesim_world.py"), encoding="utf-8").read(); assert 'self.pay(t, "google", 0.02)' not in src

def test_the_life_calls_a_hundredth_that_is_billed_and_not_booked_a_fault():
    src = open(os.path.join(ROOT, "tools", "livesim_checks.py"), encoding="utf-8").read(); assert "month * 1.25 + 150" not in src and "month * 1.01 + 10" in src
