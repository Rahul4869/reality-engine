"""ONE NEW TITLE FOR A STORY SHORT NOBODY WAS SHOWN (FOLLOW1 row 7, 23 Dec 2026), ships OFF: once in its life, from the lines the story already has; a film with any feed views is never touched. Fake mode, no keys."""
import copy, datetime as dt, json, os
import pytest
from whatifs import core, models as M, publish as PUB, storycold as COLD, storyshort as ST

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "data", "story")
RAW = json.load(open(os.path.join(HERE, "fake.json"), encoding="ascii"))["story"]
NOW = dt.datetime(2027, 1, 20, 6, 0, tzinfo=dt.timezone.utc)

@pytest.fixture
def yt(setting, monkeypatch):
    setting("STORY_NEW_TITLE_ON", "TRUE"); setting("PAUSED", "FALSE"); w = type("Y", (), {})(); w.sent = []; w.ok = True; w.views = 7
    monkeypatch.setattr(PUB, "yt_set_title", lambda v, t: w.sent.append((v, t)) or w.ok); monkeypatch.setattr(PUB, "yt_views", lambda v: w.views); monkeypatch.setattr(PUB, "yt_read", lambda v: {"title": w.sent[-1][1] if w.ok else RAW["title"]})
    monkeypatch.setattr(M, "ask", lambda *a, **k: (_ for _ in ()).throw(AssertionError("a paid call"))); return w

def film(sid="SH1", feed=None, total=7, hours=72, **st):
    core.store().append("Specials", [{"id": sid, "kind": "short", "slate": "story:x", "title": RAW["title"], "status": "POSTED"}]); ST.keep(dict(ST.read(copy.deepcopy(RAW)), **st), sid)
    core.store().append("Lifetime", [{"yt_id": "yt" + sid, "video_key": sid, "kind": "short", "published": core.iso(NOW - dt.timedelta(hours=hours)), "covered": 3, "days": "[]", "sources": json.dumps({} if feed is None else {"SHORTS": [[0, feed, 0]]}), "marks": json.dumps({"2": [2.1, total]})}])

def test_it_ships_on_and_its_cell_stops_it(yt, setting):
    film(); assert core.DEFAULTS["STORY_NEW_TITLE_ON"][0] == "TRUE"; setting("STORY_NEW_TITLE_ON", "FALSE"); assert COLD.new_title(NOW) == "" and yt.sent == []

def test_a_film_nobody_was_shown_gets_one_other_title_of_its_own_and_both_are_written_down(yt):
    film(); t = COLD.new_title(NOW); assert t and yt.sent == [("ytSH1", t)] and t != RAW["title"] and ST.says(RAW["topic_words"], t) and len(t) <= 60 and t in [o["say"].rstrip(".") for o in RAW["openings"]] + [RAW["own_question"]]
    kept = json.loads(core.S("STORY_NEW_TITLES"))["SH1"]; assert (kept["was"], kept["sent"], kept["stands"]) == (RAW["title"], t, t) and core.store().rows("Specials")[0]["title"] == t
    assert COLD.new_title(NOW + dt.timedelta(days=5)) == "" and len(yt.sent) == 1

@pytest.mark.parametrize("k", [dict(feed=100), dict(feed=300, total=320), dict(total=400), dict(hours=47)])
def test_a_film_with_feed_views_or_views_or_a_young_one_is_never_touched(yt, k): film(**k); assert COLD.new_title(NOW) == "" and yt.sent == []

@pytest.mark.parametrize("views", [20, None])
def test_the_public_count_is_asked_once_more_before_it_is_touched(yt, views): film(); yt.views = views; assert COLD.new_title(NOW) == "" and yt.sent == [] and "SH1" not in core.S("STORY_NEW_TITLES")

def test_a_story_without_another_line_keeps_its_title_and_no_call_is_paid(yt): film(openings=[], own_question=""); assert COLD.new_title(NOW) == "" and yt.sent == []

def test_a_ready_written_story_has_its_own_question(yt): film(openings=[]); assert COLD.new_title(NOW) == RAW["own_question"]

def test_what_youtube_did_not_take_is_written_down_and_not_tried_again(yt):
    film(); yt.ok = False; assert COLD.new_title(NOW) == "" and len(yt.sent) == 1; kept = json.loads(core.S("STORY_NEW_TITLES"))["SH1"]; assert kept["stands"] == RAW["title"] != kept["sent"] and core.store().rows("Specials")[0]["title"] == RAW["title"]; assert COLD.new_title(NOW) == "" and len(yt.sent) == 1

def test_a_job_that_dies_on_the_way_never_does_it_twice(yt, monkeypatch):
    class Cut(BaseException): pass
    film(); monkeypatch.setattr(PUB, "yt_set_title", lambda v, t: yt.sent.append((v, t)) or (_ for _ in ()).throw(Cut()))
    with pytest.raises(Cut): COLD.new_title(NOW)
    assert COLD.new_title(NOW) == "" and len(yt.sent) == 1

def test_one_a_tick_never_in_a_pause_and_the_tick_asks_it(yt, setting):
    film("SH1"); film("SH2"); setting("PAUSED", "TRUE"); assert COLD.new_title(NOW) == ""; setting("PAUSED", "FALSE"); assert COLD.new_title(NOW) and len(yt.sent) == 1 and COLD.new_title(NOW) and len(yt.sent) == 2
    assert "COLDS.new_title()" in open("whatifs/manage.py", encoding="utf-8").read()
