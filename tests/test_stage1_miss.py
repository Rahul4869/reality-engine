"""STAGE 1 (24 Dec 2026): what 36 simulated days with the backup clock showed: the morning brief still named the next long video and the next Short of the old road. A first picture nobody understood stood the road still for eight days; since
RULES_CHECK_FILMS, row 21, it holds no film at all: the better of the two openings goes on (tests/test_stage1_frame0.py). Offline."""
import copy, datetime as dt
import pytest
from whatifs import core, dash as DS, owner_view as OV, shorts2 as SH, storyrun as STR, storyshort as ST
from whatifs.org import strategy as STRAT
from whatifs.storyshort import cast, first_list      # as they ship: tests/conftest.py gives the older tests the older stories

NOW = dt.datetime(2026, 12, 29, 12, 30, tzinfo=dt.timezone.utc); H = lambda n: dt.timedelta(hours=n)

@pytest.fixture(autouse=True)
def road(monkeypatch, setting):
    from whatifs.org import repairs as RP
    monkeypatch.setattr(ST, "cast", cast); monkeypatch.setattr(ST, "first_list", first_list); monkeypatch.setattr(RP, "on", lambda *a: True)
    for k, v in (("SPLIT_ON", "FALSE"), ("MAKEUP_ON", "FALSE"), ("PUSH_ON", "FALSE"), ("RESUMED_AT", ""), ("SHORTS_PER_WEEK", "7"), ("SHORTS_PER_MONTH", "30"), ("SHORT_STOP_AFTER", "3"), ("SHORT_STOP_WAIT_H", "72"), ("STORY_ON", "TRUE"), ("DASH_TIDY_ON", "TRUE")): setting(k, v)

def ids(): return [s["id"] for s in first_list()]
def row(sid, story, why, ago, status=None):
    core.store().append("Specials", [{"id": sid, "kind": "short", "ts": core.iso(NOW - H(ago)), "status": status or f"HELD (held: {why})", "slate": ST.MARK + story}])
    core.store().append(ST.TAB, [{"ts": core.iso(NOW - H(ago)), "kind": "story", "id": story, "short_id": sid, "json": "{}"}])
def told(): return [r["text"] for r in core.store().rows("Owner_Actions")]


def test_two_failed_films_still_pass_a_story_over():
    a, b = ids()[:2]; row("SHF", a, "a fault stays", 40); row("SHG", a, "a fault stays", 30); assert ST.first(NOW)["id"] == b


def test_the_line_of_a_stopped_film_does_not_say_that_nothing_more_is_spent():
    row("SHF", ids()[0], "a fault stays in the picture of shot 3", 1); STR._told("SHF", "a fault stays in the picture of shot 3", False); t = told()[-1]; assert "nothing more is spent" not in t and "owed" in t


def test_the_brief_names_the_next_story_and_nothing_of_the_old_road(setting):
    core.store().append("Premise_Bench", [{"id": "B1", "premise": "Your Playground Grew Teeth", "headline": "Your Playground Grew Teeth", "status": "READY", "combined": 9.5, "src": "scout", "added": core.iso(NOW)}])
    title = first_list()[0]["title"]; v = OV.build(); text = "\n".join(OV.render(n, v) for n in ("today", "strategy", "recommendations", "experiments")); plan = "\n".join(DS._plain_plan(NOW))
    for t in (text, plan): assert title in t and not any(w in t for w in ("Playground", "Next slot", "long video", "Next case", "viewers picked")), t
    assert "Premise_Bench" not in text and OV.today(NOW).get("next_slot") is None and DS._plan(True, NOW)["slots"] == []
    snap = DS.build_snapshot(); assert snap["engine"]["next_release"] is None and (snap["videos"]["next"]["title"], snap["videos"]["next"]["kind"], snap["videos"]["next"]["slot"]) == (title, "short", "")
    setting("STORY_ON", "FALSE"); assert "Next slot" in OV.render("today", OV.build())      # the old road as before


def test_the_brief_says_so_when_the_pipeline_writes_the_next_story_itself(monkeypatch):
    monkeypatch.setattr(ST, "first", lambda now=None: None); assert "a new story" in OV.render("recommendations", OV.build())


def test_no_number_of_long_videos_is_moved_while_they_rest(setting, monkeypatch):
    from whatifs import governor as G
    monkeypatch.setattr(G, "month_fit", lambda n, sh, now=None: {"fits": True, "free_inr": 100.0}); assert STRAT._slots_target(NOW) == {}; setting("STORY_ON", "FALSE"); assert STRAT._slots_target(NOW)["STANDARD_MAX_LONG_PER_MONTH"]["target"] >= 4
