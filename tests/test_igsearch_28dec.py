"""A Reel on Instagram leads to the long film by its name (28 Dec 2026): seo.texts, scenecut.found_by_name, the alternating line, release receipts and line_verdict. Offline, fake mode, a made-up film."""
import datetime as dt, json
import requests
import pytest
from whatifs import core, drift as DR, publicdoor as DOOR, publish as PUB, release as REL, scenecut as SC, seo as SEO

LID_OLD, LID_NEW = "IGLONGOLD00001", "IGLONGNEW00001"
TITLE_OLD, TITLE_NEW = "What if your kettle could fly?", "What if your dog could talk?"
VID_OLD, VID_NEW = "vidOLD123456", "vidNEW123456"


def _long(lid, vid, title, days_ago, status="POSTED"):
    at = core.now_utc()
    core.store().append("Specials", [{"ts": core.iso(at - dt.timedelta(days=days_ago)), "id": lid, "kind": "setfilm", "format": "comic", "title": title, "yt_id": vid, "status": status}])


def _scene(ep, lid, n, days_ago=1):
    at = core.now_utc()
    row = {"ts": core.iso(at - dt.timedelta(days=days_ago)), "id": ep, "kind": "short", "format": "D", "slate": f"story:{lid}.{n}",
           "turns": f"story_scene_of={lid};story_scene={n}", "title": "So who will pour the tea now?",
           "script": "You watch the kettle fly over the garden.\nThe cat pours the tea.", "made": core.iso(at - dt.timedelta(days=days_ago))}
    core.store().append("Specials", [row])
    return row


class _Resp:
    def __init__(self, items=None, code=200, data=None):
        self._d = data if data is not None else {"items": items or []}
        self.status_code = code
        self.text = str(self._d)

    def json(self):
        return self._d


def _mock_search(monkeypatch, fn):
    calls, spent = [], []

    def get(url, headers=None, params=None, timeout=None):
        calls.append({"url": url, "params": params or {}})
        return fn(params or {})

    monkeypatch.setattr(requests, "get", get)
    monkeypatch.setattr(PUB, "gheaders", lambda: {})
    monkeypatch.setattr(DR, "yt_allowed", lambda *a, **k: True)
    monkeypatch.setattr(DR, "yt_spend", lambda *a, **k: spent.append((a, k)))
    monkeypatch.setattr(DR, "yt_seen", lambda *a, **k: False)
    return calls, spent


def _found_cache(lid, vid, when=None):
    at = when or core.now_utc()
    core.store().append("Feature_Ledger", [{"ts": core.iso(at), "episode_id": lid, "stage": "ig_search", "feature": "ig_search", "status": "found", "evidence": vid, "promise": ""}])


def _line(cap):
    return [x for x in cap.splitlines() if x.startswith("Whole story on YouTube, search: ")]


# ------------------------------------------------------------------ the cell and the line
def test_the_cell_ships_true_with_one_plain_sentence_of_help():
    assert core.DEFAULTS["IG_SEARCH_LINE_ON"][0] == "TRUE"
    assert core.S("IG_SEARCH_LINE_ON", bool) is True
    help_ = core.DEFAULTS["IG_SEARCH_LINE_ON"][1]
    assert len([s for s in help_.split(".") if s.strip()]) == 1, help_


def test_the_line_stands_on_one_scene_in_two_and_nowhere_else_the_search_is_asked_by_name(monkeypatch):
    _long(LID_OLD, VID_OLD, TITLE_OLD, 10)
    _long(LID_NEW, VID_NEW, TITLE_NEW, 5)
    by_title = {TITLE_OLD[:-1]: VID_OLD, TITLE_NEW[:-1]: VID_NEW}
    calls, spent = _mock_search(monkeypatch, lambda p: _Resp([{"id": {"videoId": by_title[p["q"]]}}]))
    new1, new2 = _scene("SHNEW1", LID_NEW, 1, 2), _scene("SHNEW2", LID_NEW, 2, 1)
    old1, old2 = _scene("SHOLD1", LID_OLD, 1, 2), _scene("SHOLD2", LID_OLD, 2, 1)
    assert [str(r["id"]) for r in SC.films()] == [LID_NEW, LID_OLD]          # newest first: the new film is the first film
    got = {r["id"]: REL.texts(r) for r in (old1, old2, new1, new2)}
    want = {new1["id"]: f"Whole story on YouTube, search: {TITLE_NEW[:-1]}", old2["id"]: f"Whole story on YouTube, search: {TITLE_OLD[:-1]}"}
    for ep, tx in got.items():
        cap = tx["instagram"]["caption"]
        assert _line(cap) == ([want[ep]] if ep in want else []), (ep, cap)
        assert "youtu.be" not in cap and "http" not in cap
        assert "youtu.be" not in tx["youtube"]["description"] and "Full film on this channel: " in tx["youtube"]["description"] and "youtu.be" not in tx["facebook"]["description"]      # K65: no YouTube link on Facebook
    lines = got[new1["id"]]["instagram"]["caption"].splitlines()
    assert lines[0].startswith("You watch the kettle fly") and lines.index(want[new1["id"]]) < lines.index(new1["title"])   # after the hook's block, before the title
    assert [c["params"] for c in calls] == [{"part": "snippet", "q": TITLE_OLD[:-1], "type": "video", "maxResults": 5},
                                            {"part": "snippet", "q": TITLE_NEW[:-1], "type": "video", "maxResults": 5}]
    assert [s[0][:3] for s in spent] == [("search", None, "search")] * 2        # counted before the request, as every search is
    assert len(calls) == 2                                                      # the scenes without the turn never ask


def test_no_line_when_the_search_does_not_find_the_film(monkeypatch):
    _long(LID_NEW, VID_NEW, TITLE_NEW, 5)
    calls, _spent = _mock_search(monkeypatch, lambda p: _Resp([{"id": {"videoId": f"other{i}"}} for i in range(5)]))
    tx = REL.texts(_scene("SHNF1", LID_NEW, 1, 2))
    assert _line(tx["instagram"]["caption"]) == [] and len(calls) == 1
    assert SC.found_by_name(LID_NEW, core.now_utc()) is False and len(calls) == 1      # the answer stands for the day


def test_no_line_when_the_cell_is_off_no_scene_or_the_long_film_is_not_public(monkeypatch, setting):
    _long(LID_NEW, VID_NEW, TITLE_NEW, 5)
    calls, _spent = _mock_search(monkeypatch, lambda p: _Resp([{"id": {"videoId": VID_NEW}}]))
    _found_cache(LID_NEW, VID_NEW)
    assert _line(REL.texts(_scene("SHON1", LID_NEW, 1, 2))["instagram"]["caption"]) == [f"Whole story on YouTube, search: {TITLE_NEW[:-1]}"]   # on, while it is on
    setting("IG_SEARCH_LINE_ON", "FALSE")
    assert _line(REL.texts(_scene("SHOFF1", LID_NEW, 1, 2))["instagram"]["caption"]) == []
    setting("IG_SEARCH_LINE_ON", "TRUE")
    plain = {"id": "SHPLAIN", "kind": "short", "slate": "story:plain", "title": "A plain story title?", "script": "You wait at the window."}
    assert _line(REL.texts(plain)["instagram"]["caption"]) == []                  # a Short that is no scene of a long film
    _long("IGLONGPRIV01", "vidPRIV12345", "What if your train vanished?", 3, status="MADE")
    gone = _scene("SHPUB1", "IGLONGPRIV01", 1, 1)
    assert _line(REL.texts(gone)["instagram"]["caption"]) == []                   # while the long film is not public
    assert calls == []


# ------------------------------------------------------------------ found_by_name
def _one_long(monkeypatch, items, code=200, data=None):
    _long(LID_NEW, VID_NEW, TITLE_NEW, 5)
    return _mock_search(monkeypatch, lambda p: _Resp(items, code, data))


def test_found_by_name_is_true_only_among_the_first_five(monkeypatch):
    calls, _s = _one_long(monkeypatch, [{"id": {"videoId": x}} for x in ("a1", "a2", "a3", "a4", VID_NEW, VID_NEW)])
    at = core.now_utc()
    assert SC.found_by_name(LID_NEW, at) is True and len(calls) == 1          # sixth listing never reaches the reader: five
    rows = [r for r in core.store().rows("Feature_Ledger") if r.get("stage") == "ig_search"]
    assert [(r["episode_id"], r["status"], r["evidence"]) for r in rows] == [(LID_NEW, "found", VID_NEW)]


def test_found_by_name_sixth_or_absent_is_false_and_a_day_is_asked_once(monkeypatch):
    calls, _s = _one_long(monkeypatch, [{"id": {"videoId": x}} for x in ("b1", "b2", "b3", "b4", "b5", VID_NEW)])
    at = core.now_utc()
    assert SC.found_by_name(LID_NEW, at) is False
    assert SC.found_by_name(LID_NEW, at + dt.timedelta(hours=3)) is False and len(calls) == 1
    assert SC.found_by_name(LID_NEW, at + dt.timedelta(hours=25)) is False and len(calls) == 2


def test_found_by_name_no_allowance_an_error_and_no_answer_are_false_never_a_stop(monkeypatch):
    _long(LID_NEW, VID_NEW, TITLE_NEW, 5)
    calls, spent = _mock_search(monkeypatch, lambda p: _Resp([{"id": {"videoId": VID_NEW}}]))
    monkeypatch.setattr(DR, "yt_allowed", lambda *a, **k: False)
    at = core.now_utc()
    assert SC.found_by_name(LID_NEW, at) is False and calls == [] and spent == []
    monkeypatch.setattr(DR, "yt_allowed", lambda *a, **k: True)

    def boom(*a, **k):
        raise RuntimeError("the wire is down")

    monkeypatch.setattr(requests, "get", boom)
    assert SC.found_by_name(LID_NEW, at) is False
    assert SC.found_by_name(LID_NEW, at + dt.timedelta(hours=2)) is False       # an error is asked once a day too
    calls2, _s2 = _mock_search(monkeypatch, lambda p: _Resp(code=500, data={"error": {"code": 500}}))
    assert SC.found_by_name("IGLONGNONE00", at) is False and calls2 == []        # no film on record: nothing asked
    assert SC.found_by_name(LID_NEW, at + dt.timedelta(days=2)) is False and len(calls2) == 1


# ------------------------------------------------------------------ text_issues and the receipt
def test_text_issues_means_this_one_line_and_finds_everything_else():
    line = "Whole story on YouTube, search: What if you could live the full story again"
    assert REL.text_issues("instagram", f"You watch it.\n{line}\n\nSo who will pour the tea now?") == []
    assert any("ask" in x for x in REL.text_issues("instagram", f"{line}\nSubscribe now."))
    assert "a link" in REL.text_issues("instagram", "Whole story on YouTube, search: https://example.com/x")
    twice = "Whole story on YouTube, search: What if the full story were yours?"
    assert any("ask" in x for x in REL.text_issues("instagram", f"{twice}\n{twice}"))       # a second line is not excused
    ours = "He waits.\nFull story: https://youtu.be/vidLONG1234\n#whatif"
    assert REL.text_issues("youtube", ours) == []


def test_the_instagram_receipt_says_whether_the_caption_carried_the_line(monkeypatch, tmp_path):
    pg = tmp_path / "m.mp4"; pg.write_bytes(b"x")
    monkeypatch.setattr(PUB, "ig_reel", lambda *a, **k: "IGMID1")
    monkeypatch.setattr(PUB, "ig_reel_params", lambda *a, **k: {})
    monkeypatch.setattr(PUB, "trial_ok", lambda: False)
    monkeypatch.setattr(DOOR, "ask", lambda *a, **k: None)
    monkeypatch.setattr(DOOR, "record_sent", lambda *a, **k: None)
    line = "Whole story on YouTube, search: What if your kettle could fly"
    for ep, cap, carried in (("SHREC1", f"You watch it.\n{line}\n\nA title here.", REL.KEPT), ("SHREC2", "You watch it.\n\nA title here.", REL.SKIPPED)):
        row = {"id": ep, "kind": "short", "slate": f"story:{LID_NEW}.1", "turns": f"story_scene_of={LID_NEW};story_scene=1", "title": "A title here", "script": "You watch it."}
        monkeypatch.setattr(PUB, "ig_read", lambda mid, c=cap: {"caption": c, "product": "REELS", "ai": True, "cover": "x"})
        _mid, _sent, _got, rc = REL._instagram(row, str(pg), "digest", "", {"instagram": {"caption": cap}}, {}, core.now_utc())
        assert rc["caption"][0] == REL.KEPT, rc
        assert rc["ig_search_line"][0] == carried, rc


# ------------------------------------------------------------------ the verdict
def _vrows(with_views, without_views, with_days=10, without_days=10):
    return [{"line": True, "views": v, "age_days": with_days} for v in with_views] + [{"line": False, "views": v, "age_days": without_days} for v in without_views]


def test_line_verdict_stops_under_point_six_of_the_median_and_only_with_six_a_side_seven_days_old():
    assert SC.line_verdict(_vrows([40, 45, 50, 50, 55, 60], [100] * 6)) is True
    assert SC.line_verdict(_vrows([60] * 6, [100] * 6)) is False               # under 0.6, never at it
    assert SC.line_verdict(_vrows([1] * 5, [100] * 6)) is False                 # fewer than six with the line
    assert SC.line_verdict(_vrows([1] * 6, [100] * 5)) is False
    rows = _vrows([100] * 6, [100] * 6) + [{"line": True, "views": 1, "age_days": 3}] * 6
    assert SC.line_verdict(rows) is False                                       # three-day scenes are not old enough to count
    assert SC.line_verdict(_vrows([1] * 6, [100] * 6, with_days=3)) is False
    at = core.now_utc()
    dated = [{"line": True, "views": 10, "at": core.iso(at - dt.timedelta(days=8))}] * 6 + [{"line": False, "views": 100, "at": core.iso(at - dt.timedelta(days=8))}] * 6
    assert SC.line_verdict(dated, at) is True and SEO.line_verdict(dated, at) is True


def _ig_rec(ep, carried, views, days_ago):
    at = core.now_utc()
    rc = {"ig_search_line": [REL.KEPT, "the caption carries the search line"] if carried else [REL.SKIPPED, "no search line on this caption"]}
    core.store().append("Release_Sheet", [{"ts": core.iso(at - dt.timedelta(days=days_ago)), "id": ep, "platform": "instagram", "kind": "short", "native_id": "IG" + ep,
                                           "state": REL.DONE, "sha": "", "sent": "{}", "got": "{}", "receipts": json.dumps(rc), "tries": 1, "checked": "", "note": "",
                                           "plays": json.dumps({"now": views})}])
    _scene(ep, "IGLONGWATCH1", 1, 1)


def _seed_watch(with_views, without_views):
    for i, v in enumerate(with_views):
        _ig_rec(f"SHW{i}", True, v, 10)
    for i, v in enumerate(without_views):
        _ig_rec(f"SHX{i}", False, v, 10)


def test_the_verdict_stops_the_line_once_kept_on_the_ledger_no_card_and_no_search_after(monkeypatch):
    _seed_watch([40, 45, 50, 50, 55, 60], [100] * 6)
    at = core.now_utc()
    assert SC.ig_line_watch(at) is True
    kept = [r for r in core.store().rows("Feature_Ledger") if r.get("stage") == "ig_search_verdict"]
    assert [(r["status"]) for r in kept] == ["stop"] and core.store().rows("Owner_Actions") == []
    assert SC.ig_line_watch(at + dt.timedelta(days=1)) is True
    assert len([r for r in core.store().rows("Feature_Ledger") if r.get("stage") == "ig_search_verdict"]) == 1   # one line in the log, once
    _long("IGLONGWATCH1", VID_NEW, TITLE_NEW, 5)
    calls, _s = _mock_search(monkeypatch, lambda p: _Resp([{"id": {"videoId": VID_NEW}}]))
    row = next(r for r in core.store().rows("Specials") if r.get("id") == "SHW0")
    assert _line(REL.texts(row)["instagram"]["caption"]) == [] and calls == []


def test_the_verdict_is_read_once_a_week_at_most_when_it_stays(monkeypatch):
    _seed_watch([100] * 6, [100] * 6)
    at = core.now_utc()
    assert SC.ig_line_watch(at) is False
    assert SC.ig_line_watch(at + dt.timedelta(days=1)) is False
    assert len([r for r in core.store().rows("Feature_Ledger") if r.get("stage") == "ig_search_verdict"]) == 1
    assert SC.ig_line_watch(at + dt.timedelta(days=8)) is False
    assert [(r["status"]) for r in core.store().rows("Feature_Ledger") if r.get("stage") == "ig_search_verdict"] == ["stay", "stay"]
