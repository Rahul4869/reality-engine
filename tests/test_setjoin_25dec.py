"""Board L64 (25 Dec 2026): four mends of the long film's money, words and switch, made while Duet's job 61 is joined."""
import datetime as dt, json, os
import pytest
from whatifs import core, governor as G, joinfilm as JF, setfilm as SF, setplan as SPL, shorts2 as SH, storyshort as ST, unwatched as UNW

DAY = dt.datetime(2027, 1, 10, 12, tzinfo=dt.timezone.utc)

@pytest.fixture
def sets(setting, monkeypatch):
    for k, v in (("SET_ON", "TRUE"), ("STORY_ON", "TRUE"), ("PAUSED", "FALSE"), ("SET_FILMS_MONTH", "2")): setting(k, v)
    monkeypatch.setattr(G, "max_long_videos", lambda *a, **k: 2); monkeypatch.setattr(SPL, "may_plan", lambda now: True); return setting

def test_what_is_kept_for_a_long_film_is_the_sets_price_and_not_the_old_long_videos(sets, monkeypatch):
    sets("SET_COST_MAX_INR", "976"); monkeypatch.setattr(G, "full_episode_inr", lambda *a, **k: 5000.0); monkeypatch.setattr(G, "long_kept", lambda *a, **k: 1); assert G.long_price() == G.long_price(True) == 976
    monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 2000.0); sets("SHORTS_GUARD_ON", "FALSE")
    assert G._production_kept(1000)[0] and not G._production_kept(1100)[0] and SH._budget_ok(1000, DAY)[0] and not SH._budget_ok(1100, DAY)[0]
    assert G.split(DAY)["need_long_inr"] == G.split(DAY)["long_inr"] == G.month_fit(1, 0, now=DAY)["long_inr"] == G.headroom()["need_inr"] == 976
    from whatifs import replan as RP; assert RP.free_inr(DAY) == 2000 - 976 - core.S("REPLAN_FLOOR_INR", float)

def test_without_the_story_road_the_old_price_and_its_margin_stand(sets, monkeypatch):
    sets("STORY_ON", "FALSE"); monkeypatch.setattr(G, "full_episode_inr", lambda *a, **k: 1000.0); assert G.long_price() == 1000 and G.long_price(True) == 1000 * core.S("BUDGET_SAFETY_MARGIN", float)

def test_what_it_asks_of_the_google_credit_is_its_own_pictures(sets):
    from whatifs import looks as LK, storyrun as STR
    assert G.google_parts()[1] == pytest.approx(SPL.RECIPE[0] * (1 + STR.AGAIN) * LK.plan_usd() * core.S("USD_INR", float))

def test_nothing_is_kept_in_the_months_last_days(sets):
    sets("LONG_RELEASE_DAYS", "5"); assert G.long_kept(DAY) == 2 and G.long_kept(dt.datetime(2027, 1, 26, 12, tzinfo=dt.timezone.utc)) == 2 and G.long_kept(dt.datetime(2027, 1, 27, 12, tzinfo=dt.timezone.utc)) == 0

def test_nothing_is_kept_while_no_set_can_be_planned_and_none_is_in_hand(sets, monkeypatch):
    monkeypatch.setattr(SPL, "may_plan", lambda now: False); assert G.long_kept(DAY) == 0
    with open(os.path.join(SPL.DOOR, "set-one.json"), encoding="utf-8") as f: SPL.keep(SPL.read(json.load(f)))
    assert G.long_kept(DAY) == 1      # the one in hand

def test_plain_words_of_a_story_are_no_words_of_the_old_show():
    assert SPL.old_show("What If You Feel Guilty?", "the judge of a cake", "a trial run", "no objection", "a lawsuit", "the accused cat", "my witness stand", "the basketball court") == []
    assert SPL.old_show("Reality " "on Trial", "the courtroom", "a courthouse", "the verdict", "our jury", "two jurors", "a gavel", "defendants", "the prosecutor", "a plaintiff", "case files", "case closed", "overruled") == sorted(["reality " "on trial", "courtroom", "courthouse", "verdict", "jury", "jurors", "gavel", "defendants", "prosecutor", "plaintiff", "case files", "case closed", "overruled"])

@pytest.mark.parametrize("title, goes", [("What If Your Verdict Came True?", True), ("Reality " "on Trial: The Film", False)])
def test_only_the_old_shows_own_name_keeps_a_finished_film_at_home(sets, monkeypatch, title, goes):
    from whatifs import publicdoor as DOOR, release as REL, spinoff as SPO
    row = {"id": "SJ1", "kind": SF.KIND, "format": "joined", "title": title, "premise": "Twelve of our stories.", "status": DOOR.NO_VERDICT, "file": "drive:x"}; core.store().append("Specials", [row]); sent = []
    monkeypatch.setattr(REL, "master", lambda r: ("x.mp4", "")); monkeypatch.setattr(SPO, "_publish_long", lambda *a, **k: sent.append(a) or {"status": "POSTED", "yt_id": "v"}); r = SF.send(row)
    assert bool(sent) is goes and ("old show" in r["status"]) is not goes

def test_the_joined_film_has_its_own_switch_and_ships_off(sets, monkeypatch):
    assert core.DEFAULTS["JOINED_ON"][0] == "FALSE"; monkeypatch.setattr(JF, "finished", lambda: [{"id": f"SH{k}"} for k in range(JF.N)]); assert not JF.due(DAY)
    sets("JOINED_ON", "TRUE"); assert JF.due(DAY)

def test_a_long_film_of_our_cartoon_figures_is_answered_as_its_shorts_are(setting):
    from whatifs import release as REL
    setting("AI_LABEL_DEFAULT", "TRUE"); assert REL.ai_answer({"kind": SF.KIND}) is False and REL.ai_answer({"kind": "case"}) is True
