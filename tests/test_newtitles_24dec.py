"""24 Dec 2026: the list of new titles never outgrows its cell (core.py cuts a cell at 49,000 characters; cut, it can no longer be read and no Short ever gets another title)."""
import datetime as dt
import json

from whatifs import core

def test_after_two_hundred_unshown_stories_a_new_title_is_still_given(setting, monkeypatch):
    """With 201 unshown stories (or a 49,000-char history), STORY_NEW_TITLES must stay valid JSON under core.py's 49,000-char cell cut."""
    import copy, os
    from whatifs import publish as PUB, storycold as COLD, storyshort as ST
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "data", "story")
    raw = json.load(open(os.path.join(here, "fake.json"), encoding="ascii"))["story"]
    now = dt.datetime(2027, 1, 20, 6, 0, tzinfo=dt.timezone.utc)
    setting("STORY_NEW_TITLE_ON", "TRUE")
    setting("PAUSED", "FALSE")
    # Seed 200 prior stories totaling ~49,000 chars of JSON (just under the cut).
    filler = "x" * 59
    prior = {f"SH{i:03d}": {"at": "2027-01-01T00:00:00Z", "was": filler, "sent": filler, "stands": filler} for i in range(199)}
    seed = json.dumps(prior, separators=(",", ":"))
    assert 48850 < len(seed) <= 49000
    setting("STORY_NEW_TITLES", seed)
    assert json.loads(core.S("STORY_NEW_TITLES")) == prior
    # Add two unshown stories: #201 pushes the cell over 49,000 chars; #202 proves new_title still works after.
    sent = []
    monkeypatch.setattr(PUB, "yt_set_title", lambda v, t: sent.append((v, t)) or True)
    monkeypatch.setattr(PUB, "yt_views", lambda v: 7)
    monkeypatch.setattr(PUB, "yt_read", lambda v: {"title": sent[-1][1]})
    for sid in ("SH201", "SH202"):
        core.store().append("Specials", [{"id": sid, "kind": "short", "slate": "story:x", "title": raw["title"], "status": "POSTED"}])
        ST.keep(ST.read(copy.deepcopy(raw)), sid)
        core.store().append("Lifetime", [{
            "yt_id": "yt" + sid, "video_key": sid, "kind": "short",
            "published": core.iso(now - dt.timedelta(hours=72)), "covered": 3,
            "days": "[]", "sources": "{}", "marks": json.dumps({"2": [2.1, 7]}),
        }])
    t1 = COLD.new_title(now)
    assert t1 and sent == [("ytSH201", t1)]
    raw_cell = core.S("STORY_NEW_TITLES")
    assert len(raw_cell) <= 49000
    parsed = json.loads(raw_cell)
    assert parsed["SH201"]["sent"] == t1
    assert "SH000" in parsed
    t2 = COLD.new_title(now)
    assert t2 and sent == [("ytSH201", t1), ("ytSH202", t2)]
