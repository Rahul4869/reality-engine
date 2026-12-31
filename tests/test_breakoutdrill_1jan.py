"""THE BREAKOUT DRILL (1 Jan 2027): a long film at 100,000 views after 40 hours. What the pipeline must leave alone and what it must add in those days. Fake store, no keys, invented words."""
import datetime as dt, json, os
import pytest, time_machine
from whatifs import clickrules as CK, community as COM, core, follow7 as F7, governor as GOV, hours as HR, lifetime as LIFE, models as M, publish as PUB, reach as RCH, seo as SEO, setfilm as SF, shown as SHOWN, worlds as WORLDS

NOW = dt.datetime(2027, 1, 20, 18, 0, tzinfo=dt.timezone.utc)
H = dt.timedelta(hours=1)
WORDS = "kettle spoon ladder window garden market river violin carpet engine lantern button saddle pepper anchor basket candle thimble trumpet blanket harbour pillow".split()

VERBS = "beats fools follows outruns guards borrows carries hides paints rescues teaches warns wakes thanks trades visits washes weighs lifts copies".split()
NAMES = "Oscar Mabel Hugo Greta Felix Nora Edgar Ivy Oliver Clara Victor Stella Magnus Hazel Rupert Edith Walter Agnes Conrad Mildred".split()
ENDS = "breakfast sunrise Tuesday winter applause thunder midnight dessert harvest retirement rehearsal Easter payday lunch curfew practice August supper checkout dawn".split()


def _film(fid, vid, age_h, views, kind="setfilm"):
    """A public film of ours with its public counts at days 1 and 2 on tab Lifetime."""
    at = NOW - age_h * H
    core.store().append("Specials", [{"ts": core.iso(at), "id": fid, "kind": kind, "format": "comic", "title": f"What If {fid} Stood Still?", "status": "PUBLIC", "yt_id": vid}])
    core.store().append(LIFE.TAB, [{"video_key": fid, "yt_id": vid, "published": core.iso(at), "kind": "long" if kind == "setfilm" else "short", "marks": json.dumps({"1": [1.0, views // 3], "2": [2.0, views]}), "days": "[]"}])


@pytest.fixture
def cover(monkeypatch):
    put = []; monkeypatch.setattr(PUB, "yt_status", lambda vid: "public"); monkeypatch.setattr(PUB, "yt_thumbnail", lambda vid, path: put.append((vid, os.path.basename(path))) or True)
    monkeypatch.setattr(SF, "_back", lambda p, wd, *what: [open(os.path.join(wd, n), "wb").write(b"x") for n in ("cover1.jpg", "cover2.jpg")])
    return put


def _few_clicks(vid):
    core.store().append("Reach", [{"key": f"2027-01-{d}|{vid}", "date": f"2027-01-{d}", "video_id": vid, "impressions": 900_000, "ctr": 0.024} for d in (18, 19)])


@pytest.mark.parametrize("views, what", [(1_100, [("F1", "B")]), (120_000, [])], ids=["a small film", "a film that runs"])
def test_the_cover_of_a_film_that_runs_is_left_alone(cover, views, what):
    """YouTube shows a hit to everybody, so its click rate falls under 3 in 100 while it climbs: that is no reason to change what works."""
    _film("F1", "vid1", 50, views); _few_clicks("vid1"); CK.posted("F1", "vid1", NOW - 50 * H)
    assert CK.after_posting(NOW) == what and len(cover) == len(what)


def test_a_film_that_took_off_with_its_second_cover_keeps_it(cover, monkeypatch):
    _film("F1", "vid1", 150, 60_000); CK.posted("F1", "vid1", NOW - 150 * H); CK.note("F1", NOW, swap={"step": "B", "at": "2027-01-16T20:00:00Z"})
    core.store().append("Reach", [{"key": f"{d}", "date": f"2027-01-{d}", "video_id": "vid1", "impressions": 90_000, "ctr": 0.024} for d in (15, 17, 18, 19)])
    monkeypatch.setattr(RCH, "watched", lambda vid, a, b: {f"2027-01-{d}": m for d, m in ((15, 9000.0), (17, 2000.0), (18, 2000.0), (19, 2000.0))})      # less watched per showing than before: a small film would be swapped back
    assert CK.after_posting(NOW) == [] and cover == []


def test_a_long_film_that_took_off_opens_the_other_languages_and_gets_them_after_its_first_week(monkeypatch, setting):
    setting("LOCALIZE_AFTER_HIT_ON", "TRUE"); setting("LOCALIZE_LANGS", "es,pt,de"); setting("LOCALIZATIONS_ON", "TRUE"); setting("JUDGE_FROM", "2027-01-01T00:00:00Z")
    done = []; monkeypatch.setattr(HR, "translate", lambda t, d, langs=None: {"es": {"title": t, "description": d}}); monkeypatch.setattr(HR, "apply", lambda vid, loc: done.append(vid) or True)
    monkeypatch.setattr(PUB, "by_person", lambda vid: False); monkeypatch.setattr(SHOWN, "long_films", lambda now=None: [(r, core.parse_iso(r["ts"])) for r in core.store().rows("Specials")])
    _film("SMALL", "vid0", 200, 1_100); assert HR.waits() and HR.tick() is None and done == []
    _film("HIT", "vid1", 60, 120_000); _film("NEW", "vid2", 5, 0)
    assert not HR.waits() and HR.hits() == []      # hits() stays the Shorts' own list
    with time_machine.travel(NOW, tick=False): HR.tick(); HR.tick(); assert HR.tick() is None and done == ["vid2", "vid0"]      # the one that runs is left alone while YouTube still tries it on people
    _film("NEW2", "vid3", 1, 0)
    with time_machine.travel(NOW + (7 * 24 - 60) * H, tick=False): HR.tick(); HR.tick(); assert done[2:] == ["vid1", "vid3"]      # a week old: before all others


def test_the_line_that_leads_to_the_next_film_is_not_translated(monkeypatch, setting):
    """link_next changes the English words only: a translated line would lead to an old film for good."""
    setting("LOCALIZE_LANGS", "es"); asked = []; monkeypatch.setattr(M, "ask", lambda role, sysm, text, **k: asked.append(json.loads(text)) or {"es": {"title": "El hombre que lo para todo", "description": "Una historia que todo el mundo quiere ver.\n\n#whatif"}})
    for desc in (SEO.with_next_line("The story of a man.\n\n#whatif", "OLDFILM___1"), SEO.with_next_line("The story of a man.\n\n#whatif", "OLDFILM___1", part2=True), "The story of a man.\n\n#whatif"):
        got = HR.translate("The Man Who Stops It All", desc); assert asked[-1]["description"] == "The story of a man.\n\n#whatif" and "OLDFILM" not in json.dumps(got) and got["es"]["title"]
    assert HR.translate("The Man Who Stops It All", SEO.next_line("OLDFILM___1")) is not None and asked[-1]["description"] == ""


def test_a_long_hit_from_before_our_first_hour_opens_nothing(setting):
    setting("LOCALIZE_AFTER_HIT_ON", "TRUE"); setting("JUDGED_ON", "TRUE"); setting("JUDGE_FROM", core.iso(NOW - 24 * H)); _film("OLD", "vid1", 60, 120_000); assert HR.waits()


@pytest.mark.parametrize("views, sent", [(1_100, [5, 0, 0, 0]), (120_000, [5, 5, 5, 5])], ids=["a small film", "a film that runs"])
def test_a_film_that_runs_goes_on_answering_its_viewers(monkeypatch, setting, views, sent):
    """Five answers in its life are gone in the first pass, before the crowd comes: a film YouTube pushed on gets up to five at each pass, up to 15 in all (it counts as pushed on only from its first day on)."""
    assert "up to 15" in core.DEFAULTS["SHORT_ANSWERS_ON"][1] and "four passes" not in core.DEFAULTS["SHORT_ANSWERS_ON"][1]
    setting("SHORT_ANSWERS_ON", "TRUE"); _film("F1", "vid1", 1, views); start = NOW - H; said, asked = [], []
    monkeypatch.setattr(LIFE, "_public", lambda: [("F1", "vid1", core.iso(start), "long")])
    monkeypatch.setattr(COM, "fetch_comments", lambda vid, n=100: [{"id": f"c{p}{i}", "author": f"@v{p}{i}", "text": f"The {w} {VERBS[p + i % 17]} everyone in the bell scene, minute {p + 1}, so clever", "likes": 1} for p in range(len(asked) + 1) for i, w in enumerate(WORDS)])
    def ask(role, system, prompt, **k):
        asked.append(1); p = 5 * (len(asked) - 1)
        return {"answers": [{"n": i + 1, "text": f"{WORDS[p + i].title()} {VERBS[p + i]} {NAMES[p + i]} before {ENDS[p + i]}"} for i in range(5)]}
    monkeypatch.setattr(M, "ask", ask); monkeypatch.setattr(PUB, "yt_reply", lambda cid, t: said.append(cid) or True); monkeypatch.setattr(GOV, "extras_allowed", lambda est, *a, **k: (True, ""))
    assert [COM.answer_viewers(start + (1 + 12.5 * k) * H) for k in range(4)] == [n for n in sent] and len(set(said)) == sum(sent)


def test_the_part_two_of_our_best_film_goes_before_every_other_idea_put_first():
    near = {"title": "a", "first": True}; two = {"title": "b", "first": True, "goes_on": "F1"}; his = {"title": "c", "source": "owner"}
    assert WORLDS.take([near, two], []) is two and WORLDS.take([near], []) is near and WORLDS.take([near, two, his], []) is his


def test_a_day_youtube_did_not_answer_does_not_end_the_follow():
    """The count of the lost day came at 16:07 and the next one at 00:07: eight hours of views are not half a day lost."""
    D = lambda d, h: dt.datetime(2027, 1, d, h, 7, tzinfo=dt.timezone.utc)
    F7._keep("F1", {"began": "2027-01-18", "days": [], "best": None, "ended": False}, D(18, 22))
    for at, n in ((D(18, 22), 6_000), (D(19, 0), 9_000), (D(20, 0), 75_000), (D(21, 16), 300_000), (D(22, 0), 350_000), (D(23, 0), 500_000)): F7._day("F1", n, at)
    d = F7._state("F1"); assert not d["ended"] and len(d["days"]) == 6 and F7.extra("F1") >= 3


def test_a_film_that_really_slows_still_ends_its_follow(monkeypatch):
    monkeypatch.setattr(F7, "_tell", lambda *a: True); D = lambda d: dt.datetime(2027, 1, d, 0, 7, tzinfo=dt.timezone.utc)
    F7._keep("F1", {"began": "2027-01-18", "days": [], "best": None, "ended": False}, D(18))
    for d, n in ((18, 6_000), (19, 60_000), (20, 80_000)): F7._day("F1", n, D(d))
    assert F7._state("F1")["ended"]
