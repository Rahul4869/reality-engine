"""THIRD PR T8 (the desk, 12 Dec 2026; NOTES/LIVE_AUDIT/THIRD_PR_BRIEF.md, DESK_STATE 1868-1873 and 1881-1884): the WHAT-WINS SETTINGS WS1-WS4,
WS6-WS8, WS9 with C-b, C-c with WS7 and C-e - each proven both ways where it can break."""
import datetime as dt, json, os
import pytest
from whatifs import core

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ------------------------------------------------------------------ WS7 and C-c: the mix moves on its own results only on a 2x gap in median views
def test_ws7_the_shorts_a_gap_needs_follow_the_research_row_11():
    from whatifs.org import strategy as STR
    assert STR.SHORT_TWO_X_NEED == 66 and STR.gap_need(2.0) == 66                                    # a 2x difference in views takes 66 Shorts a format
    assert STR.gap_need(1.99) is None and STR.gap_need(1.0) is None and STR.gap_need(0) is None      # under 2x: own results never move the mix
    assert STR.gap_need(7.4) == 8 and STR.gap_need(7.0) == 9 and STR.gap_need(4.2) <= 16 < STR.gap_need(4.0)      # 8 Shorts tell about 7.3x, 16 about 4.1x
    assert all(STR.gap_need(r) >= STR.gap_need(r + 0.5) for r in (2.0, 2.5, 3.0, 5.0, 9.0))         # a larger gap is told sooner, never later


def _arms(setting, a=40, b=30, c=30):
    for k in ("S1", "S2", "S3"): setting("SHORT_SHARE_" + k, "0")
    setting("SHORT_SHARE_A", str(a)); setting("SHORT_SHARE_B", str(b)); setting("SHORT_SHARE_C", str(c)); setting("STRATEGY_ON", "TRUE")


def _js(key):
    return sorted((json.loads(r["numbers"]) for r in core.store().rows("Decisions") if r["key"] == key and r["state"] == "judged"), key=lambda x: x["point"])


def test_ws7_eight_shorts_three_times_under_the_others_move_nothing(setting):
    """The old rule (the median under the others' first quartile) halved a format on 8 Shorts 3x under the rest: 8 Shorts cannot tell that apart."""
    from whatifs.org import strategy as STR
    _arms(setting); n0 = core.now_utc() - dt.timedelta(days=60)
    oth = [("A" if i % 2 else "B", n0 + dt.timedelta(hours=i), 90.0 + i) for i in range(16)]
    mine = [("C", n0 + dt.timedelta(hours=20 + i), 30.0) for i in range(8)]
    assert STR.judge_arms("SHORT_ARMS", "SHORT_SHARE_", oth + mine, 8, 16, 8, "Shorts", floor_in_ten=STR.SHORT_FLOOR_IN_TEN) >= 1
    js = _js("SHORT_SHARE_C"); assert [(j["point"], j["verdict"], j["target"]) for j in js] == [(8, "not below", 30)], js
    assert js[0]["need"] == STR.gap_need(js[0]["others_median"] / 30.0) > 8 and "needs" in next(r["why"] for r in core.store().rows("Decisions") if r["key"] == "SHORT_SHARE_C")
    assert STR.judge_arms("ARMS", "SHORT_SHARE_", oth + mine, 8, 16, 8, "Shorts") >= 1                # another rule keeps the quartile rule: the gap is the Short formats' own
    assert [j["verdict"] for j in _js("SHORT_SHARE_C") if j.get("need") is None and "others_median" not in j] == ["below"]


def test_c_c_a_later_reading_exists_and_a_gap_under_2x_never_moves_the_mix(setting):
    """C-c: judged at 8 and 16 and then never again (strategy.py:135) left a halved format halved for ever. The points go on to 33 and 66: a format
    halved on a wide early gap is judged again, and returns to its share when the later reading is under 2x."""
    from whatifs.org import strategy as STR
    _arms(setting); n0 = core.now_utc() - dt.timedelta(days=90)
    oth = [("A" if i % 2 else "B", n0 + dt.timedelta(hours=i), 100.0) for i in range(200)]
    early = [("C", n0 + dt.timedelta(hours=10 + i), 10.0) for i in range(8)]                         # 10x under: 8 Shorts can tell it
    later = [("C", n0 + dt.timedelta(hours=30 + i), 80.0) for i in range(58)]                         # then as good as the rest
    STR.judge_arms("SHORT_ARMS", "SHORT_SHARE_", oth + early + later, 8, 16, 8, "Shorts", floor_in_ten=STR.SHORT_FLOOR_IN_TEN)
    js = _js("SHORT_SHARE_C")
    assert [j["point"] for j in js] == [8, 16, 33, 66], js                                            # a later reading exists
    assert [(j["verdict"], j["target"]) for j in js] == [("below", 15), ("not below", 30), ("not below", 30), ("not below", 30)], js
    assert [j["need"] for j in js[1:]] == [50, None, None]                                            # 100 against 45 (2.2x needs 50), then 80: under 2x, never a move


# ------------------------------------------------------------------ WS1: the caption lines past 0.82 of the width and 0.80 of the height, counted
def test_ws1_the_caption_lines_past_the_players_buttons_are_counted_and_never_held(tmp_path, monkeypatch):
    from whatifs import shortab as AB
    m = {"font": AB.FONT, "ratio": 0.62, "top": 0.25, "adv": 0.62, "k": None, "measured": True}
    monkeypatch.setattr(AB, "measure", lambda h: m); monkeypatch.setattr(AB, "ANTON", str(tmp_path / "no_font_here.ttf"))
    W, H = 1080, 1920; pl = {"captions": {"words": 2}, "top_s": 3.0, "seconds": 8, "loop_at": 8, "scenes": []}
    units = [{"text": "You see it. Gravitational consequences everywhere.", "start": 0.0, "end": 8.0}]
    AB.ass({"units": units}, str(tmp_path / "c.ass"), pl, W, H)
    groups = [g for _a, _e, g in AB.caption_groups(units, 2, AB._fits(W, H, m))]
    tp = pl["type"]; assert tp["cap_lines"] == len(groups) >= 3, (tp, groups)
    wide = [g for g in groups if AB._width(g, AB._fit(g, AB.sizes(H, m)["Cap"], AB.avail_of(W), W, H, m), W, H, m) / 2.0 + W // 2 > 0.82 * W]
    assert tp["cap_past_w"] == len(wide) >= 1 and len(wide) < len(groups) and tp["cap_past_h"] == 0, (tp, wide)      # the captions stand at 0.62 H
    monkeypatch.setattr(AB, "_probe", lambda p: (W, H)); monkeypatch.setattr(AB, "_frame", lambda *a, **k: None); monkeypatch.setattr(AB, "text_height", lambda *a, **k: int(0.05 * H))
    r = AB.type_report("made.mp4", pl, units)
    assert r["problems"] == [] and r["cap_past_w"] == len(wide) and "0.82 of the width" in r["cap_row"] and "0.8 of the height" in r["cap_row"], r      # a row, never a hold
    from whatifs import contract as CON
    monkeypatch.setattr(CON, "_caption_font", lambda ctx: None); monkeypatch.setattr(CON, "_ab_file", lambda ctx: ({"path": "made.mp4", "plan": pl, "units": units}, None))
    st, ev = CON.p_short_type({}); assert st == CON.PASS and r["cap_row"] in ev, ev


# ------------------------------------------------------------------ WS4: the still stretches of the whole Short, measured and reported (no hold yet)
def test_ws4_the_whole_shorts_still_share_is_measured_and_reported_not_held(monkeypatch):
    import numpy as np
    from whatifs import shortab as AB, motion as MOT, contract as CON
    rng = np.random.default_rng(7); fps = MOT.READ_FPS
    def film(moving_s, still_s, tail_s):
        live = [rng.random((12, 20)).astype(np.float32) * 255 for _ in range(int(moving_s * fps))]
        held = [live[-1]] * int(still_s * fps); tail = [rng.random((12, 20)).astype(np.float32) * 255 for _ in range(int(tail_s * fps))]
        return np.array(live + held + tail), float(moving_s + still_s + tail_s)
    fr = film(4, 4, 2); monkeypatch.setattr(MOT, "_read", lambda path, band: fr)
    r = AB.open_report("x.mp4"); assert r["problems"] == [] and 30.0 <= r["still_pct"] <= 45.0 and r["still_long_s"] >= 3.0, r      # 4 s of 10 held
    monkeypatch.setattr(CON, "_ab_file", lambda ctx: ({"path": "x.mp4"}, None))
    st, ev = CON.p_short_open_move({}); assert st == CON.PASS and f"stands still for {r['still_pct']:g}% of its length" in ev and "20% or more: reported" in ev, ev
    fr = film(10, 0, 0); r = AB.open_report("x.mp4"); assert r["still_pct"] == 0.0 and r["still_long_s"] == 0.0, r                 # a picture that keeps moving
    st, ev = CON.p_short_open_move({}); assert st == CON.PASS and "stands still for 0% of its length" in ev and "reported" not in ev, ev
    assert AB.STILL_REPORT_PCT == 20.0


# ------------------------------------------------------------------ WS2 and WS3: the titles and the first second speak to "you"; the first picture moves
def test_ws2_ws3_the_writer_is_told_you_in_the_title_and_on_the_first_seconds_screen_and_a_moving_first_person_view(setting):
    from whatifs import formats as FMT
    for f in ("S1", "S2", "S3", "A", "B", "C"):
        b = FMT.short_brief(f)
        assert "it puts 'you' or 'your' on the screen in the first second" in b and "THE TITLE speaks to the viewer too: 'you' or 'your' in it wherever the idea allows" in b, f
        assert "keeps those words" in b, f                                                                       # "What if" stays
    a, c = FMT.SHORT_BRIEF["A"], FMT.SHORT_BRIEF["C"]
    assert "with 'you' or 'your' in it: name that thing" in a and "in at most six words, with 'you' or 'your' in it (IF THIS HIT YOUR STREET)" in a
    assert "beginning 'What if'" in c and "'you' or 'your' in it wherever the idea allows (What if your shadow walked away?)" in c and "six words, with 'you' or 'your' in it" in c
    assert FMT.SHORT_BRIEF["B"].count("'Your") >= 1                                                               # B's titles begin 'Your' already
    assert "the first picture MOVES as his eyes would" in FMT.SHORT_HOUSE
    assert "The FIRST scene's picture is seen through the viewer's own eyes" in FMT.SHORT_SCENES and "already moving: the hero clip opens the Short on it" in FMT.SHORT_SCENES
    for f in ("A", "B", "C"): assert "The FIRST scene's picture is seen through the viewer's own eyes" in FMT.short_brief(f), f
    from whatifs import shorts2 as SH
    assert "first-person move forward" in SH._motion_prompt("p", "picture") and "keeps moving forward" in SH._motion_prompt("p", "chain")      # the hero clip moves


# ------------------------------------------------------------------ WS6: a winner's follow-up the same day stays allowed
def test_ws6_a_winners_follow_up_is_due_the_same_day_outside_the_cadence(setting):
    from whatifs import shorts2 as SH, ladder as LAD
    now = core.now_utc(); st = core.store(); t = core.iso(now - dt.timedelta(hours=2))
    st.append("Specials", [{"ts": t, "id": "SHT8W1", "kind": "short", "title": "What if your bath had no bottom?", "format": "A", "status": "POSTED", "made": t,
                            "premise": "What if your bath had no bottom?", "script": "Your bath has no bottom."}])
    assert not SH.cadence(now)[0]                                                                                 # the cadence waits its gap after this morning's Short
    q = LAD.order_followup("SHT8W1", "yt_SHT8W1", 9000, 1000, 24, now)
    assert q["status"] == "ORDERED" and SH.order_due(now)["video_key"] == "SHT8W1"                                 # ... the winner's follow-up is due at once, the same day
    assert core.S("SHORT_EYE_FOLLOW_H", float) == 3.0 and core.S("SHORTS_WEEKLY_CAP", int) >= core.S("PUSH_SHORTS_PER_WEEK", int) + 1      # his eye holds it 3 h at most


# ------------------------------------------------------------------ WS8: the Programme's odds, said plainly, never promised
def test_ws8_the_programmes_odds_are_on_his_goal_card_in_plain_words():
    from whatifs import dash as DS
    g = DS._goal(); o = g["odds"]
    assert o == DS.PROGRAMME_ODDS and "about 1 in 10" in o and "4 reached 10 million" in o and "never a promise" in o and "39 small channels" in o
    page = open(os.path.join(ROOT, "mission_control", "mission_control.html"), encoding="utf-8").read()
    assert "${g.odds ? `<p class=\"small muted\" style=\"margin-top:12px\">${esc(g.odds)}</p>` : \"\"}" in page
    assert "odds: \"Of 39 small channels" in open(os.path.join(ROOT, "mission_control", "sample.js"), encoding="utf-8").read()      # G2 (22 Dec 2026): the sample snapshot stands beside the page


# ------------------------------------------------------------------ WS9 and C-b: the writing estimate follows the measured bill, by itself
def _c_short(sid, inr, days, roles=("short_writer", "jury_claude"), basis="measured"):
    st = core.store(); t = core.iso(core.now_utc() - dt.timedelta(days=days))
    st.append("Specials", [{"ts": t, "id": sid, "kind": "short", "format": "C", "status": "POSTED", "made": t, "premise": "What if " + sid}])
    st.append("Cost_Log", [{"ts": t, "episode_id": sid, "item": "claude_sonnet", "provider": "anthropic", "units": 1, "inr": inr / len(roles), "basis": basis, "role": r} for r in roles])

def test_ws9_c_b_the_writing_estimate_gives_way_to_the_measured_bill_after_three(setting):
    from whatifs import costguard as CG, formats as FMT
    est = core.S("REPLAN_SHORT_INR", float) * FMT.short_scale("C")
    assert est == 94.5 and CG.write_inr("C") == {"inr": 94.5, "n": 0, "measured": False, "est": 94.5}                # none measured: the written allowance
    def writing(f): return next(l for l in CG.lines("short", fmt=f) if l["key"] == "writing")["unit_inr"]
    _c_short("SHT8C1", 70.0, 9); _c_short("SHT8C2", 90.0, 8)
    _c_short("SHT8CX", 500.0, 7, roles=("short_stranger",)); _c_short("SHT8CY", 500.0, 7, basis="estimate")      # another call, an unmeasured row: not the writing
    assert CG.write_inr("C")["measured"] is False and CG.write_measured("C") == [70.0, 90.0] and writing("C") == 94.5      # two: the estimate still stands
    _c_short("SHT8C3", 110.0, 6)
    w = CG.write_inr("C"); assert w["measured"] is True and w["n"] == 3 and w["inr"] == pytest.approx(103.5) and writing("C") == pytest.approx(103.5)      # the third: the bill, +15%
    assert writing("A") == core.S("REPLAN_SHORT_INR", float)                                                     # each format on its own bill
    for i in range(12): _c_short(f"SHT8D{i:02d}", 60.0, 5 - i * 0.1)
    assert CG.write_inr("C")["inr"] == pytest.approx(69.0)                                                              # the last ten measured
    assert (CG.WRITE_MEASURED_MIN, CG.WRITE_MEASURED_LAST, CG.WRITE_MARGIN) == (3, 10, 1.15)


def test_ws9_the_dashboards_whole_story_line_says_when_the_writing_is_on_its_real_bill(setting):
    from whatifs import dash as DS
    for k in ("S1", "S2", "S3"): setting("SHORT_SHARE_" + k, "0")
    setting("SHORT_SHARE_A", "42"); setting("SHORT_SHARE_B", "25"); setting("SHORT_SHARE_C", "33")
    setting("WHOLE_CARRIED", f"2 of 4|7055|{core.now_utc():%Y-%m}|x")
    assert DS._whole_line() == "Whole-story Shorts this month: the money carries 2 of 4. Rs 7,055 a month for AI, services and GitHub's machines would carry all 4."
    for i in range(3): _c_short(f"SHT8E{i}", 80.0, 3 - i)
    assert DS._whole_line().endswith("would carry all 4. Their writing is priced on its real bill: Rs 92 a Short.")


# ------------------------------------------------------------------ C-e: the checks' words name every scenes format
def test_c_e_the_scenes_checks_name_a_b_and_c():
    from whatifs import contract as CON
    rows = {r[0]: r[3] for r in CON.FEATURES if r[0] in ("short_story", "short_type", "short_open_move", "short_scenes", "short_bed")}
    assert len(rows) == 5 and all("(A, B, C)" in t and "of format A " not in t for t in rows.values()), rows
    src = open(os.path.join(ROOT, "whatifs", "clipsound.py"), encoding="utf-8").read()
    assert "format A or B" not in src and "(A, B, C) records them" in src
