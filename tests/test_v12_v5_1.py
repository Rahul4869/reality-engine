"""v12 V5 step 1: the aspect map as data, and its check - every aspect of a release and of the channel is a row that can fail."""
import pytest
from whatifs import core, contract as CON, aspects as ASP
from whatifs.org import rnd as RND, registry as REG

# the show checks known at V5 (62 of the memo's TABLE A + evidence_first, V5 step 12, placed on row A16 by its own design + look_variety and short_variety of step 11, both on A24), as TABLE A of the memo places them (a later batch's new check is put on a row by its own design)
V5_SHOW_CHECKS = ("idea_evidence", "research", "brain_playbook", "no_retired", "titles", "thumbnails", "one_story", "cold_open", "hook_lab", "short_open",
                  "opening_footage", "opening_shown", "retention", "viewer_floor", "viewer_promise", "promise_paid", "viewer_plain", "viewer_probe", "short_plain",
                  "format_kept", "short_shape", "time_ladder", "emotion_beat", "send_and_awe", "grimm_prototype", "owners_cut", "self_review", "breakout_bar",
                  "viewer_breath", "joke_density", "impact_map", "designed_voices", "makers_line", "music_bed", "short_sound", "slop_guard", "visual_change",
                  "stock_share", "viewer_inside", "camera_path", "camera_shown", "animation", "real_motion", "no_frozen_frames", "living_characters", "aliveness",
                  "moving_share", "short_moving", "drawn_plan", "drawn_shown", "viewer_numbers", "exhibits", "evidence_first", "end_tease", "format_ending", "verdict_line",
                  "audience_asks", "chapters", "release_sheet", "topic_ladder", "originality", "short_kept", "verdict_style",
                  "look_variety", "short_variety")
BY_ROW = (4, 1, 2, 5, 2, 2, 3, 9, 3, 2, 2, 4, 2, 9, 0, 3, 4, 0, 2, 0, 1, 0, 0, 5)          # the count by row of 3.A (A16: + evidence_first of step 12; A24: 3 -> 5 with step 11's two)

@pytest.fixture(autouse=True)
def _map_on():
    core.set_setting("ASPECT_MAP_ON", "TRUE")

def _plant(monkeypatch, rows): monkeypatch.setattr(ASP, "ASPECTS", rows)
def _changed(aid, **kw): return [dict(a, **kw) if a["id"] == aid else a for a in ASP.ASPECTS]

def test_the_map_has_24_rows_each_with_an_owner_and_a_check_or_a_reason():
    assert len(ASP.ASPECTS) == 24 and [a["id"] for a in ASP.ASPECTS] == [f"A{i:02d}" for i in range(1, 25)] and ASP.issues() == []
    assert all(set(a) == {"id", "name", "owner", "measure", "checks", "advisory"} and isinstance(a["checks"], tuple) for a in ASP.ASPECTS)
    assert all(bool(a["checks"]) != bool(a["advisory"]) for a in ASP.ASPECTS)          # a check or a reason: never both, never neither
    assert [a["id"] for a in ASP.ASPECTS if not a["checks"]] == ["A15", "A18", "A20", "A22", "A23"]
    s, why = CON.p_aspect_map({}); assert s == CON.PASS and why.startswith("24 aspects, each with an owner and a check or a reason"), why

def test_a_row_without_an_owner_fails_the_check(monkeypatch):
    _plant(monkeypatch, _changed("A05", owner="D99"))
    s, why = CON.p_aspect_map({}); assert s == CON.FAIL and why.startswith("1 problem(s): ") and "aspect A05 (the first 30 seconds) has no owner department" in why, why

def test_a_row_with_neither_a_check_nor_a_reason_fails(monkeypatch):
    _plant(monkeypatch, _changed("A15", advisory="")); s, why = CON.p_aspect_map({})
    assert s == CON.FAIL and "aspect A15 (captions) has neither a check nor a reason" in why, why
    _plant(monkeypatch, _changed("A18", advisory="  too short a note  ")); s, why = CON.p_aspect_map({})          # 17 characters: not a reason
    assert s == CON.FAIL and "aspect A18 (length) has neither a check nor a reason" in why, why

def test_a_row_that_names_a_check_the_contract_does_not_have_fails(monkeypatch):
    _plant(monkeypatch, _changed("A02", checks=("titles", "no_such_check"))); s, why = CON.p_aspect_map({})
    assert s == CON.FAIL and "aspect A02 names check 'no_such_check', which the contract does not have" in why, why

def test_fewer_than_24_rows_fail(monkeypatch):
    rows = list(ASP.ASPECTS); _plant(monkeypatch, rows[:23]); s, why = CON.p_aspect_map({})
    assert s == CON.FAIL and "the aspect map has 23 rows: 24 distinct rows are the floor" in why, why
    _plant(monkeypatch, rows[:23] + [dict(rows[23], id="A23")]); s, why = CON.p_aspect_map({})          # 24 rows, 23 distinct
    assert s == CON.FAIL and "the aspect map has 24 rows: 24 distinct rows are the floor" in why, why

def test_a_check_on_two_rows_fails(monkeypatch):
    _plant(monkeypatch, _changed("A02", checks=("titles", "thumbnails"))); s, why = CON.p_aspect_map({})
    assert s == CON.FAIL and "check 'thumbnails' sits on 2 rows: one row each" in why, why

def test_every_show_check_known_at_v5_is_on_exactly_one_row():
    assert len(V5_SHOW_CHECKS) == len(set(V5_SHOW_CHECKS)) == 65 and ASP.placed() == set(V5_SHOW_CHECKS)
    assert tuple(len(a["checks"]) for a in ASP.ASPECTS) == BY_ROW and sum(BY_ROW) == 65          # each on exactly one row (MG-2 measured on the merged tree: 62 + J1 evidence_first + J2 look_variety, short_variety)
    show = {f[0] for f in CON.FEATURES} - set(RND.ORG_CHECKS); assert set(V5_SHOW_CHECKS) <= show
    assert ASP.unplaced() == tuple(f[0] for f in CON.FEATURES if f[0] in show - set(V5_SHOW_CHECKS))

def test_a_show_check_on_no_row_is_named_in_the_pass_words_and_fails_nothing(monkeypatch):
    _plant(monkeypatch, _changed("A02", checks=(), advisory="the title is planted off the map for this test"))
    assert "titles" in ASP.unplaced() and ASP.issues() == []
    s, why = CON.p_aspect_map({}); assert s == CON.PASS and "titles" in why.split("; on no row yet: ", 1)[-1].split(", "), why

def test_the_check_is_the_organisations_own():
    stage = {f[0]: f[1] for f in CON.FEATURES}; assert stage["aspect_map"] == "script"
    assert "aspect_map" in RND.ORG_CHECKS and "aspect_map" not in RND.metrics() and len(stage) - len(RND.ORG_CHECKS) == RND.SHOW_CHECKS
    assert REG.CHECK_OWNER["aspect_map"] == "D2" and REG.check_owner("aspect_map") == "D2" and "whatifs/aspects.py" in REG.DEPTS["D2"]["wraps"]
    assert REG.data_issues() == []

def test_the_switch_off_is_not_applicable(monkeypatch):
    core.set_setting("ASPECT_MAP_ON", "FALSE"); _plant(monkeypatch, _changed("A05", owner="D99"))
    assert CON.p_aspect_map({}) == (CON.NA, "the aspect map is switched off (ASPECT_MAP_ON)") and core.DEFAULTS["ASPECT_MAP_ON"][0] == "TRUE"
