"""UPDATE 1 U18 (13 Dec 2026): 10 of 13 of the biggest AI-made channels put a comment of their own under each video - a question to the viewer, and a
"full story" link when a long video of that story exists. The sign-in already holds youtube.force-ssl (commentThreads.insert): each Short public
under 48 hours gets ONE comment of the channel, by rule, never twice, never while paused; pinning stays his optional tap."""
import datetime as dt
import json

from whatifs import core, ladder as LAD, publish as PUB

NOW = dt.datetime(2026, 12, 20, 6, 0, tzinfo=dt.timezone.utc)


def plant(monkeypatch, setting, *rows):
    setting("SHORT_OWN_COMMENT_ON", "TRUE"); setting("PAUSED", "FALSE")
    core.store().append("Ladder", [dict({"state": "POSTED", "by": "D14"}, **r) for r in rows]); posted = []
    monkeypatch.setattr(PUB, "yt_comment", lambda vid, text: posted.append((vid, text)) or "CID" + vid)
    return posted


def test_the_scope_it_needs_is_one_the_sign_in_already_asks_for():
    assert "https://www.googleapis.com/auth/youtube.force-ssl" in core.GOOGLE_SCOPES
    assert core.DEFAULTS["SHORT_OWN_COMMENT_ON"][0] == "TRUE" and core.DEFAULTS["OWN_COMMENT_STATE"][0] == "[]"


def test_a_new_short_gets_one_plain_question_from_its_own_premise_and_never_twice(monkeypatch, setting):
    posted = plant(monkeypatch, setting, {"id": "S1", "premise": "What if your bath water boiled while you were in it?", "title": "Your bath is boiling", "yt_id": "Y1",
                                          "posted": core.iso(NOW - dt.timedelta(hours=3))})
    assert LAD.own_comment(NOW) == 1 and posted == [("Y1", "If your bath water boiled while you were in it, what would you do first?")]
    st = json.loads(core.S("OWN_COMMENT_STATE")); assert st[0]["short"] == "S1" and st[0]["cid"] == "CIDY1" and st[0]["link"] == ""
    assert LAD.own_comment(NOW + dt.timedelta(hours=2)) == 0 and len(posted) == 1                        # never twice
    for w in ("like", "subscribe", "share", "follow"): assert w not in posted[0][1].lower()


def test_the_full_story_link_only_when_its_long_video_is_live(monkeypatch, setting):
    core.store().append("Episodes", [{"episode_id": "EPL", "yt_id": "LONG1", "status": "LIVE", "title": "The Day Earth Stood Still"}, {"episode_id": "EPS", "yt_id": "LONG2", "status": "SCHEDULED"}])
    posted = plant(monkeypatch, setting, {"id": "S2", "premise": "What if Earth stopped spinning", "yt_id": "Y2", "episode_id": "EPL", "posted": core.iso(NOW - dt.timedelta(hours=1))},
                   {"id": "S3", "premise": "What if the Moon vanished", "yt_id": "Y3", "episode_id": "EPS", "posted": core.iso(NOW - dt.timedelta(hours=1))})
    assert LAD.own_comment(NOW) == 2
    got = dict(posted)
    assert got["Y2"] == "If Earth stopped spinning, what would you do first?" + chr(10) * 2 + "Full film on this channel: The Day Earth Stood Still"      # 1 Jan 2027: an address is dead under a Short
    assert got["Y3"] == "If the Moon vanished, what would you do first?"                                 # its long video is not public yet: no link


def test_nothing_while_paused_switched_off_too_old_or_refused(monkeypatch, setting):
    posted = plant(monkeypatch, setting, {"id": "S4", "premise": "What if snow were hot", "yt_id": "Y4", "posted": core.iso(NOW - dt.timedelta(hours=50))},
                   {"id": "S5", "premise": "What if ice sank", "yt_id": "Y5", "posted": core.iso(NOW - dt.timedelta(hours=5))}, {"id": "S6", "premise": "What if rain fell up", "posted": ""})
    setting("PAUSED", "TRUE"); assert LAD.own_comment(NOW) == 0
    setting("PAUSED", "FALSE"); setting("SHORT_OWN_COMMENT_ON", "FALSE"); assert LAD.own_comment(NOW) == 0 and posted == []
    setting("SHORT_OWN_COMMENT_ON", "TRUE"); monkeypatch.setattr(PUB, "yt_comment", lambda vid, text: None)
    assert LAD.own_comment(NOW) == 0 and LAD.own_done() == set()                                          # refused: no comment recorded, tried again at the next pass (THE ONE PR R11: the try is counted)
    monkeypatch.setattr(PUB, "yt_comment", lambda vid, text: posted.append((vid, text)) or "C" + vid)
    assert LAD.own_comment(NOW) == 1 and [v for v, _t in posted] == ["Y5"]                                # S4 public 50 hours ago, S6 never public


def test_one_channel_comment_a_short_the_ladder_ask_skips_a_short_that_has_its_question(monkeypatch, setting):
    plant(monkeypatch, setting, {"id": "S7", "premise": "What if snow were hot", "yt_id": "Y7", "posted": core.iso(NOW - dt.timedelta(hours=2))})
    LAD.own_comment(NOW); assert LAD.own_done() == {"S7"}
    src = open(LAD.__file__, encoding="utf-8").read()
    assert '{a.get("short") for a in asks} | own_done()' in src                                          # first_comment's done set holds the Shorts with their own question
    assert "pin the channel's question under it" in src                                                   # the breakout card names his optional pin


def test_the_tick_runs_it_before_the_ladder_ask():
    src = open("whatifs/manage.py", encoding="utf-8").read()
    assert src.index("LADO.own_comment()") < src.index("LADC.first_comment()")
