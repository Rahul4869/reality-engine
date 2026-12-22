"""FORM E "THE COUNTED EVENT" (22 Dec 2026), task 5: what one Short of it costs stands on the lines of the one cost model before anything is bought, and the three guards of its turn - it
never takes a launch-slate row, never a winner's follow-up, and gives its place to form D when the bench holds no judged premise of its own families. Offline, nothing is paid."""
import json
import pytest
from whatifs import core, costguard as CG, formats as FMT, looks as LK, premise as PRM, publicdoor as PD, samplekinds as SK, shortab as AB, shorts2 as SH
from tests.test_form2_plan import T1, planned
from tests.test_s1d_look import calibrated

def _by(fmt, **kw): return {l["key"]: l for l in CG.lines("short", fmt=fmt, **kw)}


# ---------------------------------------------------------------- the money
def test_every_paid_call_of_the_form_has_its_line_at_its_own_kind_s_price():
    e, u = _by("E"), core.S("USD_INR", float); n = FMT.SHORTS["E"]["scenes"][1] + FMT.event("E")["open_pics"] - 1      # the most scenes, the first one in two pictures
    assert e["hero_clips"]["calls"] == {"sell:" + LK.clip_kind(): n} and abs(e["hero_clips"]["inr"] - n * SK.KINDS[LK.clip_kind()]["bound"] * u) < 0.01
    assert e["pictures"]["calls"] == {"sell:" + LK.FIGURE_KIND: n + 1} and abs(e["pictures"]["inr"] - (n + 1) * LK.plan_usd() * u) < 0.01 and "pictures_plain" not in e      # each is bought with a reference: the maker that takes one
    assert "film_judge" in e and e["film_judge"]["inr"] == _by("D")["film_judge"]["inr"] and "his" not in e["pictures"]["what"] and "figure" not in e["pictures"]["what"]
    with LK.voice_force("D"): assert e["voice"]["item"] == _by("D")["voice"]["item"]
    assert SH.est_inr("E") == pytest.approx(CG.total(list(e.values())))

def test_the_real_plan_never_costs_more_than_its_estimate_and_a_dearer_clip_kind_moves_it(setting):
    pl = planned(); real = _by("E", shots=pl["shots"], seconds=pl["seconds"]); est = _by("E")
    assert real["hero_clips"]["inr"] <= est["hero_clips"]["inr"] and real["pictures"]["inr"] <= est["pictures"]["inr"] and real["hero_clips"]["calls"] == {"sell:" + LK.clip_kind(): 9}
    was = est["hero_clips"]["inr"]; other = next(k for k in LK.CLIP_KINDS if k != LK.clip_kind() and SK.KINDS[k]["bound"] > SK.KINDS[LK.clip_kind()]["bound"]); setting("SHORT_CLIP_KIND", other); assert _by("E")["hero_clips"]["inr"] > was

def test_switched_off_it_moves_no_number_of_the_month():
    from whatifs import governor as G
    assert "E" not in FMT.short_shares() and G.short_inr() == pytest.approx(SH.est_inr("D") if set(FMT.short_shares()) == {"D"} else G.short_inr()) and G.motion_on() == (set(FMT.short_shares()) == {"D"} and core.S("SHORT_MOTION_ON", bool) and core.S("SHORTS_TRACK_ON", bool))


# ---------------------------------------------------------------- the guards of its turn
def _bench(*rows):
    core.store().replace("Premise_Bench", [{"bench_id": f"PB{i}", "added": core.iso(), "status": "READY", "premise": p, "headline": p, "family": f, "combined": 9 - i, "src": s} for i, (p, f, s) in enumerate(rows)])

@pytest.fixture
def e_turn(monkeypatch, setting):
    """The second form is the one this Short is picked in (its share stands for the turn), both judges ready; the run is stopped at its first step after the topic and what it had is read."""
    class Reached(Exception): pass
    got = {}; setting("SHORT_SHEET_FILE", "sheet.png"); setting("SHORT_SHARE_D", "100"); calibrated("D"); calibrated("E"); core.store().replace("Specials", [])
    monkeypatch.setattr(FMT, "short_pick", lambda ep, hist=(), premise=None: "E"); monkeypatch.setattr(SH, "launch_slate", lambda: [])
    def est(fmt, *a, **k): got["fmt"] = fmt; raise Reached()
    monkeypatch.setattr(SH, "est_inr", est); real = SH.pick_topic
    def pick(order=None, now=None, fmt=None): got["topic"] = real(order, now, fmt); return got["topic"]
    monkeypatch.setattr(SH, "pick_topic", pick)
    def run(**k):
        got.clear()
        with pytest.raises(Reached): SH.run(force=True, publish=False, now=core.now_utc(), **k)
        return got["fmt"], got["topic"]
    return run

def test_it_takes_the_best_premise_of_its_own_families(e_turn):
    _bench(("What if you slept for a year?", "F01_body", "ai"), ("What if the Moon fell?", "F09_space", "ai"), ("What if a glacier melted in a day?", "F06_nature", "ai"))
    fmt, t = e_turn(); assert fmt == "E" and t["premise"] == "What if the Moon fell?"

def test_with_no_judged_premise_of_its_families_the_short_is_form_d_s(e_turn):
    _bench(("What if you slept for a year?", "F01_body", "ai")); fmt, t = e_turn(); assert fmt == "D" and t["premise"] == "What if you slept for a year?"
    _bench(("What if you slept for a year?", "F01_body", "ai"), ("What if the sea caught fire?", "", "ai")); assert e_turn()[0] == "D"      # a premise whose family nobody told is not one of its own
    core.store().replace("Premise_Bench", []); r = SH.run(force=True, publish=False, now=core.now_utc()); assert r["skipped"] == "no topic"      # an empty bench: as before

def test_a_topic_he_sent_is_made_next_in_the_form_it_fits(e_turn, setting):
    for c in ("OWNER_READBACK_ON", "STRATEGY_ON", "TWO_SCREENS_ON"): setting(c, "TRUE")
    _bench(("What if the Moon fell?", "F09_space", "ai"), ("What if you never slept again?", "F01_body", "owner")); fmt, t = e_turn(); assert fmt == "D" and t["premise"] == "What if you never slept again?"
    _bench(("What if the Moon fell?", "F09_space", "ai"), ("What if the Sun went dark tonight?", "F09_space", "owner")); fmt, t = e_turn(); assert fmt == "E" and t["premise"] == "What if the Sun went dark tonight?"

def test_it_never_makes_a_winner_s_follow_up_whatever_form_won(e_turn, monkeypatch):
    _bench(("What if the Moon fell?", "F09_space", "ai"))
    for won in ("D", "E"):
        core.store().replace("Specials", []); core.store().append("Specials", [{"id": "SHWIN", "kind": "short", "format": won, "title": "The Moon", "premise": "What if the Moon fell?", "script": "x", "status": "POSTED"}])
        for more in ({}, {"push": True, "format": won}):
            monkeypatch.setattr(SH, "order_due", lambda now=None: dict({"video_key": "SHWIN", "premise": "What if the Moon fell?"}, **more)); assert e_turn()[0] == "D", (won, more)

def test_it_never_takes_a_row_of_the_launch_slate(e_turn, monkeypatch):
    monkeypatch.undo(); assert "E" not in FMT.SLATE_FORMS and SH.launch_slate() and SH._slate_topic("E") is None and SH._slate_topic("D")


def test_the_daily_brief_counts_no_share_that_no_rule_may_move(setting):
    """SHORT_SHARE_E is no lever: the form turns on by its own count (coldstart), never by a strategy decision - so his brief never says it counts toward one, and says what it said before."""
    from whatifs.org import strategy as STR
    setting("STRATEGY_ON", "TRUE"); said = STR.targets(core.now_utc()); shares = {k for k in said if k.startswith("SHORT_SHARE_")}
    assert "SHORT_SHARE_E" not in STR.PORTFOLIO and shares == {k for k in STR.PORTFOLIO if k.startswith("SHORT_SHARE_")}
    assert not any(c.startswith("E ") for c in STR.counting(core.now_utc())) and any(c.startswith("D ") for c in STR.counting(core.now_utc()))
