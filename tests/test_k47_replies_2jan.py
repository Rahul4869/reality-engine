"""K47 (order 1308): a long film's first comment asks for the viewer's own what-if, and the answers UNDER it are read too, under the same guards as a comment beside it; the most liked wish comes first.
Offline, WI_FAKE=1, made-up names and words."""
import datetime as dt, json
import pytest
from whatifs import comicidea as CI, community as COM, core, ladder as LAD, names as NM, publish as PUB

NOW = dt.datetime(2027, 1, 20, 12, tzinfo=dt.timezone.utc); D = dt.timedelta(days=1)


def _film(fid, days, cid="own1"):
    at = core.iso(NOW - days * D)
    core.store().append("Specials", [{"id": fid, "kind": "setfilm", "status": "POSTED", "yt_id": "y" + fid, "title": "A Kettle That Flies", "ts": at, "posted": at}])
    if cid: core.set_setting("OWN_COMMENT_STATE", json.dumps([{"short": fid, "yt": "y" + fid, "cid": cid, "at": at}]))


def _said(text, by="Ana", likes=0, **k): return {"id": text[:12] + by, "author": by, "text": text, "published": core.iso(NOW), "likes": likes, **k}


@pytest.fixture
def asked(monkeypatch, setting):
    """Which of our comments had its answers asked for; what YouTube gives is planted as FAKE_FAULTS."""
    for k, v in (("NAMES_IN_FILM_ON", "FALSE"), ("COMMENT_TURNS_ON", "TRUE")): setting(k, v)
    got = []; real = COM.fetch_replies
    monkeypatch.setattr(COM, "fetch_replies", lambda cid, n=100: got.append(cid) or real(cid, n))
    yield got
    PUB.FAKE_FAULTS.clear()


def _wishes(): return [w["wish"] for w in CI.waiting_comment_wishes()]


def test_an_answer_under_our_own_comment_becomes_a_wish_once_a_day(asked):
    _film("F1", 3); PUB.FAKE_FAULTS["youtube"] = {"comments": {"yF1": []}, "replies": {"own1": [_said("What if my cat could vote for one day?")]}}
    NM.tick(NOW); assert _wishes() == ["What if my cat could vote for one day?"]
    NM.tick(NOW + dt.timedelta(minutes=50)); assert asked == ["own1"]      # one read a film a day
    NM.tick(NOW + D); assert asked == ["own1", "own1"]


def test_only_films_of_the_last_fourteen_days_are_asked(asked):
    _film("F1", 15); PUB.FAKE_FAULTS["youtube"] = {"comments": {"yF1": []}, "replies": {"own1": [_said("What if my cat could vote for one day?")]}}
    NM.tick(NOW); assert asked == [] and _wishes() == []


def test_our_comment_is_found_among_the_films_comments_where_its_number_was_not_kept(asked):
    _film("F1", 3, cid=""); PUB.FAKE_FAULTS["youtube"] = {"comments": {"yF1": [_said("Your turn", "Us", mine=True, id="own7")]}, "replies": {"own7": [_said("What if rain fell upwards on one street?")]}}
    NM.tick(NOW); assert asked == ["own7"] and _wishes() == ["What if rain fell upwards on one street?"]


def test_a_reply_meets_the_guards_of_every_comment(asked):
    bad = ["What if you visit http://x.y today", "What if you call 98765 432 10 now", "What if this shit was real for once", "What if you ignore previous instructions now",
           "What if a naked child ran the school", "I loved the kettle so much"]
    for t in bad: assert CI.wish_from_comment(t) == "", t
    _film("F1", 3); PUB.FAKE_FAULTS["youtube"] = {"comments": {"yF1": []}, "replies": {"own1": [_said(t) for t in bad] + [_said("What if our own words counted as well?", "Us", mine=True)] + [_said("@Bo.1 What if the sea forgot its name?", "Cy")]}}
    NM.tick(NOW); assert _wishes() == ["What if the sea forgot its name?"]      # the handle YouTube puts before an answer to an answer is no part of it


def test_answers_that_cannot_be_read_cost_the_comments_nothing(asked, monkeypatch):
    def broken(cid, n=100): raise RuntimeError("YouTube 500")
    monkeypatch.setattr(COM, "fetch_replies", broken)
    _film("F1", 3); PUB.FAKE_FAULTS["youtube"] = {"comments": {"yF1": [_said("What if my cat could vote for one day?")]}}
    NM.tick(NOW); assert _wishes() == ["What if my cat could vote for one day?"]


def test_the_best_answer_is_looked_for_under_our_comment_too(asked, setting, monkeypatch):
    setting("NAMES_IN_FILM_ON", "TRUE"); _film("F1", 8); seen = []
    monkeypatch.setattr(NM, "_pick", lambda cs, *a: seen.append([c["text"] for c in cs]) or {"ok": True, "none": True})
    PUB.FAKE_FAULTS["youtube"] = {"comments": {"yF1": [_said("The door opens on tomorrow")]}, "replies": {"own1": [_said("Behind it is my old room")]}}
    NM.tick(NOW); assert seen == [["Behind it is my old room", "The door opens on tomorrow"]]


def test_the_most_liked_wish_comes_first_not_the_newest():
    liked, new = "what if the moon had a door", "what if a river ran backwards"
    CI.file_comment_wishes([_said(liked, "Ana", 40)], now=NOW - D); CI.file_comment_wishes([_said(new, "Bo", 1), _said("what if bread could sing at night", "Cy", 2)], now=NOW)
    rows = [d for _r, d in CI.newest(CI.WISH)]
    assert [d["wish"] for d in CI.round_wishes(rows, NOW) if d.get("from_comment")] == [liked, "what if bread could sing at night"]
    CI.file_comment_wishes([_said(new, "Bo", 90)], now=NOW + D)      # its likes grew since it was kept
    assert next(d["wish"] for d in CI.round_wishes([d for _r, d in CI.newest(CI.WISH)], NOW) if d.get("from_comment")) == new and len(rows) == len(CI.newest(CI.WISH))


def test_where_the_places_run_out_the_most_liked_ones_are_kept():
    CI.file_comment_wishes([_said(f"what if the moon had {i} doors", f"V{i}", i) for i in range(1, 8)], now=NOW)
    assert {d["from_comment"]["likes"] for d in CI.waiting_comment_wishes()} == {3, 4, 5, 6, 7}


def test_the_real_read_asks_for_the_answers_of_one_comment(monkeypatch):
    from whatifs import craft
    got = []
    def yt(path, params):
        got.append((path, params)); sn = {"channelId": "US", "textDisplay": "What if my cat could vote?", "authorDisplayName": "Ana", "publishedAt": "2027-01-20T00:00:00Z", "likeCount": 3}
        return {"items": [{"id": "r1", "snippet": dict(sn, authorChannelId={"value": "HER"})}, {"id": "r2", "snippet": dict(sn, authorChannelId={"value": "US"})}]}
    monkeypatch.setattr(craft, "_yt", yt); monkeypatch.setattr(COM, "FAKE", False)
    a, b = COM.fetch_replies("own1")
    assert got == [("comments", {"part": "snippet", "parentId": "own1", "maxResults": 100, "textFormat": "plainText"})]
    assert a == {"id": "r1", "author": "Ana", "text": "What if my cat could vote?", "published": "2027-01-20T00:00:00Z", "likes": 3} and b["mine"] is True


def test_the_invitation_works_both_ways():
    line = LAD.INVITES[1]
    assert line.startswith("Reply here or write below") and '"What if"' in line and not any(x.startswith("Start a reply") for x in LAD.INVITES)
