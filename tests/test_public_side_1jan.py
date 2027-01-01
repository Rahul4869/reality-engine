"""1 Jan 2027: what a stranger and a reviewer of our channel meet: joined films stay out of links, lists, comments and lessons; a film that runs and a film with a Part 2 keep their titles; Meta's times and YouTube's refusals are read. Offline; every film is made up."""
import datetime as dt, inspect, json
import pytest
from whatifs import besidehit as BH, breakout as BR, comicidea as CI, core, daytwo as DT, demand as DM, drift as DR, hourfilm as HF, ladder as LAD, longlearn as LL, manage as MG, meta_keys as MK, publish as PUB, seo as SEO, setplan as SPL
from tests.test_daytwo_27dec import NOW, _fake_media, _plant_film, _special

D, H = dt.timedelta(days=1), dt.timedelta(hours=1)


@pytest.fixture
def two(monkeypatch, setting):
    monkeypatch.setattr(DT, "_lawful", lambda t, words="": True)
    for k in ("DAY_TWO_ON", "CLICK_RULES_ON", "LONG_COLD_ON"): setting(k, "TRUE")
    return _fake_media(monkeypatch)


def joined(fid, at, films, fmt="hour", title="What If FULL STORY"):
    core.store().append("Specials", [{"id": fid, "kind": "setfilm", "format": fmt, "status": "POSTED", "yt_id": "yt_" + fid, "ts": core.iso(at), "title": title, "premise": "to keep every night awake", "sec": 3600,
                                      "line_map": json.dumps({"kind": "story", "films": films})}])


# ------------------------------------------------------------------ day two
def test_a_film_that_runs_is_left_alone_whatever_its_click_rate(two):
    _plant_film("RUN", NOW - 5 * D, reach_days=[(k, 90000, 0.024) for k in range(5)], life_days=[[k, 20000, 0, 9000, 0, 0] for k in range(5)], title_b="What If Another")
    assert DT.read(NOW - 3 * D) == [] and DT.read(NOW) == [] and two["titles"] == [] and two["thumbs"] == []


def test_a_film_that_does_not_run_still_gets_its_one_change(two):
    _plant_film("SLOW", NOW - 2 * D, reach_days=[(0, 4000, 0.01), (1, 4000, 0.01)], life_days=[[0, 90, 0, 40, 0, 0], [1, 80, 0, 40, 0, 0]])
    assert DT.read(NOW) == [("SLOW", "b")] and len(two["thumbs"]) == 1


@pytest.mark.parametrize("how", ["the paper of Part 2", "the idea of Part 2", "the idea by YouTube's id"])
def test_neither_part_of_a_story_in_two_parts_gets_another_title(two, how):
    for f in ("P1", "P2"): _plant_film(f, NOW - 2 * D, title=f"What If The Wind Stopped{', Part 2' if f == 'P2' else ''}", reach_days=[(0, 50, 0.05), (1, 40, 0.05)], title_b="What If Another")
    if how == "the paper of Part 2": SPL._row("comicfilm", "P2", NOW, short_id="made: P2", json=json.dumps({"id": "P2", "plan": {"goes_on": "P1"}}))
    else: SPL._row(LL.IDEA, "CI2", NOW, json=json.dumps({"title": "x", "goes_on": "P1" if "YouTube" not in how else "yt_P1"}))
    DT.read(NOW); assert "yt_P1" not in [v for v, _t in two["titles"]] and _special("P1")["title"] == "What If The Wind Stopped"
    if how == "the paper of Part 2": assert two["titles"] == [] and _special("P2")["title"].endswith("Part 2")


def test_in_a_pause_no_public_film_is_changed_by_the_nights_round():
    src = inspect.getsource(MG.learn); assert "if not paused(): DT2.read()" in src and "if not paused(): CKR.after_posting()" in src


# ------------------------------------------------------------------ a joined film among our films
@pytest.fixture
def pair():
    now = core.now_utc()
    for k, f in enumerate(("OLD", "NEW")): _plant_film(f, now - (9 - k) * D, title=f"What If {f}", life_days=[[0, 100, 0, 40, 0, 0]])
    joined("JOIN", now - 2 * H, ["OLD", "NEW"]); return now


def test_a_joined_film_is_never_the_next_film_of_another_nor_in_the_list_of_long_films(pair, monkeypatch, setting):
    setting("PAUSED", "FALSE"); assert [f["id"] for f in SEO.public_films(pair)] == ["OLD", "NEW"]
    put = []; monkeypatch.setattr(PUB, "yt_playlist", lambda v, *a: put.append(v) or True); monkeypatch.setattr(DR, "yt_allowed", lambda *a: True)
    for k in range(4): SEO.long_list(pair + k * H)
    assert sorted(put) == ["yt_NEW", "yt_OLD"]


def test_a_joined_film_gets_no_comment_that_sends_a_viewer_to_its_own_parts(pair, monkeypatch, setting):
    for k, v in (("PAUSED", "FALSE"), ("SHORT_OWN_COMMENT_ON", "TRUE"), ("NEXT_FILM_ON", "TRUE")): setting(k, v)
    said = []; monkeypatch.setattr(PUB, "yt_comment", lambda v, t: said.append((v, t)) or "c1"); _plant_film("THIS", pair - H, title="What If This")
    LAD.own_comment(pair); assert [v for v, _t in said] == ["yt_THIS"] and "yt_NEW" in said[0][1]
    row = _special("JOIN"); assert LAD._older_tail(row, pair, pair) == "" or "yt_THIS" in LAD._older_tail(row, pair, pair)
    assert "yt_OLD" not in LAD._older_tail(row, pair, pair) and "yt_NEW" not in LAD._older_tail(row, pair, pair)


def test_a_joined_film_teaches_the_next_story_nothing(pair, setting):
    core.store().append("Lifetime", [{"yt_id": "yt_JOIN", "video_key": "JOIN", "kind": "long", "published": core.iso(pair - 2 * H), "marks": "{}", "days": json.dumps([[0, 9000, 0, 40, 0, 0]]), "covered": 1, "best": 9000}])
    said = " ".join(LL._ours(pair)); assert "What If NEW" in said and "FULL STORY" not in said


# ------------------------------------------------------------------ Meta and YouTube
class R:
    def __init__(s, d): s.d = d
    def json(s): return s.d


def test_metas_time_of_a_reel_posted_by_hand_is_read_and_its_hit_told(monkeypatch, setting):
    import requests
    t = NOW - 50 * H; stamp = t.strftime("%Y-%m-%dT%H:%M:%S"); told = []
    row = lambda k, z: {"id": f"9{k}", "timestamp": z, "caption": "To hold the tide back", "media_product_type": "REELS"}
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "MH", lambda: {}); monkeypatch.setattr(PUB, "log", lambda m, *a: told.append(m))
    monkeypatch.setattr(requests, "get", lambda *a, **k: R({"data": [row(0, stamp + "+0000"), row(1, stamp + "Z"), row(2, (t + 2 * H).strftime("%Y-%m-%dT%H:%M:%S") + "+0200"), row(3, "yesterday"), row(4, "last week")]}))
    got = PUB.ig_newest(10); assert [x["ts"] for x in got] == [core.iso(t)] * 3 + ["", ""] and len([m for m in told if "time" in m]) == 1


def test_a_reel_posted_by_hand_that_runs_is_told_with_metas_own_time(monkeypatch, setting):
    import requests
    from whatifs import notify as NT
    setting("META_ON", "TRUE"); setting("JUDGE_FROM", core.iso(NOW - 90 * D)); sent = []; monkeypatch.setattr(NT, "send", lambda *a, **k: sent.append(a) or {}); monkeypatch.setattr(BR, "_views", lambda ids: {})
    signals = lambda mid: ({"views": 90000, "reach": 80000, "shares": 900}, ""); monkeypatch.setattr(PUB, "ig_signals", signals); real = PUB.ig_newest
    def newest(n=10):
        monkeypatch.setattr(PUB, "FAKE", False)
        try: return real(n)
        finally: monkeypatch.setattr(PUB, "FAKE", True)
    monkeypatch.setattr(PUB, "MH", lambda: {}); monkeypatch.setattr(PUB, "ig_newest", newest)
    monkeypatch.setattr(requests, "get", lambda *a, **k: R({"data": [{"id": "900", "timestamp": (NOW - 70 * H).strftime("%Y-%m-%dT%H:%M:%S+0000"), "caption": "To hold the tide back with one hand.", "media_product_type": "REELS"}]}))
    BR.monitor(NOW); assert len([a for a in sent if "posted by hand" in a[1]]) == 1


def test_the_end_of_a_poll_is_read_in_metas_own_time(monkeypatch):
    import requests
    monkeypatch.setattr(PUB, "FAKE", False); monkeypatch.setattr(PUB, "MH", lambda: {})
    monkeypatch.setattr(requests, "get", lambda *a, **k: R({"poll_attachment": {"option_a": "a", "option_b": "b", "expiration_timestamp": "2027-01-20T12:00:00+0000"}}))
    got, why = PUB.ig_poll("7"); assert core.parse_iso(got["expiration_timestamp"]) == dt.datetime(2027, 1, 20, 12, tzinfo=dt.timezone.utc) and why == ""


def test_the_steps_for_metas_key_name_the_right_the_plays_on_facebook_need(): assert "read_insights" in MK.STEPS[MK.PAGE]


def test_a_search_youtube_refused_is_no_search_that_found_nothing(monkeypatch):
    import requests
    from whatifs import publish
    monkeypatch.setattr(DM, "FAKE", False); monkeypatch.setattr(publish, "gheaders", lambda *a: {}); monkeypatch.setattr(DR, "yt_allowed", lambda *a: True)
    no = {"error": {"code": 403, "message": "quotaExceeded"}}; monkeypatch.setattr(requests, "get", lambda *a, **k: R(no))
    with pytest.raises(RuntimeError): DM._views_for("x")
    assert CI.untaken([{"title": "What If Nobody Asked"}], waiting=0) == [], "a title nobody could look up is not kept as free"
    monkeypatch.setattr(requests, "get", lambda url, **k: R({"items": [{"id": {"videoId": "v"}}]} if url.endswith("search") else no))
    with pytest.raises(RuntimeError): DM._views_for("x")
    monkeypatch.setattr(requests, "get", lambda *a, **k: R({"items": []})); assert DM._views_for("x") == []


def test_a_missing_wave_board_is_said_once_a_day(monkeypatch):
    import sys
    told = []; monkeypatch.setitem(sys.modules, "whatifs.wave", None); import whatifs; monkeypatch.delattr(whatifs, "wave", raising=False); monkeypatch.setattr(BH, "log", lambda m, *a: told.append((m, a))); monkeypatch.setattr(BH, "WAVE_SAID", "", raising=False)
    for t in (NOW, NOW + H, NOW + D): assert BH.wave_rows(t) == []
    assert len(told) == 2 and all("wave" in m and a[0] == "WARN" for m, a in told)
