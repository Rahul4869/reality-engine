"""24 Dec 2026, what 36 simulated days of stories showed: the pace spreads the films the MONEY pays (the last days of January were silent), and a film that is being made is no kept one (a false card)."""
import datetime as dt
import pytest
from whatifs import core, governor as G, owner_view as OV, push as PU, shorts2 as SH
from tests.test_job53_janfit import JAN, push, _shorts, _told      # noqa: F401 (a fixture)
from tests.test_stage1_pace import month, longest      # noqa: F401 (a fixture)

U = dt.timezone.utc

def test_the_pace_spreads_the_films_the_money_pays(month, monkeypatch):
    made = lambda: len([r for r in core.store().rows("Specials") if r.get("made")])
    monkeypatch.setattr(G, "motion_share", lambda now=None, count=None: {"pays": max(1, 14 - made())})
    ts = month(dt.datetime(2027, 1, 1, 0, tzinfo=U), 23); assert 13 <= len(ts) <= 15 and longest(ts) <= 24 * 3 and ts[-1].day >= 28

@pytest.mark.parametrize("sh", [None, {"pays": 0}])
def test_without_a_reading_of_the_money_the_count_alone_decides(month, monkeypatch, sh):
    monkeypatch.setattr(G, "motion_share", lambda now=None, count=None: sh)      # 0 = the money door itself refuses: the pace adds no wait of its own
    ts = month(dt.datetime(2027, 1, 1, 0, tzinfo=U), 23); assert len(ts) >= 22

def _row(i, t, status, **k): core.store().append("Specials", [dict({"id": f"SH{i}", "kind": "short", "ts": core.iso(t), "status": status, "slate": f"story:x{i}", "format": "D"}, **k)])

def test_a_film_that_is_being_made_is_no_kept_one(setting):
    for k, v in (("STORY_ON", "TRUE"), ("REPAIR_LOOP_ON", "TRUE"), ("SHORT_STOP_AFTER", "3"), ("RESUMED_AT", "")): setting(k, v)
    now = dt.datetime(2027, 1, 14, 12, tzinfo=U); H = lambda n: dt.timedelta(hours=n)
    _row(1, now - H(60), "FAILED (a)"); _row(2, now - H(30), "FAILED (b)"); _row(3, now - dt.timedelta(minutes=30), SH.MAKING)
    assert "in a row" not in SH.cadence(now)[1] and not [r for r in core.store().rows("Owner_Actions") if r.get("kind") == SH.BREAKER]
    assert "3 Shorts in a row" in SH.cadence(now + H(3))[1]      # cut off by its job's time limit: that is a crash and counts

def test_the_brief_names_a_short_by_its_title():
    core.store().append("Specials", [{"id": "SH202612260604", "kind": "short", "ts": "2026-12-26T06:04:00Z", "status": "POSTED", "title": "What If You Could Stop Time?", "yt_id": "abc"}])
    core.store().append("Analytics", [{"episode_id": "SH202612260604", "yt_id": "abc", "views": 118, "pulled": "2026-12-28"}])
    assert [v["title"] for v in OV.numbers()["videos"]] == ["What If You Could Stop Time?"]

def test_januarys_count_is_judged_by_what_a_story_records(push, setting, monkeypatch):
    """A story's one step for its pictures and clips is 'stills' (storypics looks at both); the step 'clips' is never written, so 27 could never be earned and he was told "clips 0"."""
    setting("STORY_ON", "TRUE"); monkeypatch.setattr(G, "motion_share", lambda now=None, count=None: {"clips": 99}); _shorts("111111", ""); assert PU.terms(JAN, 3, 12)[1] == 27
    said = _told()[0]["text"]; assert "clips" not in said and "100%" in said

def test_too_few_stories_are_said_without_the_clips(push, setting):
    setting("STORY_ON", "TRUE"); _shorts("111", ""); assert PU.terms(JAN, 3, 12)[1] == 23 and "clips" not in _told()[0]["text"] and "pictures 3" in _told()[0]["text"]
