"""Build list row 34 (24 Dec 2026): the writer reads which of our films made people subscribe, not only which were watched."""
from whatifs import core, storyshort as ST
from tests.test_story_write import raw, shorts      # noqa: F401

def _film(views, subs):
    st = ST.read(raw()); ST.keep(st, "SH1"); shorts(id="SH1", yt_id="yt1", title=st["title"]); core.store().append("Analytics", [{"episode_id": "SH1", "yt_id": "yt1", "views": views, "subs": subs, "pulled": "2026-12-28"}])

def test_the_writer_reads_the_new_subscribers_per_1000_views():
    _film(4000, 14); assert "3.5 new subscribers per 1,000 views" in ST.came_back()

def test_a_few_views_say_nothing_about_subscribers():
    _film(300, 2); assert "subscribers" not in ST.came_back()

def test_an_unread_count_is_left_out():
    _film(4000, ""); assert "subscribers" not in ST.came_back()

def test_the_writer_is_told_how_long_a_title_may_be():
    assert "in 45 letters where it can" in ST.FORM
