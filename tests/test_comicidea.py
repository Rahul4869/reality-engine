"""JOB 75: the comic films' ideas found by the pipeline itself - the long hits of the small channels, the wish behind each, twelve ideas of the closed words, the judge, the
taken titles and the weekly round. Every film, title and channel here is invented; no request leaves the machine."""
import datetime as dt

import pytest

from whatifs import core, smallwatch as SW
from whatifs import direction as DIR

NOW = dt.datetime(2026, 12, 20, 6, 0, tzinfo=dt.timezone.utc)
UC = "UC" + "abcdefghijklmnopqrstuv"      # a made-up channel id


def vid(i, age_d, views, length=600, title=None):
    return {"video_id": f"v{i}", "title": title or f"A made-up film {i}", "length_s": length, "published": core.iso(NOW - dt.timedelta(days=age_d)), "views": views}


def plain(n=5, views=10_000):
    """n long uploads of a quiet channel: their middle is `views`."""
    return [vid(100 + k, 70 + k, views) for k in range(n)]


# ------------------------------------------------------------------ part 1: the long hits
def test_a_long_hit_needs_60000_views():
    got = SW.long_hits(plain() + [vid(1, 5, 60_000), vid(2, 5, 59_999)], NOW)
    assert [h["video_id"] for h in got] == ["v1"] and got[0]["age_d"] == 5.0, got


def test_a_long_hit_needs_three_times_the_middle_of_the_long_uploads_read():
    base = plain(views=30_000)      # middle 30,000: 90,000 is a hit, 89,999 is not (both over 60,000)
    got = SW.long_hits(base + [vid(1, 5, 90_000), vid(2, 5, 89_999)], NOW)
    assert [h["video_id"] for h in got] == ["v1"], got


def test_a_long_hit_is_at_most_60_days_old():
    got = SW.long_hits(plain() + [vid(1, 60, 500_000), vid(2, 61, 500_000)], NOW)
    assert [h["video_id"] for h in got] == ["v1"], got


def test_fewer_than_five_long_uploads_read_choose_none():
    four = plain(3) + [vid(1, 5, 900_000)]
    assert SW.long_hits(four, NOW) == [] and len(SW.long_hits(four + [vid(2, 80, 1_000)], NOW)) == 1


def test_a_short_is_never_a_long_hit_and_a_long_film_never_a_shorts_hit():
    vids = plain() + [vid(1, 2, 900_000, length=SW.SHORT_MAX_S), vid(2, 2, 900_000, length=SW.SHORT_MAX_S + 1)]
    assert [h["video_id"] for h in SW.long_hits(vids, NOW)] == ["v2"] and [h["video_id"] for h in SW.hits(vids, NOW)] == ["v1"]


def test_a_long_hit_carries_only_its_own_fields_and_asks_nobody(monkeypatch):
    import requests
    monkeypatch.setattr(requests, "get", lambda *a, **k: (_ for _ in ()).throw(AssertionError("a request")))
    lines = []; monkeypatch.setattr(SW, "log", lambda *a, **k: lines.append(a))
    got = SW.long_hits(plain(views=12_345) + [vid(1, 5, 900_000)], NOW)
    assert set(got[0]) == {"video_id", "title", "length_s", "published", "views", "age_d"} and not lines, (got, lines)
    assert "12345" not in repr(got) and "12,345" not in repr(got)      # the middle is nowhere in what comes out


def test_the_daily_read_files_the_same_shorts_rows_and_reads_each_channel_once(setting, monkeypatch):
    setting("SMALL_WATCH_ON", "TRUE"); setting("SMALL_WATCH_LIST", UC)
    from whatifs import drift as DR
    spent, reads = [], []
    monkeypatch.setattr(DR, "yt_allowed", lambda b: True); monkeypatch.setattr(DR, "yt_spend", lambda b, u, w: spent.append(u))
    films = plain() + [vid(1, 5, 900_000), vid(2, 2, 45_000, length=40, title="A made-up short")]
    monkeypatch.setattr(SW, "_read", lambda cid, now: reads.append(cid) or films)
    out = SW.run(NOW)
    rows = core.store().rows(SW.TAB)
    assert out == {"read": 1, "listed": 1, "filed": 1, "missing": []} and reads == [UC] and spent == [2], (out, reads, spent)
    assert [r["video_id"] for r in rows] == ["v2"] and [r["video_id"] for r in core.store().rows("Demand_Signals")] == ["v2"]


# ------------------------------------------------------------------ part 2: the wish
from whatifs import comicidea as CI      # noqa: E402


def asker(*replies):
    """A model stand-in: each call gets the next reply (a dict); every call is kept as (role, prompt, system, max_tokens)."""
    calls, left = [], list(replies)
    def ask(role, prompt, system="", max_tokens=6000, episode=None, step=""):
        calls.append({"role": role, "prompt": prompt, "system": system, "max_tokens": max_tokens, "step": step})
        r = left.pop(0) if left else {}
        if isinstance(r, Exception): raise r
        return r
    ask.calls = calls
    return ask


def test_the_model_gets_the_title_once_and_answers_with_the_wish_alone():
    ask = asker({"wish": "to never be late"})
    assert CI.wish_of("I Fixed Every Clock In Town", ask) == "to never be late"
    c = ask.calls[0]; assert len(ask.calls) == 1 and (c["prompt"] + c["system"]).count("I Fixed Every Clock In Town") == 1, c


def test_a_wish_of_more_than_eight_words_or_none_is_refused_and_the_title_is_not_asked_again():
    for bad in ({"wish": "to be on time for every single thing all day"}, {"wish": ""}, {"nothing": 1}, "not json"):
        ask = asker(bad); assert CI.wish_of("A Made Up Film", ask) is None and len(ask.calls) == 1, bad
    assert CI.wish_of("A Made Up Film", asker({"wish": "to be on time for every single thing"})) == "to be on time for every single thing"      # eight words stand


def test_a_wish_that_shares_three_words_in_a_row_with_its_title_is_refused():
    title = "How To Never Be Late Again"
    assert CI.wish_of(title, asker({"wish": "to never be late"})) is None                  # "never be late" stands in the title
    assert CI.wish_of(title, asker({"wish": "to be never late"})) == "to be never late"     # the same words, never three in a row


def test_an_unsafe_wish_is_refused():
    assert CI.wish_of("A Made Up Film", asker({"wish": "to own a gun"})) is None


def test_the_stored_wish_row_holds_nothing_of_the_film():
    film = vid(7, 3, 777_777, title="I Fixed Every Clock In Town")
    CI.file_wishes(["to never be late"], NOW)
    rows = [r for r in core.store().rows("Stories") if r.get("kind") == CI.WISH]
    assert len(rows) == 1 and __import__("json").loads(rows[0]["json"]) == {"wish": "to never be late"}, rows
    text = repr(rows[0]).lower()
    assert not any(str(x).lower() in text for x in (film["title"], film["video_id"], "777777", "777,777", UC.lower())), rows[0]
    assert set(k for k, v in rows[0].items() if str(v or "")) <= {"ts", "kind", "id", "json"}, rows[0]
    CI.file_wishes(["to never be late"], NOW); assert len([r for r in core.store().rows("Stories") if r.get("kind") == CI.WISH]) == 1      # once


# ------------------------------------------------------------------ part 3: the ideas
import json  # noqa: E402


def rec(n, engine, palette, opening, ending, title=None):
    """Plants the short record of our n-th comic film (a higher n is newer)."""
    core.store().append("Stories", [{"ts": core.iso(NOW - dt.timedelta(days=30 - n)), "kind": CI.REC, "id": f"SC{n}",
                                     "json": json.dumps({"title": title or f"What If You Made Up Film Number {n}", "engine": engine, "palette": palette, "opening": opening, "ending": ending})}])


def idea(title="What If You Waved At Every Bus For Ten Years", wish="to be seen", engine="grows", palette="warm", opening="thing", ending="gift"):
    return {"title": title, "wish": wish, "engine": engine, "palette": palette, "opening": opening, "ending": ending, "rule": "every wave is answered", "catch": "one wave a day is lost", "stakes": "your home",
            "pitch": "Its rule: every wave is answered. Its catch: one wave a day is lost. Its stakes: your home."}


def kept_idea(state, **kw):
    core.store().append("Stories", [{"ts": core.iso(NOW), "kind": CI.IDEA, "id": "CI" + state + kw.get("title", "x")[:6], "json": json.dumps(dict(idea(**kw), state=state))}])


def test_the_closed_words_stand_and_a_word_of_the_last_films_is_thrown_out():
    rec(1, "trade", "sea", "chase", "twist"); rec(2, "hunt", "night", "sound", "riddle"); rec(3, "rule", "autumn", "person", "return"); rec(4, "practice", "candy", "thing", "gift")
    rec(5, "visitor", "cool", "sound", "return")      # newest: engines visitor, practice, rule; palettes cool, candy, autumn, night; openings sound, thing; endings return, gift
    ok = CI.allowed()
    assert ok == {"engine": ("grows", "hunt", "trade"), "palette": ("warm", "sea"), "opening": ("person", "chase"), "ending": ("riddle", "twist")}, ok
    good = idea(engine="hunt", palette="sea", opening="chase", ending="riddle")
    for k, w in (("engine", "rule"), ("palette", "night"), ("opening", "thing"), ("ending", "gift"), ("engine", "dragon"), ("palette", "")):
        stand, out = CI.screen([dict(good, **{k: w})]); assert stand == [] and k in out[0][1], (k, w, out)
    assert CI.screen([good])[0] == [good]


def test_a_title_must_begin_what_if_you():
    stand, out = CI.screen([idea(title="If You Waved At Every Bus"), idea(title="what if you waved at every bus")])
    assert stand == [] and all("What If You" in w for _t, w in out), out


def test_a_title_or_wish_too_like_our_films_or_a_kept_idea_or_one_of_the_batch_is_thrown_out():
    rec(1, "trade", "sea", "chase", "twist", title="What If You Waved At Every Bus For Years")
    stand, out = CI.screen([idea()]); assert stand == [] and "too like" in out[0][1], out
    kept_idea("taken", title="What If You Kept Every Ticket", wish="to never forget a day")
    stand, out = CI.screen([idea(title="What If You Said Thank You To Doors", wish="to never forget a single day")]); assert stand == [] and "wish" in out[0][1], out
    two = [idea(title="What If You Said Thank You To Doors", wish="to be thanked"), idea(title="What If You Said Thank You To All Doors", wish="to be heard")]
    stand, out = CI.screen(two); assert [i["title"] for i in stand] == [two[0]["title"]] and len(out) == 1, (stand, out)


def test_a_title_of_others_and_an_unsafe_idea_are_thrown_out():
    stand, out = CI.screen([idea(title="What If You Fixed Every Clock In Town")], theirs=["I Fixed Every Clock In Town"])
    assert stand == [] and "others" in out[0][1], out
    stand, out = CI.screen([idea(title="What If You Kept A Gun Under Your Bed")]); assert stand == [] and "unsafe" in out[0][1], out


def test_twelve_ideas_are_asked_of_the_writer_from_at_most_four_wishes():
    ask = asker({"ideas": [idea(title=f"What If You Hummed To Plant Number {n}", wish=f"to grow thing {n}") for n in range(12)]})
    stand, out = CI.make(["to a", "to b", "to c", "to d", "to e"], ask)
    c = ask.calls[0]; assert len(ask.calls) == 1 and c["role"] == "story_writer" and "exactly 12 ideas" in c["system"], c
    assert "4. to d" in c["prompt"] and "5. to e" not in c["prompt"] and len(stand) + len(out) == 12, (stand, out)


def test_three_yes_of_the_judge_stand_best_first():
    got = [idea(title=f"What If You Odd Thing {n}") for n in range(1, 5)]
    more = {"stakes": "yes", "rule": "yes", "catch": "yes"}
    ask = asker({"ideas": [dict(more, **v) for v in ({"n": 1, "friend": "yes", "loses": "yes", "see": "yes", "best": 5}, {"n": 2, "friend": "yes", "loses": "no", "see": "yes", "best": 9},
                           {"n": 3, "friend": "yes", "loses": "yes", "see": "yes", "best": 8}, {"n": 4, "friend": "yes", "see": "yes", "best": 10})]})
    assert [i["title"] for i in CI.judge(got, ask)] == [got[2]["title"], got[0]["title"], got[1]["title"]] and ask.calls[0]["role"] == "gem_pro"      # K46b: one no (idea 2) puts it behind, to be mended; an unanswered question (idea 4) still keeps it out
    assert CI.judge(got, asker("not json")) == [] and CI.judge([], asker()) == []


def test_ideas_are_made_only_while_fewer_than_two_weeks_of_films_wait(setting):
    setting("COMIC_FILMS_MONTH", "12")      # three films a week: a stock of six
    assert CI.needed()
    for n in range(6): kept_idea("waiting", title=f"What If You Waited {n}")
    assert not CI.needed()


# ------------------------------------------------------------------ part 4: the taken titles
def test_a_title_with_three_films_is_taken_and_a_search_that_raises_keeps_nothing():
    got = [idea(title=f"What If You Odd Thing {n}") for n in range(1, 5)]
    asked = []
    def views(q):
        asked.append(q)
        if q.endswith(' 2"'): return [10, 20, 30]           # three films: taken
        if q.endswith(' 3"'): raise RuntimeError("quota kept")
        return [5, 6]                                        # two films: free
    kept = CI.untaken(got, views)
    assert [i["title"] for i in kept] == [got[0]["title"], got[3]["title"]] and asked == ['"' + i["title"] + '"' for i in got], (kept, asked)


def test_never_more_than_six_searches_and_none_once_the_stock_waits(setting):
    setting("COMIC_FILMS_MONTH", "12")      # three films a week: a stock of six
    got = [idea(title=f"What If You Odd Thing {n}") for n in range(1, 10)]
    asked = []
    kept = CI.untaken(got, lambda q: asked.append(q) or [1, 2, 3])
    assert kept == [] and len(asked) == 6, asked
    asked.clear(); kept = CI.untaken(got, lambda q: asked.append(q) or [])
    assert len(kept) == 6 and len(asked) == 6                # six wait: no seventh search
    asked.clear(); assert CI.untaken(got, lambda q: asked.append(q) or [], waiting=5) == got[:1] and len(asked) == 1


def test_a_kept_idea_waits_on_tab_stories_with_the_closed_words():
    CI.file_ideas([idea()], NOW)
    rows = [r for r in core.store().rows("Stories") if r.get("kind") == CI.IDEA]
    assert len(rows) == 1 and json.loads(rows[0]["json"]) == dict(idea(), state="waiting") and CI.ideas("waiting") == [dict(idea(), state="waiting")]


# ------------------------------------------------------------------ part 5: the weekly round
from whatifs import comicwrite as CWR, demand as DM, governor as GOV  # noqa: E402

PAIRS = [("Hummed To", "Plant"), ("Waved At", "Bus"), ("Thanked", "Door"), ("Counted", "Cloud"), ("Fed", "Pigeon"), ("Folded", "Napkin"),
         ("Polished", "Spoon"), ("Whistled At", "Kettle"), ("Painted", "Pebble"), ("Saluted", "Lamp"), ("Tied", "Shoelace"), ("Named", "Puddle")]


def writer(fail=None):
    """The three steps' stand-in: a wish for each title, twelve ideas of the closed words, the judge's three yes for each."""
    def ask(role, prompt, system="", max_tokens=6000, episode=None, step=""):
        ask.calls.append((step, role, episode))
        if step == fail: raise RuntimeError("the model is gone")
        if step == "wish": return {"wish": "to be noticed by " + ("someone", "everyone", "the world")[len(ask.calls) % 3]}
        if step == "ideas": return {"ideas": [idea(title=f"What If You {v} Every {o} For Years", wish=f"to be loved by every {o.lower()}") for v, o in PAIRS]}
        return {"ideas": [{"n": n, "friend": "yes", "loses": "yes", "see": "yes", "stakes": "yes", "rule": "yes", "catch": "yes", "best": n} for n in range(1, 13)]}
    ask.calls = []
    return ask


@pytest.fixture
def round_on(setting, monkeypatch):
    setting("COMIC_ON", "TRUE"); monkeypatch.setattr(GOV, "extras_allowed", lambda inr, kind="extra", ref=None: (True, "room"))
    ask = writer(); monkeypatch.setattr(CWR, "_door", ask); monkeypatch.setattr(DM, "_views_for", lambda q: [])
    return ask


def test_the_offline_stand_in_fills_the_idea_shelf_without_a_writer(monkeypatch):
    """Offline (rehearsal and the practice life): the stand-in answers the wish, the ideas and the judge with a round the code accepts."""
    monkeypatch.setattr(GOV, "extras_allowed", lambda inr, kind="extra", ref=None: (True, "room"))
    monkeypatch.setattr(DM, "_views_for", lambda q: [])
    out = CI.weekly(LONGS, NOW)
    assert out and out["wishes"] == 2 and out["ideas"] >= 1 and out["searches"] == out["ideas"], out
    assert len(CI.ideas("waiting")) >= 1


LONGS = [vid(1, 5, 900_000, title="I Made Up A Film"), vid(2, 9, 700_000, title="Another Made Up Film")]


def test_off_while_the_cell_is_not_there(monkeypatch, setting):
    ask = writer(); monkeypatch.setattr(CWR, "_door", ask); setting("COMIC_IDEAS_ON", "")      # the ideas have a cell of their own now, shipped TRUE; empty = they follow COMIC_ON
    assert core.S("COMIC_ON", bool) is False and CI.weekly(LONGS, NOW) is None and ask.calls == []


def test_faked_lists_fill_the_stock_and_there_is_one_round_a_day_at_most(round_on, monkeypatch, setting):
    setting("COMIC_FILMS_MONTH", "12")      # three films a week: a stock of six
    searched = []; monkeypatch.setattr(DM, "_views_for", lambda q: searched.append(q) or [])
    out = CI.weekly(LONGS, NOW)
    assert out == {"wishes": 2, "ideas": 6, "searches": 6}, out
    assert [s for s, _r, _e in round_on.calls] == ["wish", "wish", "ideas", "judge"] and {e for _s, _r, e in round_on.calls} == {"CIR-2026-12-20"}
    assert len(CI.ideas("waiting")) == 6 and len(searched) == 6
    n = len(round_on.calls)
    for days in (0, 1): assert CI.weekly(LONGS, NOW + dt.timedelta(days=days)) is None and len(round_on.calls) == n and len(searched) == 6      # today's round is done; then the stock is full


def test_the_price_is_asked_before_each_call_and_a_round_holds_rs_20(round_on):
    calls = []; ask = lambda *a, **k: calls.append(a) or {}
    p = CI.Purse(ask, "CIR-x", spent=lambda ep: 0.0)
    need = CWR.price("story_writer", (CWR._in(DIR.head("s"), "p"), 300)); p("story_writer", "p", system="s", max_tokens=300, step="wish")      # V1 (29 Dec 2026): the direction is counted in the price
    assert calls and abs(p.priced - need) < 1e-9
    with pytest.raises(CI.Held): CI.Purse(ask, "CIR-x", spent=lambda ep: 19.99)("story_writer", "p", system="s", max_tokens=300, step="wish")
    assert len(calls) == 1                                                                    # held before the call: nobody asked
    assert CI.weekly(LONGS, NOW, spent=lambda ep: 19.99) == {"wishes": 0, "ideas": 0, "searches": 0} and round_on.calls == []
    assert CI.ROUND_INR == 20.0


def test_a_broken_round_changes_nothing_is_one_line_and_the_watch_result_is_as_before(round_on, setting, monkeypatch):
    lines = []; real = CI.__dict__.get("weekly")
    from whatifs import core as C
    monkeypatch.setattr(C, "log", lambda msg, *a, **k: lines.append(msg))
    monkeypatch.setattr(CWR, "_door", writer(fail="judge"))
    assert CI.weekly(LONGS, NOW) is None and real is CI.weekly
    assert [r for r in core.store().rows("Stories") if r.get("kind") in (CI.WISH, CI.IDEA)] == [] and len([l for l in lines if "comic ideas" in l]) == 1, lines
    setting("SMALL_WATCH_ON", "TRUE"); setting("SMALL_WATCH_LIST", UC)
    from whatifs import drift as DR
    monkeypatch.setattr(DR, "yt_allowed", lambda b: True); monkeypatch.setattr(DR, "yt_spend", lambda b, u, w: None)
    monkeypatch.setattr(SW, "_read", lambda cid, now: plain() + [vid(1, 5, 900_000), vid(2, 2, 45_000, length=40)])
    assert SW.run(NOW + dt.timedelta(days=8)) == {"read": 1, "listed": 1, "filed": 1, "missing": []}


def test_the_daily_read_hands_its_long_hits_to_the_round_and_keeps_none_of_them(round_on, setting, monkeypatch):
    setting("SMALL_WATCH_ON", "TRUE"); setting("SMALL_WATCH_LIST", UC)
    from whatifs import drift as DR
    monkeypatch.setattr(DR, "yt_allowed", lambda b: True); monkeypatch.setattr(DR, "yt_spend", lambda b, u, w: None)
    monkeypatch.setattr(SW, "_read", lambda cid, now: plain() + [vid(1, 5, 900_000, title="I Made Up A Film")])
    assert SW.run(NOW) == {"read": 1, "listed": 1, "filed": 0, "missing": []} and len(CI.ideas("waiting")) == 6
    for tab in ("Stories", SW.TAB, "Settings"):
        for r in core.store().rows(tab): assert "I Made Up A Film" not in repr(r), (tab, r)      # never their title (28 Dec 2026: the wish row keeps that film's own id and views, below)
    for tab in ("Stories", SW.TAB):
        for r in core.store().rows(tab): assert UC not in repr(r), (tab, r)                      # never their channel
    got = [json.loads(r["json"]) for r in core.store().rows("Stories") if r.get("kind") == CI.WISH]
    assert got and all(d.get("hit") == "v1" and d.get("views") == 900000 for d in got), got


# ------------------------------------------------------------------ 26 Dec 2026: a practice life with long films on made NO film in 14 days: no small channel had a hit, so no wish, no idea
def test_our_own_wishes_are_plain_short_and_each_once():
    assert len(CI.OWN_WISHES) >= 20 and len(set(CI.OWN_WISHES)) == len(CI.OWN_WISHES)
    for w in CI.OWN_WISHES: assert CI.read_wish({"wish": w}, "") == w, w


def test_with_no_hit_and_no_wish_on_the_shelf_the_round_still_asks_for_ideas(monkeypatch):
    seen = []; monkeypatch.setattr(CI, "make", lambda ws, *a, **k: (seen.append(list(ws)), ([], []))[1]); monkeypatch.setattr(CI, "judge", lambda got, *a, **k: got); monkeypatch.setattr(CI, "untaken", lambda got, *a: got)
    monkeypatch.setattr(CI, "needed", lambda: True); purse = type("P", (), {"keep": 0.0})()
    for d in range(3): CI._round([], NOW + dt.timedelta(days=d), purse, None)
    assert all(len(ws) == CI.FROM_WISHES and {d["wish"] for d in ws} <= set(CI.OWN_WISHES) for ws in seen) and len({d["wish"] for ws in seen for d in ws}) == 3 * CI.FROM_WISHES      # another day, other wishes


def test_the_viewers_wishes_come_first_and_one_place_is_always_our_own(monkeypatch):
    seen = []; monkeypatch.setattr(CI, "make", lambda ws, *a, **k: (seen.append(list(ws)), ([], []))[1]); monkeypatch.setattr(CI, "judge", lambda got, *a, **k: got); monkeypatch.setattr(CI, "untaken", lambda got, *a: got)
    monkeypatch.setattr(CI, "needed", lambda: True); CI.file_wishes([f"to try the made up thing {n}" for n in "abcdef"], NOW); CI._round([], NOW, type("P", (), {"keep": 0.0})(), None)
    assert len(seen[0]) == CI.FROM_WISHES and [d["wish"] in CI.OWN_WISHES for d in seen[0]] == [False] * (CI.FROM_WISHES - 1) + [True]      # the same few wishes for ever would dry up too
