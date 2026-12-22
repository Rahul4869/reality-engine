"""UPDATE 1 U6-U10 (13 Dec 2026) on the Shorts: one more opening kind for A and B from the count's numbers (U6), two title arms half and half until
our numbers decide (U7), a floor of public views under a relative winner (U8), the first-frame remake's margin for the spread too (U9), and the
playbook's rules and the research brief's line where they fit a Short (U10)."""
import json
import os

import cv2
import numpy as np

from tests.test_job3_short_formats import script
from tests.test_pr14_short_pictures import film, on
from whatifs import breakout as BK, core, formats as FMT, media as MD, shortab as AB, shorts2 as SH
from whatifs.org import shortseat as SEAT


# ------------------------------------------------------------------ U6: one more opening kind each for A and B, and the rotation it needs
def test_a_and_b_each_get_one_measured_opening_kind_and_c_and_s1_keep_theirs(setting):
    setting("SHORT_OPENINGS_2_ON", "TRUE")
    assert FMT.short_hooks("A") == ("you_pov", "eyes_move") and FMT.short_hooks("B") == ("you_pov", "pov_words") and FMT.short_hooks("C") == ("you_pov",)
    assert len(FMT.short_hooks("S1")) == 4 and "eyes_move" not in FMT.short_hooks("S1")
    setting("SHORT_OPENINGS_2_ON", "FALSE"); assert FMT.short_hooks("A") == FMT.short_hooks("B") == ("you_pov",)


def test_the_new_kind_reaches_the_writer_as_its_rule_and_never_the_long_videos_list(setting):
    setting("SHORT_OPENINGS_2_ON", "TRUE")
    from whatifs import brain as BR
    b = FMT.short_brief("A", "eyes_move"); assert FMT.SHORT_OPENINGS["eyes_move"] in b
    assert FMT.SHORT_OPENINGS["pov_words"] in FMT.short_brief("B", "pov_words")
    assert "eyes_move" not in BR.HOOK_ARCHETYPES and "pov_words" not in BR.HOOK_ARCHETYPES      # the long videos' cold opens keep their list


def test_a_format_whose_two_kinds_were_both_just_used_is_never_held_for_rotation(setting):
    setting("SHORT_OPENINGS_2_ON", "TRUE"); sc = script("A")
    both = [{"format": "A", "hook": "you_pov", "id": "x1"}, {"format": "A", "hook": "eyes_move", "id": "x2"}]
    assert not any("must rotate" in p for p in FMT.short_kept_report(sc, "A", hook="you_pov", last=both)["problems"])
    one = [{"format": "A", "hook": "you_pov", "id": "x1"}, {"format": "B", "hook": "you_pov", "id": "x2"}]
    assert any("must rotate" in p for p in FMT.short_kept_report(sc, "A", hook="you_pov", last=one)["problems"])


def test_the_learning_core_rotates_the_two_kinds_and_keeps_its_control_share(setting):
    setting("SHORT_OPENINGS_2_ON", "TRUE")
    assert SH.hook_for("A", [{"format": "A", "hook": "you_pov"}], "EPX1")["level"] == "eyes_move"
    assert core.DEFAULTS["BRAIN_HOLDOUT"][0] == "0.2"


# ------------------------------------------------------------------ U7: two title arms
def made(fmt, title, i):
    core.store().append("Specials", [{"id": f"T{fmt}{i}", "kind": "short", "format": fmt, "title": title, "made": core.iso()}])


def test_the_title_arms_go_half_and_half_over_the_made_a_and_c_shorts(setting):
    setting("SHORT_TITLE_ARMS", "question|statement")
    made("A", "What if your bath boiled?", 1); assert SH.title_form("A", "E1") == "statement"
    made("C", "Your shadow walks away", 2); assert SH.title_form("C", "E2") in ("question", "statement")
    made("A", "What if the Moon fell?", 3); assert SH.title_form("A", "E3") == "statement"
    assert SH.title_form("B", "E4") == "" and core.DEFAULTS["SHORT_TITLE_ARMS"][0] == "question|statement"
    setting("SHORT_TITLE_ARMS", "question"); assert SH.title_form("A", "E5") == "question"


def test_our_own_numbers_decide_the_arm_once_one_is_proven(setting):
    setting("SHORT_TITLE_ARMS", "question|statement")
    core.store().append("Technique_Evidence", [{"technique_id": "short:title:statement", "format": "short", "family": "title", "level": "statement", "status": "proven"},
                                               {"technique_id": "short:title:question", "format": "short", "family": "title", "level": "question", "status": "testing"}])
    made("A", "Your sky froze", 1); made("A", "Your bath boils", 2)
    assert SH.title_form("A", "E9") == "statement"


def test_the_statement_arm_reaches_the_writer_and_its_title_is_checked(setting):
    b = FMT.short_brief("A", "you_pov", (), title="statement")
    assert "plain statement" in b and "NO question mark" in b and FMT.TITLE_STATEMENT["A"][1] in b
    assert FMT.short_brief("A", "you_pov", ()) == FMT.short_brief("A", "you_pov", (), title="question")
    sc = script("A"); sc["title_form"] = "statement"; sc["title"] = "What if your bath boiled?"      # THE ONE PR (the desk's ruling) - a pin moved by design: the form
    assert not any("plain statement" in p or "CAPITALS" in p for p in AB.story_report(sc, "A")["problems"])      # it came out as is kept (never a hold, never a rewrite)
    from whatifs import brain as BR; assert BR.title_pattern(sc["title"]) == "question" and SH._form_of(sc["title"]) == "question"      # and learned as what it is
    sc["title"] = "Your bath is boiling"; assert not any("plain statement" in p for p in AB.story_report(sc, "A")["problems"])
    from whatifs import fakes as FK                                                                       # the offline writer follows the arm it is given
    for f_ in ("A", "C"):
        t_ = json.loads(FK._fake_short(f"SHORT FORMAT: {f_}\nPREMISE: What if rain fell upward?\n" + FMT.short_brief(f_, "you_pov", (), title="statement")))["title"]
        assert not t_.endswith("?") and t_.startswith("You ") and sum(1 for w in t_.split() if len(w) > 1 and w.isupper()) == 1, t_
        assert json.loads(FK._fake_short(f"SHORT FORMAT: {f_}\nPREMISE: What if rain fell upward?\n" + FMT.short_brief(f_, "you_pov", ())))["title"].endswith("?")


# ------------------------------------------------------------------ U8: the winner's floor
def test_a_relative_winner_needs_the_floor_of_public_views_before_a_paid_follow_up(setting):
    setting("WINNER_FLOOR_VIEWS", "300"); setting("SHORTS_BREAKOUT_X", "3"); setting("BREAKOUT_MIN_HISTORY", "3")
    assert BK.short_winner(30, [10, 10, 10]) == (False, 10) and BK.short_winner(300, [10, 10, 10])[0]
    setting("WINNER_FLOOR_VIEWS", "0"); assert BK.short_winner(30, [10, 10, 10])[0]
    assert core.DEFAULTS["WINNER_FLOOR_VIEWS"][0] == "1500"                                                 # U8 revised (13 Dec): 1,000, not 300; JOB 56 (22 Dec): 1,500 - YouTube's first test passed


def test_u8_revised_the_gates_read_retention_once_youtube_gives_it(setting, monkeypatch):
    from whatifs import publish as PUB
    d = core.DEFAULTS; assert (d["WINNER_ENGAGED_MIN"][0], d["WINNER_APV_MIN"][0], d["WINNER_APV_MIN_C"][0]) == ("0.60", "70", "50")
    for k in ("WINNER_ENGAGED_MIN", "WINNER_APV_MIN", "WINNER_APV_MIN_C"): setting(k, d[k][0])
    ok, why = BK.retention_gate("Y", "2026-12-10T00:00:00Z", "A"); assert ok is None and "waiting for Analytics" in why, why      # offline nothing is readable: JOB 38 (G2, BY DESIGN) - it waits, views alone never decide
    monkeypatch.setattr(PUB, "yt_retention", lambda vid, s: (0.55, 80.0)); ok, why = BK.retention_gate("Y", "", "A"); assert not ok and "55%" in why and "60%" in why, why
    monkeypatch.setattr(PUB, "yt_retention", lambda vid, s: (0.7, 65.0)); assert not BK.retention_gate("Y", "", "A")[0] and BK.retention_gate("Y", "", "C")[0]      # C's bar is 50
    monkeypatch.setattr(PUB, "yt_retention", lambda vid, s: (0.7, 75.0)); assert BK.retention_gate("Y", "", "B")[0]
    setting("SHORTS_WINNER_MIN_VIEWS", "100"); setting("WINNER_FLOOR_VIEWS", "1000"); assert not BK.short_winner(500, [])[0] and BK.short_winner(1000, [])[0]      # the floor with no history too


def test_u8_revised_a_relative_winner_held_back_says_which_gate_on_its_ladder_row(monkeypatch, setting):
    import datetime as dt
    from tests.test_v12_ladder import _quiet, _short, _row, _monitored, NOW
    from whatifs import publish as PUB, ladder as LAD
    for k in ("WINNER_FLOOR_VIEWS", "WINNER_ENGAGED_MIN", "WINNER_APV_MIN", "WINNER_APV_MIN_C"): setting(k, core.DEFAULTS[k][0])
    _quiet(monkeypatch); st = core.store()
    for i in range(3): _short(f"SHO{i}", f"po{i}", 9, now=NOW, v24=100 * (i + 1), v48=300 * (i + 1))      # the usual at 24 hours: 200
    for k in ("SHF", "SHR", "SHW"): _short(k, "p" + k, 0, now=NOW - dt.timedelta(hours=25))
    ret = {"yt_SHR": (0.5, 80.0), "yt_SHW": (0.8, 80.0)}; monkeypatch.setattr(PUB, "yt_retention", lambda vid, s: ret.get(vid, (None, None)))      # JOB 38 (G2, BY DESIGN): SHW is followed only once Analytics reads it
    monkeypatch.setattr(PUB, "yt_engaged", lambda vid, s: {"yt_SHW": 4000}.get(vid))
    _monitored(monkeypatch, {"yt_SHF": 900, "yt_SHR": 5000, "yt_SHW": 5000})
    assert [f["key"] for f in BK.monitor(NOW)] == ["SHW"] and [q["video_key"] for q in st.rows("Breakout_Queue")] == ["SHW"]
    assert "under the 1,500 a follow-up needs" in _row("SHF")["note"] and "only 50% of its viewers" in _row("SHR")["note"] and "watched 80% on average" in _row("SHW")["note"]      # JOB 56: the floor's default is 1,500 (was 1,000)
    assert LAD.row("SHF") and not [q for q in st.rows("Breakout_Queue") if q["video_key"] in ("SHF", "SHR")]


# ------------------------------------------------------------------ U9: the spread's margin
def _halves(h, w, luma, c):
    row = np.where(np.arange(w) < w // 2, luma - c, luma + c).astype(np.uint8)
    return cv2.cvtColor(np.repeat(row[None, :], h, axis=0), cv2.COLOR_GRAY2BGR)


def _make(tmp_path, monkeypatch, ep, luma, c):
    seeds = []; real = MD.still
    def still(prompt, path, ep_, seed=None, w=None, h=None, **k):
        seeds.append(seed); real(prompt, path, ep_, seed=seed, w=w, h=h, **k)
        if seed == f"{ep}|0": cv2.imwrite(path, _halves(h, w, luma, c))
        return path, None
    monkeypatch.setattr(MD, "still", still)
    sc = film(); wd = str(tmp_path / "w"); os.makedirs(wd); v = SH.voice(sc, ep, wd); pl = SH.plan(sc, v["timeline"], "S1")
    return seeds, SH.make(sc, v, pl, ep, wd)


def test_a_first_picture_bright_enough_but_inside_the_spreads_margin_is_made_once_more(tmp_path, monkeypatch, setting):
    on(setting); lo = core.S("SHORT_FIRST_CONTRAST_MIN", float)
    seeds, m = _make(tmp_path, monkeypatch, "SHU9A", 110, lo + 1)
    assert seeds[:2] == ["SHU9A|0", "SHU9A|0|light"] and m["first"]["remade"], (seeds[:3], m["first"])


def test_a_first_picture_at_the_spreads_margin_is_kept(tmp_path, monkeypatch, setting):
    on(setting); lo = core.S("SHORT_FIRST_CONTRAST_MIN", float)
    seeds, m = _make(tmp_path, monkeypatch, "SHU9B", 110, lo + SEAT.FIRST_MARGIN + 1)
    assert "SHU9B|0|light" not in seeds and not m["first"].get("remade"), (seeds[:3], m["first"])


# ------------------------------------------------------------------ U10: the rules the Shorts kept and the brief's line reach a Short's writer
# LEARN D (22 Dec 2026, moved BY DESIGN): a long video's active rule no longer reaches a Short - none was ever judged on one; only a rule kept by the Shorts' own trial does
def test_at_most_two_fitting_rules_and_one_brief_line_reach_a_shorts_writer(setting):
    setting("SHORT_PLAYBOOK_RULES", "2"); setting("SHORT_BRIEF_LINES", "1"); setting("PLAYBOOK_ON", "TRUE"); setting("RESEARCH_ON", "TRUE")
    core.store().append("Playbook", [{"rule_id": "P1", "department": "writer", "rule": "Name the stakes in the first sentence.", "status": "active"},
                                     {"rule_id": "P2", "department": "packager", "rule": "Put a face on the thumbnail.", "status": "active"},
                                     {"rule_id": "P3", "department": "writer", "rule": "Cut every filler word.", "status": "active", "for": "short", "gap": 0.12},
                                     {"rule_id": "P4", "department": "writer", "rule": "End on the consequence.", "status": "active", "for": "short", "gap": 0.2},
                                     {"rule_id": "P5", "department": "director", "rule": "Hold the wide shot.", "status": "active"},
                                     {"rule_id": "P6", "department": "writer", "rule": "Trial rule.", "status": "trial"}])
    core.store().append("Research_Brief", [{"brief_id": "RB1", "brief_date": core.now_utc().strftime("%Y-%m-%d"), "kind": "candidate", "ref": "C1", "item": "What if your bath boiled",
                                            "detail": json.dumps({"need": "to feel the heat of an ordinary bath", "emotion": "dread"})}])
    t = SH._rules_and_brief({"premise": "What if your bath boiled over"})
    assert "Cut every filler word." in t and "End on the consequence." in t and "thumbnail" not in t and "Name the stakes" not in t and "wide shot" not in t, t
    assert "viewers want to feel the heat of an ordinary bath" in t and t.count("\n") == 2, t
    setting("SHORT_PLAYBOOK_RULES", "0"); setting("SHORT_BRIEF_LINES", "0"); assert SH._rules_and_brief({"premise": "x"}) == ""


def test_the_writers_prompt_carries_them():
    src = open(SH.__file__, encoding="utf-8").read()
    assert "base += _rules_and_brief(topic)" in src and "base += _small_offer()" in src
