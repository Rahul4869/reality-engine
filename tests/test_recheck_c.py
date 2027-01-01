"""RECHECK C (the second reading of K79): no two posts closer than the cells say, also the three ways round that the first reading left open. Fake mode."""
import datetime as dt

import pytest

from whatifs import comicfilm as CF, core, ladder as LAD, release as REL, scenecut as SC, storyshort as ST
from whatifs.manage import ET

NOW = dt.datetime(2027, 1, 5, 11, 0, tzinfo=dt.timezone.utc)      # 06:00 New York: the film's hour of today (about 10:00) is four hours away
H, MIN = dt.timedelta(hours=1), dt.timedelta(minutes=1)


@pytest.fixture(autouse=True)
def shipped(setting):      # the older tests' cells plant PUBLIC_GAP_H 0: these run on the shipped ones
    for k in ("PUBLIC_GAP_H", "LONG_SHORT_GAP_H", "SHORT_DAY_H", "SHORTS_DAY_MOST"): setting(k, core.DEFAULTS[k][0])


def hand_posted(sid, at): core.store().append(LAD.TAB, [{"id": sid, "yt_id": f"y{sid}", "state": "POSTED", "posted": core.iso(at)}])
def short(sid, **kw): core.store().append("Specials", [dict({"id": sid, "ts": core.iso(NOW), "kind": "short", "slate": f"{ST.MARK}x.{sid}", "turns": ""}, **kw)])


def hour(): return core.parse_iso(CF.publish_slot(NOW, but="SC9"))


def test_a_long_film_s_hour_keeps_its_distance_from_a_short_that_is_already_public():
    hand_posted("SH1", NOW - 10 * MIN)
    assert hour() - (NOW - 10 * MIN) >= int(core.DEFAULTS["LONG_SHORT_GAP_H"][0]) * H


def test_today_s_hour_stays_where_the_short_is_far_enough():
    free = hour(); assert free.astimezone(ET).date() == NOW.astimezone(ET).date()
    hand_posted("SH1", NOW - 3 * H)      # seven hours before it
    assert hour() == free


def film_going_up(at):
    core.store().append("Specials", [{"id": "SC1", "ts": core.iso(NOW), "kind": CF.KIND, "format": CF.FORMAT, "title": "t", "status": CF.SENDING, "yt_id": ""}])
    CF._try("SC1", {"sha": "x", **({"at": core.iso(at)} if at else {"private": True})}, NOW)


def test_a_short_keeps_its_distance_from_a_film_whose_upload_is_under_way():
    short("SH2"); film_going_up(NOW + 4 * H)
    assert REL._near("SH2", NOW) is True      # the film may be up already, its answer lost (publish_slot takes its hour as taken for the same reason)


def test_a_private_upload_and_an_hour_long_gone_hold_nothing():
    short("SH2"); film_going_up(None); assert REL._near("SH2", NOW) is False
    CF._try("SC1", {"at": core.iso(NOW - 7 * H)}, NOW); assert REL._near("SH2", NOW) is False


def instagram_only(sid, at):
    short(sid, turns=f"story_scene_of=SC1;story_scene=3;{SC.NO_YT}", status="POSTED")
    REL._save(sid, "instagram", at, state="POSTED", native_id="ig1", ts=core.iso(at))


def test_a_post_that_went_to_instagram_alone_keeps_the_next_short_its_hours_away():
    instagram_only("SH3", NOW - H); short("SH4")
    assert REL._same_day("SH4", NOW) is True      # SHORT_DAY_H 20; one post of the day is under SHORTS_DAY_MOST 3


def test_and_lets_it_go_once_the_hours_are_over():
    instagram_only("SH3", NOW - 21 * H); short("SH4")
    assert REL._same_day("SH4", NOW) is False


def test_a_short_kept_off_youtube_that_day_counts_as_a_post_too():
    short("SH5", status="POSTED"); REL._save("SH5", "youtube", NOW - H, state=REL.SKIPPED, note="not here"); REL._save("SH5", "instagram", NOW - H, state="POSTED", native_id="ig5", ts=core.iso(NOW - H))
    short("SH4"); assert REL._same_day("SH4", NOW) is True
