"""K66 (2 Jan 2027): the wave board - others' rising long what-if films of the week, the wish three channels answer at once, and the one idea it moves first. Seen red before it was built."""
import datetime as dt
import json

import pytest

from whatifs import core

NOW = dt.datetime(2027, 1, 2, 6, 0, tzinfo=dt.timezone.utc)


class Reply:
    def __init__(self, data, status=200): self.status_code, self._d = status, data
    def json(self): return self._d


def film(vid, chan, title="What If You Could Stop Time", views=80_000, length="PT10M", days=2, kids=False):
    return {"vid": vid, "chan": chan, "title": title, "views": views, "length": length, "days": days, "kids": kids}


def youtube(films, calls=None, now=NOW):
    """A YouTube Data API that finds `films` on its first search and nothing on the others."""
    by = {f["vid"]: f for f in films}
    def get(url, params=None, headers=None, timeout=None):
        path = url.rsplit("/", 1)[-1]; p = dict(params or {})
        if calls is not None: calls.append((path, p))
        if path == "search":
            items = [{"id": {"videoId": f["vid"]}, "snippet": {"channelId": f["chan"], "title": f["title"]}} for f in films] if p.get("q") == "what if you" else []
            return Reply({"items": items})
        if path == "videos":
            return Reply({"items": [{"id": i, "snippet": {"channelId": by[i]["chan"], "title": by[i]["title"], "publishedAt": core.iso(now - dt.timedelta(days=by[i]["days"]))},
                                     "statistics": {"viewCount": str(by[i]["views"])}, "contentDetails": {"duration": by[i]["length"]}, "status": {"madeForKids": by[i]["kids"]}}
                                    for i in p["id"].split(",") if i in by]})
        if path == "channels":
            return Reply({"items": [{"id": c, "status": {"madeForKids": False}} for c in p["id"].split(",")]})
        raise AssertionError(path)
    return get


class Ask:
    """The look: every title under one wish, with one title of ours."""
    def __init__(self, wish="to have one more quiet day", title="What If You Kept One Morning Forever"):
        self.calls, self.wish, self.title = [], wish, title
    def __call__(self, role, prompt, system="", max_tokens=0, episode=None, step=""):
        self.calls.append((role, prompt, step))
        n = [int(x.split(".")[0]) for x in prompt.splitlines() if x[:1].isdigit()]
        return json.dumps({"groups": [{"wish": self.wish, "title": self.title, "n": n}]})


@pytest.fixture(autouse=True)
def board(setting, monkeypatch):
    from whatifs import governor as G, publish as PUB, smallwatch as SW
    setting("WAVE_ON", "TRUE"); setting("WORLDS_ON", "TRUE"); setting("PAUSED", "FALSE")
    monkeypatch.setattr(PUB, "gheaders", lambda: {})
    monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    monkeypatch.setattr(SW, "_own", lambda: {"UCours0000000000000000"})
    monkeypatch.setattr(core, "now_utc", lambda: NOW)


def run(films, now=NOW, ask=None, views=None, calls=None, analytics=None):
    from whatifs import wave as WV
    return WV.run(now, ask=ask or Ask(), get=youtube(films, calls, now), views=views or (lambda q: []), analytics=analytics or (lambda *a, **k: Reply({"rows": []})), spent=lambda ep: 0.0)


def rows():
    from whatifs import wave as WV
    return core.safe_rows(WV.TAB)


def wave_ideas():
    from whatifs import comicidea as CI
    return [d for d in CI.ideas("waiting") if d.get("wave")]


THREE = [film("vidA000001", "UCaaaaaaaaaaaaaaaaaaaa"), film("vidB000001", "UCbbbbbbbbbbbbbbbbbbbb", "What If You Had One More Hour"),
         film("vidC000001", "UCcccccccccccccccccccc", "What If You Were Never Tired")]


def test_three_films_of_three_channels_make_a_wave_and_file_one_idea_first():
    from whatifs import wave as WV
    calls, ask = [], Ask()
    got = run(THREE, ask=ask, calls=calls)
    assert [c[0] for c in calls].count("search") == 5 and {c[1]["q"] for c in calls if c[0] == "search"} == set(WV.STARTS)
    assert all(c[1]["order"] == "viewCount" and c[1]["publishedAfter"] == "2026-12-26T06:00:00Z" for c in calls if c[0] == "search")
    assert [c[0] for c in calls].count("videos") == 1 and [c[0] for c in calls].count("channels") == 1
    assert len(rows()) == 3 and len(ask.calls) == 1 and ask.calls[0][0] == "story_reader"
    assert WV.waves() == [{"wish": "to have one more quiet day", "films": 3, "channels": 3, "weight": 3}]
    (d,) = wave_ideas()
    assert got["idea"] and d["first"] is True and d["wave"] == "to have one more quiet day" and d["until"] == core.iso(NOW + dt.timedelta(days=10))
    assert "own hero, own place, own ending, nothing of the films seen" in d["pitch"] and d["title"] == "What If You Kept One Morning Forever"


def test_three_films_of_one_channel_are_no_wave():
    from whatifs import wave as WV
    one = [dict(f, chan="UCaaaaaaaaaaaaaaaaaaaa") for f in THREE]
    run(one)
    assert len(rows()) == 3 and WV.waves() == [] and wave_ideas() == []


def test_49000_views_do_not_count():
    from whatifs import wave as WV
    low = THREE[:2] + [dict(THREE[2], views=49_000)]
    run(low)
    assert {r["video_id"] for r in rows()} == {"vidA000001", "vidB000001"} and WV.waves() == [] and wave_ideas() == []
    assert WV.waves([dict(r, wish="to fly") for r in [{"video_id": "a", "channel_id": "A", "views": 50_000}, {"video_id": "b", "channel_id": "B", "views": 50_000},
                                                       {"video_id": "c", "channel_id": "C", "views": 49_999}]], {}) == []


def test_a_school_title_a_short_our_own_and_a_childrens_film_are_dropped():
    from whatifs import wave as WV
    films = THREE + [film("vidS000001", "UCdddddddddddddddddddd", "What If Your School Had No Rules"), film("vidK000001", "UCeeeeeeeeeeeeeeeeeeee", "What If Your Parents Swapped Lives"),
                     film("vidT000001", "UCffffffffffffffffffff", "What If You Could Fly", length="PT58S"), film("vidO000001", "UCours0000000000000000", "What If You Could Swim"),
                     film("vidM000001", "UCgggggggggggggggggggg", "What If You Could Talk To Dogs", kids=True), film("vidD000001", "UChhhhhhhhhhhhhhhhhhhh", "What If You Woke Up Ten", days=9)]
    run(films)
    assert {r["video_id"] for r in rows()} == {"vidA000001", "vidB000001", "vidC000001"}
    assert not WV.grown_up("What If Your Grandma Was A Spy") and not WV.grown_up("What If You Never Left Class") and WV.grown_up("What If You Could Stop Time")


def test_a_second_wave_idea_in_the_same_week_is_not_filed():
    run(THREE)
    assert len(wave_ideas()) == 1
    other = [film(f"vidX00000{k}", f"UC{'xyz'[k] * 20}", f"What If You Owned The Moon {k}") for k in range(3)]
    run(other, now=NOW + dt.timedelta(days=3), ask=Ask("to be free of every bill", "What If You Never Paid Again"))
    assert len(wave_ideas()) == 1
    run(other, now=NOW + dt.timedelta(days=8), ask=Ask("to be free of every bill", "What If You Never Paid Again"))
    assert len(wave_ideas()) == 2


def test_its_title_must_be_untaken_on_youtube():
    run(THREE, views=lambda q: [100, 200, 300])
    assert wave_ideas() == []


def test_worlds_take_picks_it_before_the_rotation_and_after_his_own_idea():
    from whatifs import comicidea as CI, setplan as SPL, worlds as W
    for k, (t, w) in enumerate((("What If You Ran A Tiny Bakery", "crime"), ("What If You Tamed A Storm", "nature"))):
        SPL._row(CI.IDEA, f"CIold{k}", NOW - dt.timedelta(days=5 - k), title=t, json=json.dumps({"title": t, "wish": "to be brave", "state": "waiting", "world": w}))
    run(THREE)
    waiting = CI.ideas("waiting")
    assert W.take(waiting, [])["wave"] == "to have one more quiet day"
    ok, _said = CI.owner_idea("A lighthouse keeper who can bend the fog", now=NOW)
    assert ok
    assert W.take(CI.ideas("waiting"), [])["source"] == "owner"
    from whatifs import comicfilm as CF
    order = [d for _r, d in CF.ideas(NOW)]
    assert order[0].get("source") == "owner" and order[1].get("wave")      # READ3 10: by the queue too, as worlds.take: his own, then the season's, then the oldest


def test_past_its_date_the_mark_goes_and_the_idea_stays():
    from whatifs import comicidea as CI
    run(THREE)
    run([], now=NOW + dt.timedelta(days=9))
    assert wave_ideas()[0].get("first") is True
    got = run([], now=NOW + dt.timedelta(days=10, hours=1))
    (d,) = wave_ideas()
    assert got["lifted"] and "first" not in d and d["state"] == "waiting" and d["title"] == "What If You Kept One Morning Forever"
    assert len(CI.ideas("waiting")) == 1


def test_no_search_left_nothing_happens_and_nothing_breaks(monkeypatch):
    from whatifs import drift as DR, wave as WV
    monkeypatch.setattr(DR, "yt_allowed", lambda what, now=None: what != "search")
    calls, ask = [], Ask()
    got = run(THREE, ask=ask, calls=calls)
    assert calls == [] and ask.calls == [] and rows() == [] and wave_ideas() == [] and got["read"] == 0
    assert WV.load().get("read") is None      # tomorrow it reads again


def test_a_refused_youtube_breaks_nothing():
    from whatifs import wave as WV
    bad = lambda url, params=None, headers=None, timeout=None: Reply({"error": {"code": 403}}, 403)
    got = WV.run(NOW, ask=Ask(), get=bad, views=lambda q: [], analytics=lambda *a, **k: Reply({"rows": []}), spent=lambda ep: 0.0)
    assert got["read"] == 0 and rows() == [] and wave_ideas() == []


def test_paused_or_off_reads_nothing(setting):
    calls = []
    setting("PAUSED", "TRUE")
    assert run(THREE, calls=calls) is None
    setting("PAUSED", "FALSE"); setting("WAVE_ON", "FALSE")
    assert run(THREE, calls=calls) is None and calls == [] and rows() == []


def test_twenty_viewers_from_one_neighbour_double_its_wish():
    from whatifs import lifetime as LIFE, wave as WV
    core.store().append(LIFE.TAB, [{"yt_id": "ourfilm001", "video_key": "S1", "kind": "long", "published": core.iso(NOW - dt.timedelta(days=3, hours=2))}])
    asked = []
    def analytics(url, headers=None, params=None, timeout=None):
        asked.append(params)
        if "RELATED_VIDEO" in params["filters"]: return Reply({"rows": [["vidB000001", 20], ["vidC000001", 19]]})
        return Reply({"rows": [["what if you could stop time", 7]]})
    run(THREE, analytics=analytics)
    assert len(asked) == 2 and {p["dimensions"] for p in asked} == {"insightTrafficSourceDetail"}
    assert {p["filters"] for p in asked} == {"video==ourfilm001;insightTrafficSourceType==RELATED_VIDEO", "video==ourfilm001;insightTrafficSourceType==YT_SEARCH"}
    assert WV.waves()[0]["weight"] == 4      # B counts twice, C (19) once
    two = [dict(r, wish="to be free of every bill", video_id=r["video_id"] + "x") for r in rows()]
    got = WV.waves(rows() + two)
    assert [w["wish"] for w in got] == ["to have one more quiet day", "to be free of every bill"] and [w["weight"] for w in got] == [4, 3]
    run([], now=NOW + dt.timedelta(days=1), analytics=analytics)
    assert len(asked) == 2      # day 3 is looked at once; day 7 is next
    line = " ".join(WV.week_line(NOW + dt.timedelta(days=1)))
    assert "to have one more quiet day" in line and "1 film(s) of others sent us 20 viewers or more" in line and "search brought 7" in line


def test_rows_are_gone_before_day_30():
    from whatifs import wave as WV
    run(THREE)
    assert len(rows()) == 3
    WV.purge(now=NOW + dt.timedelta(days=20))
    assert len(rows()) == 3
    run([], now=NOW + dt.timedelta(days=21))
    assert rows() == []


def test_the_films_planned_for_the_month_are_unchanged():
    from whatifs import comicidea as CI, governor as G
    before = (G.comic_month(), G.max_long_videos(), CI.stock(), core.S("COMIC_FILMS_MONTH"))
    run(THREE)
    assert wave_ideas() and (G.comic_month(), G.max_long_videos(), CI.stock(), core.S("COMIC_FILMS_MONTH")) == before


def test_a_fixed_day_puts_a_fitting_idea_first_ten_days_before():
    from whatifs import comicidea as CI, setplan as SPL, wave as WV
    for k, (t, w) in enumerate((("What If You Ran A Tiny Bakery", "to be brave"), ("What If You Lived The Same Day Again", "to fix one loop of time"))):
        SPL._row(CI.IDEA, f"CIfx{k}", NOW, title=t, json=json.dumps({"title": t, "wish": w, "state": "waiting"}))
    assert WV.fixed(dt.datetime(2027, 1, 22, 6, tzinfo=dt.timezone.utc)) == []
    assert WV.fixed(dt.datetime(2027, 1, 23, 6, tzinfo=dt.timezone.utc)) == ["CIfx1"]
    d = next(d for d in CI.ideas("waiting") if d["title"].startswith("What If You Lived"))
    assert d["first"] is True and d["fixed"] == "time loop" and d["until"].startswith("2027-02-03")
    assert WV.fixed(dt.datetime(2027, 1, 24, 6, tzinfo=dt.timezone.utc)) == []      # once
    WV.lift(dt.datetime(2027, 2, 3, 1, tzinfo=dt.timezone.utc))
    assert "first" not in next(d for d in CI.ideas("waiting") if d["title"].startswith("What If You Lived"))


def test_the_learning_run_calls_the_board_beside_the_small_watch():
    import inspect
    from whatifs import manage as MG
    src = inspect.getsource(MG)
    assert src.index("SWT.run()") < src.index("WAVE.run()") < src.index("COLD.cold_tell()")
    assert core.DEFAULTS["WAVE_ON"][0] == "TRUE"


def test_the_typed_words_are_read_daily():
    from whatifs import typed as T
    assert T.WEEK_D == 1


def test_the_fake_road_reads_a_wave_and_files_no_idea_for_a_taken_title():
    from whatifs import wave as WV
    got = WV.run(NOW, spent=lambda ep: 0.0)
    assert got["filed"] == 15 and WV.waves() and wave_ideas() == []      # the offline search finds every title taken


# ------------------------------------------------------------------ K66B (31 Dec 2026): rows() for the shelf of desk/all-1jan, and the hostile look
def _shelf_waves(rows, now):
    """besidehit.waves of origin/desk/all-1jan (whatifs/besidehit.py, its wave_rows and waves, with _age), copied word for word but fed `rows` instead of wave.rows: the test pins what that branch counts."""
    from whatifs.core import parse_iso
    WAVE_FILMS, WAVE_CHANNELS, WAVE_D = 3, 3, 8
    def _when(v):
        raw = str(v or "").strip()
        if not raw: return ""
        if parse_iso(raw): return raw
        if len(raw) >= 10: return raw[:10] + "T00:00:00Z"
        return ""
    def _age(published, now):
        t = parse_iso(_when(published)); return (now - t).total_seconds() / 86400.0 if t else None
    rows = [r for r in rows or [] if isinstance(r, dict) and str(r.get("video_id") or "").strip()]
    by = {}
    for r in rows:
        wish, age = " ".join(str(r.get("wish") or "").split()), _age(r.get("published"), now)
        if wish and age is not None and 0 <= age <= WAVE_D: by.setdefault(wish.lower(), (wish, {}))[1][str(r["video_id"])] = r
    return [(wish, list(got.values())) for wish, got in by.values()
            if len(got) >= WAVE_FILMS and len({str(r.get("channel_id") or r.get("channel") or r["video_id"]).strip().lower() for r in got.values()}) >= WAVE_CHANNELS]


def test_rows_give_the_sorted_films_newest_first_once_never_ours_and_nothing_when_off_or_paused(setting):
    from whatifs import wave as WV
    run(THREE)
    got = WV.rows(NOW)
    assert {r["video_id"] for r in got} == {"vidA000001", "vidB000001", "vidC000001"}
    assert all(set(r) == {"video_id", "title", "channel", "published", "wish", "views", "q"} and r["wish"] == "to have one more quiet day" for r in got)
    st = core.store()
    st.append(WV.TAB, [{"id": "WVx1", "ts": core.iso(NOW), "channel_id": "UCzzzzzzzzzzzzzzzzzzzz", "video_id": "vidU000001", "title": "t", "views": 90000, "wish": "-"},
                       {"id": "WVx2", "ts": core.iso(NOW), "channel_id": "UCzzzzzzzzzzzzzzzzzzzz", "video_id": "vidU000002", "title": "t", "views": 90000, "wish": "-?"},
                       {"id": "WVx3", "ts": core.iso(NOW), "channel_id": "UCours0000000000000000", "video_id": "vidU000003", "title": "t", "views": 90000, "wish": "to fly"},
                       {"id": "WVx4", "ts": core.iso(NOW - dt.timedelta(days=21)), "channel_id": "UCyyyyyyyyyyyyyyyyyyyy", "video_id": "vidU000004", "title": "t", "views": 90000, "wish": "to fly"},
                       {"id": "WVx5", "ts": core.iso(NOW + dt.timedelta(hours=1)), "channel_id": "UCaaaaaaaaaaaaaaaaaaaa", "video_id": "vidA000001", "title": "t", "views": 90000, "wish": "to fly"}])
    got = WV.rows(NOW + dt.timedelta(hours=2))
    assert [r["video_id"] for r in got][0] == "vidA000001" and [r["video_id"] for r in got].count("vidA000001") == 1 and len(got) == 3
    setting("PAUSED", "TRUE"); assert WV.rows(NOW) == []
    setting("PAUSED", "FALSE"); setting("WAVE_ON", "FALSE"); assert WV.rows(NOW) == []


def test_rows_never_raise(monkeypatch):
    from whatifs import wave as WV
    monkeypatch.setattr(core, "store", lambda: (_ for _ in ()).throw(OSError("sheet down")))
    assert WV.rows(NOW) == []


def test_the_shelf_of_desk_all_1jan_counts_the_same_wave_from_rows():
    from whatifs import wave as WV
    run(THREE)
    shelf = _shelf_waves(WV.rows(NOW), NOW)
    assert [(w, sorted(r["video_id"] for r in fs)) for w, fs in shelf] == [("to have one more quiet day", ["vidA000001", "vidB000001", "vidC000001"])]
    assert [(w["wish"], w["films"]) for w in WV.waves()] == [(w, len(fs)) for w, fs in shelf]
    one = [dict(r, channel="UCaaaaaaaaaaaaaaaaaaaa") for r in WV.rows(NOW)]
    assert _shelf_waves(one, NOW) == [] and WV.waves([dict(r, channel_id=r["channel"]) for r in one], {}) == []
    # where the two rules part: the shelf counts a film by its own public day (8 days), the board by its row's day (21 days)
    later = NOW + dt.timedelta(days=7)      # the films went public 2 days before NOW: 9 days old now, their rows 7 days old
    assert WV.waves() and _shelf_waves(WV.rows(later), later) == []


def test_a_title_the_look_could_not_sort_is_asked_once_more_and_then_left():
    from whatifs import wave as WV
    blind = lambda *a, **k: json.dumps({"groups": []})
    run(THREE, ask=blind)
    assert {r["wish"] for r in rows()} == {"-?"}
    ask = Ask()
    run([], now=NOW + dt.timedelta(days=1), ask=ask)
    assert len(ask.calls) == 1 and {r["wish"] for r in rows()} == {"to have one more quiet day"}
    run(THREE[:1], now=NOW + dt.timedelta(days=2), ask=blind)      # nothing new to sort and nothing asked once: no call
    core.store().update_where(WV.TAB, {"video_id": "vidA000001"}, {"wish": "-?"})
    run([], now=NOW + dt.timedelta(days=3), ask=blind)
    assert next(r for r in rows() if r["video_id"] == "vidA000001")["wish"] == "-"
    ask2 = Ask(); run([], now=NOW + dt.timedelta(days=4), ask=ask2)
    assert ask2.calls == []      # '-' is never asked again


def test_a_day_without_a_search_still_sorts_what_was_left_and_reads_tomorrow(monkeypatch):
    from whatifs import drift as DR, wave as WV
    run(THREE, ask=lambda *a, **k: (_ for _ in ()).throw(RuntimeError("model down")))
    assert {r["wish"] for r in rows()} == {""}
    monkeypatch.setattr(DR, "yt_allowed", lambda what, now=None: what != "search")
    ask = Ask(); got = run(THREE, now=NOW + dt.timedelta(days=1), ask=ask)
    assert got["read"] == 0 and len(ask.calls) == 1 and WV.waves() and WV.load()["read"] == "2027-01-02"


def test_two_runs_on_one_day_look_once_and_file_one_idea():
    other = [film(f"vidX00000{k}", f"UC{'xyz'[k] * 20}", f"What If You Owned The Moon {k}") for k in range(3)]
    ask = Ask()
    run(THREE, ask=ask); run(THREE + other, ask=ask, now=NOW + dt.timedelta(hours=3))
    assert len(ask.calls) == 1 and len(wave_ideas()) == 1


def test_the_state_does_not_grow_without_end():
    from whatifs import lifetime as LIFE, wave as WV
    core.store().append(LIFE.TAB, [{"yt_id": "ourfilm001", "video_key": "S1", "kind": "long", "published": core.iso(NOW - dt.timedelta(days=3, hours=2))}])
    an = lambda url, headers=None, params=None, timeout=None: Reply({"rows": [["vidB000001", 30]]} if "RELATED" in params["filters"] else {"rows": [["q", 4]]})
    run(THREE, analytics=an)
    s = WV.load(); assert s["looked"] and s["search"] and s["sent"] and s["titles"]
    WV.purge(now=NOW + dt.timedelta(days=40))
    s = WV.load()
    assert s["looked"] == {} and s["search"] == {} and s["sent"] == {} and set(s["titles"]) <= {"to have one more quiet day"}      # the wave idea still waits on its wish
    from whatifs import comicidea as CI, setplan as SPL
    for r, d in CI.newest(CI.IDEA): SPL._row(CI.IDEA, r["id"], NOW, json=json.dumps(dict(d, state="taken")))
    WV.purge(now=NOW + dt.timedelta(days=41))
    assert WV.load()["titles"] == {}
