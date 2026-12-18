"""JOB 30 E3 (T24b, ruled by the desk): WHAT HE HEARS IS NEVER TURNED OFF TO BUY MOTION. When the month's limit cannot pay everything, the new voice
(long and Short), the Shorts' music, the sound library's variety and the clips' own sound stay ON, and the moving seconds give way first: the
month's reserve, then fewer seconds of moving clip in every Short (governor.bridge_of), never under the first sight's clip - the code's motion
floor. Below the floor the month's one line to him says how many rupees stay uncovered. The count of Shorts and long videos is never lowered.
Fake mode only; fal's key is made up; nothing is bought."""
import pytest
from whatifs import core, governor as G, clips as CL, costguard as CG
from tests.test_tools_partb_money import _shipped, _fill, _clock, _cap, _forget, DEC, ALL5


def _floor_s(): return float(CL.buy(0.1)[1])          # the hero's shortest clip: the first sight's clip, the least a Short moves


def test_what_he_hears_stays_on_and_the_moving_seconds_give_way_first(setting, monkeypatch):
    _shipped(setting, monkeypatch); _fill(1); _clock(monkeypatch, DEC); _cap(setting, 7000)          # a limit too small for everything (the whole plan needs about Rs 7,670), the library still filling
    need = G.sound_plan()["line_usd"]; assert need > 0
    y = G.yields()
    assert y["off"] == frozenset() and all(G.tool_on(i) for i in ALL5)                                 # nothing he hears yields
    assert y["variety_usd"] == need and G.sound_line_usd() == need                                     # ... and the library's variety keeps its whole line
    b = y["bridge"]; cell = core.S("SHORT_CLIP_S_MAX", float)
    assert b and b["gap_inr"] > b["reserve_inr"] > 0 and _floor_s() <= b["clip_s_max"] < cell          # the reserve, then fewer moving seconds a Short - never under the floor
    assert G.short_clip_s_max() == b["clip_s_max"] and b["short_inr"] == 0 and y["fits"] is True       # the plan pays the hero clip that way
    p = G.plan_parts(); assert (p["n_long"], p["n_short"]) == (G.max_long_videos(), core.S("SHORTS_PER_MONTH", int))      # the count is never lowered
    long_voice = next(l for l in CG.lines("long") if l["key"] == "voice"); short_voice = next(l for l in CG.lines("short", fmt="A") if l["key"] == "voice")
    assert long_voice["item"] == short_voice["item"] == "eleven_tts"                                   # the cost model prices the voice he picked, on both
    assert [l for l in CG.lines("short", fmt="A") if l["key"] == "clip_sound"] and [l for l in CG.lines("short", fmt="A") if l["key"] == "sound"]
    aid = G.yield_tell(DEC); row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
    assert "so these wait" not in row["text"] and "Google's voice" not in row["text"] and "it also brings back" not in row["text"], row["text"]      # his line never says a tool waits
    assert f"at most {b['clip_s_max']:.0f} s of moving clip in every Short, not {cell:.0f}" in row["text"] and "all 12 Shorts and 4 long videos are still made" in row["text"], row["text"]


def test_at_the_seed_limit_nothing_he_hears_yields_and_the_plan_fits(setting, monkeypatch):
    """The rehearsal's own line (tools/rehearsal.py: 'at the seed limit a tool he hears yields'), at a new Sheet's seed: green by the rule, not by an edit."""
    _shipped(setting, monkeypatch, ab=False); _fill(); _clock(monkeypatch, DEC); _forget()
    assert core.S("BUDGET_FLOOR_INR") == core.DEFAULTS["BUDGET_FLOOR_INR"][0]
    y = G.yields(); assert not (y["off"] - {"sound_variety"}) and y["fits"] is not False, (sorted(y["off"]), y)
    assert y["off"] == frozenset() and (y["bridge"] is None or y["bridge"]["short_inr"] == 0)


def test_below_the_floor_the_line_says_what_stays_uncovered_and_still_nothing_he_hears_yields(setting, monkeypatch):
    _shipped(setting, monkeypatch); _fill(1); _clock(monkeypatch, DEC); _cap(setting, 5800)          # so small that even the floor of motion does not fit (it fits from about Rs 6,370)
    y = G.yields(); b = y["bridge"]
    assert y["off"] == frozenset() and all(G.tool_on(i) for i in ALL5) and y["fits"] is False
    assert b["clip_s_max"] == _floor_s() and b["short_inr"] > 0                                        # the floor is kept: the first sight still moves
    p = G.plan_parts(); assert (p["n_long"], p["n_short"]) == (G.max_long_videos(), core.S("SHORTS_PER_MONTH", int))
    aid = G.yield_tell(DEC); row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
    assert f"Rs {b['short_inr']:,.0f} stays uncovered" in row["text"] and "so these wait" not in row["text"], row["text"]


def test_the_bridge_prices_the_sound_line_it_keeps(setting, monkeypatch):
    """The sound library's variety stays on, so the plan the bridge prices at fewer moving seconds carries its line too: what the reserve books and
    what stays uncovered add up to the gap of that plan priced WITH the sound line (governor.assume) - never a plan with the line left out."""
    _shipped(setting, monkeypatch); _clock(monkeypatch, DEC)                                           # an EMPTY library: the sound line is at the month's most
    u = core.S("USD_INR", float); hero = CL.hero_usd_s(); res = core.S("MONTH_RESERVE_INR", float)
    for cap in (6370, 6700, 7000):
        _cap(setting, cap); y = G.yields(); b = y["bridge"]; var = y["variety_usd"]
        assert var == G.sound_plan()["line_usd"] == core.S("ELEVEN_SOUND_USD_MONTH", float) and b and b["clip_s_max"] is not None, (cap, y)
        with G.assume((), var, b["clip_s_max"]): q = G.plan_parts()
        real = hero * q["secs"] * u - q["left"]                                                       # the rupees that plan is short of the hero, the sound line in it
        assert b["reserve_inr"] + b["short_inr"] == pytest.approx(real, abs=0.02) and b["reserve_inr"] <= res, (cap, b, real)
        assert y["fits"] is (real <= res + 0.005), (cap, real)


def test_at_the_seed_limit_while_the_library_fills_the_floor_is_short_by_less_than_the_sound_line(setting, monkeypatch):
    """The finding E3 reports, held as a fact: with the tools on and the sound library still EMPTY, the seed limit does not pay even the floor of
    motion - by less than the library's own sound line. Nothing he hears is turned off for it; the count stays; his line says the rupees. With
    the library full (a standing month) the same limit pays the floor."""
    _shipped(setting, monkeypatch); _clock(monkeypatch, DEC); _cap(setting, int(core.DEFAULTS["BUDGET_FLOOR_INR"][0]))
    y = G.yields(); b = y["bridge"]; line_inr = y["variety_usd"] * core.S("USD_INR", float)
    assert y["off"] == frozenset() and all(G.tool_on(i) for i in ALL5) and y["fits"] is False and b["clip_s_max"] == _floor_s() and 0 < b["short_inr"] < line_inr, (y, line_inr)
    assert G.split()["fit"] == core.S("SHORTS_PER_MONTH", int) and G.max_long_videos() == 4
    aid = G.yield_tell(DEC); t = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)["text"]
    assert f"Rs {b['short_inr']:,.0f} stays uncovered" in t and "Tap Set Rs 6,375 to cover Rs 5 of it" in t, t
    _fill(); y = G.yields(); assert y["off"] == frozenset() and y["fits"] is True and y["bridge"]["clip_s_max"] == _floor_s() and y["bridge"]["short_inr"] == 0, y
