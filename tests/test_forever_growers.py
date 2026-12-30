"""FOREVER 8 (22 Dec 2026, the audit's C4): once a month the weekly scout's best finds bring their growing channels onto the daily watch, and a channel that is
dead leaves it - in code, with no search of its own, and of another channel only its id, given again by YouTube daily (21 days at most without). Fake mode.
Adapted to today's code: a hit is smallwatch.hits() of today (a Short of HIT_VIEWS views or more among its channel's newest TOP_N), and a channel may also
join for a LONG hit (smallwatch.long_hits), because the main films are long now."""
import datetime as dt
import pytest
from whatifs import core, drift as DR, manage as M, smallwatch as SW

NOW = dt.datetime(2027, 2, 1, 6, 0, tzinfo=dt.timezone.utc)
D = dt.timedelta(days=1)
def cid(n): return "UC" + f"{n}".rjust(22, "z")      # made-up ids, built so no channel-id shape stands in the text
BASE, NEW, FLAT, SONG = cid("base"), cid("new"), cid("flat"), cid("song")


def vids(now, hit=True, title="What if your room froze", last=2):
    v = [{"video_id": f"m{k}", "title": f"{title} {k}", "length_s": 40, "published": core.iso(now - dt.timedelta(days=last + 8 + k)), "views": 100} for k in range(4)]
    return v + [{"video_id": "h", "title": title, "length_s": 40, "published": core.iso(now - last * D), "views": 25000 if hit else 100}]      # 25,000: today's HIT_VIEWS is 20,000 (the December patch counted 900 against three times the usual)

@pytest.fixture
def world(monkeypatch, setting):
    w = {"now": NOW, "read": [], "spent": [], "up": True,
         "ch": {BASE: lambda n: vids(n, False), NEW: lambda n: vids(n), FLAT: lambda n: vids(n, False), SONG: lambda n: vids(n, title="Love you more (official video)")}}
    for k, v in {"SMALL_WATCH_ON": "TRUE", "SMALL_WATCH_LIST": BASE, "SMALL_WATCH_GREW": "", "SMALL_WATCH_ADDED": "", "SMALL_WATCH_DEAD": "", "SCOUT_QUERIES": "what if you|what if earth"}.items(): setting(k, v)
    monkeypatch.setattr(DR, "yt_allowed", lambda b: w["up"]); monkeypatch.setattr(DR, "yt_spend", lambda b, u, what: w["spent"].append((b, u, what)))
    def read(c, now): w["read"].append(c); return w["ch"][c](now)
    monkeypatch.setattr(SW, "_read", read); return w

def find(c, views, title="What if your room froze", length=40): return {"channel_id": c, "title": title, "views": views, "length_s": length}
FINDS = [find(FLAT, 9000), find(SONG, 90000, "What if you love me (official video)"), find(NEW, 5000), find(BASE, 4000)]
def _watched(w, now): w["read"].clear(); SW.run(now); return list(w["read"])


def test_the_growing_channel_behind_a_find_joins_and_is_read_daily(world):
    assert SW.grow(FINDS, NOW) == [NEW], "its own Shorts are the niche's and one runs at 25,000 views; the flat one and the song are not"
    assert ("main", 2, "small_watch_grow") in world["spent"] and BASE not in world["read"], "a channel already watched is not read again"
    assert core.S("SMALL_WATCH_ADDED") == f"{NEW}=2027-02-01,2027-02-01", "only the id and two dates: no name, no title, no number"
    assert _watched(world, NOW) == [BASE, NEW]
    assert any(r["channel_id"] == NEW and r["ring"] == "grower" for r in core.store().rows(SW.TAB))

def test_a_channel_may_join_for_a_long_hit_too(world):
    longc = cid("longc")
    def longs(n):
        out = [{"video_id": f"L{k}", "title": "What if your tower froze", "length_s": 600, "published": core.iso(n - dt.timedelta(days=30 + k)), "views": 10000} for k in range(4)]
        return out + [{"video_id": "Lh", "title": "What if your tower froze", "length_s": 600, "published": core.iso(n - 2 * D), "views": 90000}]
    world["ch"][longc] = longs
    assert SW.grow([find(longc, 8000, length=600)], NOW) == [longc], "no Short hit at all: its long film is 9 times its channel's middle long film and 90,000 views"
    assert _watched(world, NOW) == [BASE, longc]

def test_once_a_month_and_not_done_when_it_could_not_look(world):
    world["up"] = False; assert SW.grow(FINDS, NOW) == [] and not core.S("SMALL_WATCH_GREW")
    world["up"] = True; assert SW.grow([], NOW) == [] and not core.S("SMALL_WATCH_GREW")
    def down(n): raise RuntimeError("HTTP 500")
    good = dict(world["ch"]); world["ch"].update({c: down for c in (NEW, FLAT, SONG)}); assert SW.grow(FINDS, NOW) == [] and not core.S("SMALL_WATCH_GREW")
    world["ch"].update(good); assert SW.grow(FINDS, NOW + 7 * D) == [NEW]; n = len(world["read"])
    assert SW.grow(FINDS, NOW + 14 * D) == [] and len(world["read"]) == n, "the same month: no second look"

def test_at_most_a_few_a_month_and_never_his_own_channel(world, monkeypatch):
    many = [cid(f"c{k}") for k in range(12)]; world["ch"].update({c: (lambda n: vids(n)) for c in many})
    monkeypatch.setattr(SW, "_own", lambda: set()); assert SW.grow([find(many[1], 9)], NOW) == [] and not core.S("SMALL_WATCH_GREW"), "ours not known: not done"
    monkeypatch.setattr(SW, "_own", lambda: {many[0]})
    got = SW.grow([find(c, 1000 - k) for k, c in enumerate(many)], NOW); assert got == many[1:1 + SW.GROW_MAX] and len(world["read"]) <= SW.GROW_LOOKS

def test_the_finds_are_looked_at_in_the_order_they_came_never_by_their_views(world, monkeypatch):
    many = [cid(f"o{k}") for k in range(8)]; world["ch"].update({c: (lambda n: vids(n)) for c in many}); monkeypatch.setattr(SW, "_own", lambda: {BASE})
    assert SW.grow([find(c, 100 + k) for k, c in enumerate(many)], NOW) == many[:SW.GROW_MAX], "nothing is compared across channels (Developer Policies III.E.4)"

def test_an_added_channel_that_stopped_growing_leaves(world):
    SW.grow(FINDS, NOW); world["ch"][NEW] = lambda n: vids(n, False)
    for k in range(0, 90, 10): assert NEW in _watched(world, NOW + k * D)
    _watched(world, NOW + 91 * D); assert core.S("SMALL_WATCH_ADDED") == "" and NEW not in _watched(world, NOW + 92 * D)

def test_an_id_youtube_did_not_give_again_for_three_weeks_leaves(world):
    SW.grow(FINDS, NOW); SW.purge(now=NOW + 20 * D); assert NEW in core.S("SMALL_WATCH_ADDED")
    SW.purge(now=NOW + 21 * D); assert core.S("SMALL_WATCH_ADDED") == ""

@pytest.mark.parametrize("how", ["silent", "gone", "empty"])
def test_a_dead_channel_is_not_read_daily_and_is_no_fault(world, monkeypatch, how):
    def dead(n):
        if how == "gone": raise RuntimeError("playlistItems HTTP 404")
        return [] if how == "empty" else vids(n, last=100)
    said = []; monkeypatch.setattr(SW, "status", lambda what, ok, why="": said.append(ok))
    world["ch"][BASE] = dead; assert _watched(world, NOW) == [BASE]; assert said == [True], "no red row for a channel that ended"
    assert _watched(world, NOW + 1 * D) == [] and _watched(world, NOW + 20 * D) == []
    world["ch"][BASE] = lambda n: vids(n); assert _watched(world, NOW + 22 * D) == [BASE] and _watched(world, NOW + 23 * D) == [BASE], "looked at again: it lives"

def test_a_refused_read_is_not_a_dead_channel(world):
    def down(n): raise RuntimeError("playlistItems HTTP 403")
    world["ch"][BASE] = down; _watched(world, NOW); assert _watched(world, NOW + 1 * D) == [BASE] and not core.S("SMALL_WATCH_DEAD")

def test_switched_off_nothing_joins_and_nothing_leaves(world, setting):
    setting("SMALL_WATCH_GROW_ON", "FALSE"); assert SW.grow(FINDS, NOW) == [] and world["read"] == []
    world["ch"][BASE] = lambda n: []; _watched(world, NOW); assert _watched(world, NOW + D) == [BASE]

def test_a_find_without_a_length_still_brings_its_channel(world):
    assert SW.grow([{"channel_id": NEW, "title": "What if your room froze"}], NOW) == [NEW], "a wide-search find carries no length or views; its channel's own uploads are read and judged as the watch reads them"

def test_nothing_new_behind_the_finds_asks_nothing(world, monkeypatch):
    def boom(): raise AssertionError("our own channel was asked although every find was already watched")
    monkeypatch.setattr(SW, "_own", boom)
    assert SW.grow([find(BASE, 4000)], NOW) == [] and not core.S("SMALL_WATCH_GREW"), "the market eye looks daily at watched channels: nothing new, no read, no stamp, no ask"

def test_the_weekly_scout_hands_its_finds_over(setting, monkeypatch):
    from tests.test_update_scout import test_the_weekly_scout_sends_every_source_to_its_model_and_searches_the_niches_words as scout
    got = []; monkeypatch.setattr(SW, "grow", lambda finds, now=None: got.append(finds) or []); scout(setting, monkeypatch, "FALSE")      # today the scout test also takes which road the story Shorts run ("FALSE" = the chart is read, as the December test ran it)
    f = got[0][0]; assert f["title"] == "found 0" and f["views"] == 9 and f["length_s"] == 40 and "channel_id" in f and len(got[0]) == 28      # 20 search finds and the 8 outliers the scout reads anyway (today they carry their channel id too)
