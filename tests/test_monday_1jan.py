"""1 Jan 2027: Monday's choice. The pipeline alone orders the papers that lie ready, a film that runs gets its sister from the shelf, and a film's second Short leaves YouTube out while YouTube shows ours to nobody. Offline; the films are invented."""
import datetime as dt, json
import pytest
from whatifs import comicfilm as CF, comicidea as CI, core, handback as HB, lifetime as LIFE, longcold as LC, monday as MON, release as REL, scenecut as SC, setplan as SPL

NOW = dt.datetime(2027, 3, 17, 6, 0, tzinfo=dt.timezone.utc)      # a Wednesday
D = dt.timedelta(days=1)
WISH = {"power": "to make a whole army kneel", "justice": "to win back what was taken", "undo": "to undo one bad decision", "stays": "to be loved by someone", "survive": "to survive where nobody survived", "truth": "to make a liar tell the truth", "free": "to be free of a bad boss"}


@pytest.fixture(autouse=True)
def on(setting): setting("MONDAY_ON", "TRUE")


def paper(pid, wish, kind="POWER", age=40 * D, step="ready", world="crime", short="", **kw):
    """One paper on tab Stories; step "ready" = it lies on the shelf."""
    plan = {"title": f"What If {pid}", "wish": WISH[wish], "tell_kind": kind, "world": world, **kw.pop("plan", {})}
    d = {"id": pid, "idea": "CI" + pid, "title": plan["title"], "step": step, "plan": plan, **({"ahead": True} if step == "ready" else {}), **kw}
    SPL._row("comicfilm", pid, NOW - age, short_id=short, json=json.dumps(d))


def film(pid, wish, age, views, watched=50, begun=None, **kw):
    """One public long film of 600 seconds with its paper and its figures."""
    pub = NOW - age * D; paper(pid, wish, age=age * D, step="done", short="made: x", begun=core.iso(begun or pub - 3 * D), **kw)
    core.store().append("Specials", [{"ts": core.iso(pub), "id": pid, "kind": "setfilm", "title": pid, "format": "comic", "status": "POSTED", "yt_id": "yt" + pid, "premise": WISH[wish], "sec": 600}])
    core.store().append(LIFE.TAB, [{"yt_id": "yt" + pid, "video_key": pid, "kind": "long", "published": core.iso(pub), "marks": json.dumps({"7": [7, views]}), "days": json.dumps([[0, views, 0, views * watched / 100, 0, 0]]), "covered": 7}])


def ready(): return [p["id"] for p in MON.order(CF._ready(), NOW)]
def four(): return [(x["why"], x["wish"], x["paper"]) for x in MON.choice()["four"]]


# ------------------------------------------------------------------ the wish label
def test_every_wish_of_ours_has_a_label_and_a_paper_carries_it():
    got = {w: MON.label({"wish": w}) for w in CI.OWN_WISHES}
    assert set(got.values()) == set(MON.WISHES) and all(any(MON._hits(w).values()) for w in CI.OWN_WISHES if "forget one thing" not in w)
    assert got["to undo one bad decision"] == "undo" and got["to make a whole army kneel"] == "power" and got["to win back what was taken"] == "justice"
    SPL._row("comicidea", "CI1", NOW, title="What If You Woke Up", json=json.dumps({"state": "waiting", "title": "What If You Woke Up", "wish": WISH["truth"]}))
    p = CF._paper(CF.ideas(NOW), NOW, ahead=True); assert p["wish_label"] == "truth"


def test_a_label_that_stands_is_kept_a_follow_up_has_its_films_and_a_paper_without_a_word_goes_by_its_form():
    assert MON.label({"wish_label": "free", "plan": {"wish": WISH["truth"]}}) == "free"
    film("F1", "justice", 3, 10); assert MON.label({"plan": {"wish": "to begin", "hit": "F1"}}) == "justice"
    assert MON.label({"wish": "to begin", "form": "rise"}) == "strongest" and MON.label({}) in MON.WISHES
    assert MON.label({"wish": "to win the season", "title": "Pasta", "form": "limit"}) == "stays"      # "sea" and "past" are words, not letters


# ------------------------------------------------------------------ the choice
def shelf():
    for i, (w, k) in enumerate((("free", "POWER"), ("undo", "POWER"), ("power", "POWER"), ("survive", "DANGER"), ("justice", "POWER"), ("truth", "MIND"))): paper("P" + w, w, k, age=(30 - i) * D)


def test_the_next_four_are_two_strangers_stayed_for_one_of_another_kind_and_one_never_tried():
    film("A1", "justice", 40, 400, 70); film("A2", "power", 36, 400, 60); film("A3", "undo", 32, 400, 20); film("A4", "free", 28, 400, 10); shelf()
    MON.weekly(NOW)
    assert four() == [("strangers stayed", "justice", "Pjustice"), ("another kind", "survive", "Psurvive"), ("strangers stayed", "power", "Ppower"), ("never tried", "truth", "Ptruth")]
    assert ready() == ["Pjustice", "Psurvive", "Ppower", "Ptruth", "Pfree", "Pundo"]      # only the order: none is lost


def test_under_300_strangers_nothing_is_ranked_and_a_film_of_five_days_or_few_viewers_says_nothing():
    film("A1", "justice", 40, 150, 70); film("A2", "power", 36, 120, 60); film("A3", "undo", 5, 9000, 90); film("A4", "free", 30, 90, 90); shelf()
    got = MON.weekly(NOW); assert got["ranked"] == [] and got["strangers"] == 270 and not any(x["why"] == "strangers stayed" for x in got["four"])


def test_a_wish_few_people_saw_does_not_beat_a_proven_one_by_luck():
    assert MON.ranked([("free", 100, 330), ("justice", 5000, 320), ("undo", 5000, 100)]) == ["justice", "free", "undo"]


def test_strangers_are_those_who_do_not_follow_us_when_youtube_says_so(monkeypatch):
    film("A1", "justice", 40, 1000, 70); film("A2", "power", 36, 1000, 60)
    monkeypatch.setattr(MON, "_stay", lambda yt, pub, now: {"ytA1": (200, 100.0), "ytA2": (300, 400.0)}[yt]); assert MON.stayed(NOW) == [("justice", 200, 100.0), ("power", 300, 400.0)]


def test_the_split_is_asked_in_one_call_and_an_error_is_no_answer(monkeypatch):
    import requests
    from whatifs import publish as PUB
    seen = []; said = {"rows": [["SUBSCRIBED", 50, 400], ["UNSUBSCRIBED", 120, 240]]}
    class R:
        def json(s): return said
    monkeypatch.setattr(core, "FAKE", False); monkeypatch.setattr(PUB, "gheaders", lambda: {}); monkeypatch.setattr(requests, "get", lambda url, **k: seen.append(k["params"]) or R())
    assert MON._stay("v1", NOW - 9 * D, NOW) == (120, 120.0) and len(seen) == 1 and seen[0]["dimensions"] == "subscribedStatus" and seen[0]["filters"] == "video==v1"
    said = {"error": {"code": 400}}; assert MON._stay("v1", NOW - 9 * D, NOW) is None


def test_it_is_chosen_once_a_week_also_when_monday_was_missed():
    shelf(); assert MON.weekly(NOW) and MON.weekly(NOW) is None and MON.weekly(NOW + 4 * D) is None and MON.weekly(NOW + 5 * D)
    assert [r["id"] for r in core.store().rows("Stories") if r["kind"] == "monday"] == ["MON2027-03-15", "MON2027-03-22"]


def test_a_place_is_taken_by_its_film_and_the_next_place_comes_first():
    film("A1", "justice", 40, 400, 70); film("A2", "power", 36, 400, 60); shelf(); MON.weekly(NOW)
    SPL._row("comicfilm", "Pjustice", json=json.dumps(dict(next(d for _r, d in CF.papers() if d["id"] == "Pjustice"), step="voice", begun=core.iso(NOW + D))))
    assert [p["id"] for p in MON.order(CF._ready(), NOW + D)][:3] == ["Psurvive", "Ppower", "Pfree"]


# ------------------------------------------------------------------ the month and the row
def test_no_wish_more_than_twice_a_month_and_never_twice_in_a_row_while_another_lies_ready():
    film("A1", "power", 9, 50); film("A2", "power", 6, 50)
    for i, (n, w) in enumerate((("P1", "power"), ("P2", "undo"), ("P3", "undo"), ("P4", "stays"))): paper(n, w, age=(20 - i) * D)
    assert ready() == ["P2", "P4", "P3", "P1"]
    assert [p["id"] for p in MON.order(CF._ready(), NOW + 20 * D)] == ["P2", "P1", "P3", "P4"]      # another month: only its row counts


def test_switched_off_or_on_an_error_the_papers_keep_their_old_order(setting, monkeypatch):
    film("A1", "power", 9, 50); film("A2", "power", 6, 50); paper("P1", "power", age=20 * D); paper("P2", "undo", age=19 * D); paper("P3", "undo", age=18 * D, first=True)
    assert ready() == ["P3", "P2", "P1"]
    with pytest.MonkeyPatch.context() as m: m.setattr(MON, "_begun", lambda: 1 / 0); assert ready() == ["P3", "P1", "P2"]
    setting("MONDAY_ON", "FALSE"); assert ready() == ["P3", "P1", "P2"] and MON.weekly(NOW) is None


# ------------------------------------------------------------------ a film that runs
def ordered(fid, days=1, **kw): SPL._row("comicidea", "CIH" + fid, NOW, json=json.dumps({"state": "waiting", "title": "What If", "hit": fid, "first": True, "sister": True, "ordered": core.iso(NOW - days * D), **kw}))


def test_a_film_that_runs_gets_its_sister_from_the_shelf_in_another_world_at_once():
    film("A1", "justice", 5, 4000, world="crime"); film("A2", "undo", 3, 10); ordered("A1")
    paper("P1", "stays", age=20 * D); paper("P2", "justice", age=19 * D, world="crime"); paper("P3", "justice", age=18 * D, world="school")
    assert ready() == ["P3", "P1", "P2"]


@pytest.mark.parametrize("days,kw", [(7, {}), (1, {"goes_on": "A1"})])
def test_after_six_days_or_for_a_part_2_the_shelf_gives_no_sister(days, kw):
    # the last film is of P3's world: since 1 Jan 2027 two films of one world do not follow each other (nextpaper.order, 92be4deb), and that alone would put P3 first
    film("A1", "justice", 9, 4000); film("A2", "undo", 3, 10, world="school"); ordered("A1", days, **kw); paper("P1", "stays", age=20 * D); paper("P3", "justice", age=18 * D, world="school")
    assert ready() == ["P1", "P3"]


def test_one_sister_from_the_shelf_and_one_other_film_before_the_written_one():
    film("A1", "justice", 5, 4000); ordered("A1"); paper("P0", "justice", step="voice", age=D, begun=core.iso(NOW - D / 2))      # the shelf's sister is being made
    paper("P1", "stays", age=20 * D); paper("P3", "justice", age=18 * D, world="school"); assert ready() == ["P1", "P3"]
    paper("PS", "justice", age=D, first=True, plan={"hit": "A1", "sister": True}); assert ready() == ["P1", "PS", "P3"]


def test_a_part_2_always_goes_first():
    film("A1", "justice", 5, 4000); paper("P1", "stays", age=20 * D); paper("PT", "justice", age=D, first=True, plan={"hit": "A1", "goes_on": "A1"})
    paper("P0", "justice", step="voice", age=D, begun=core.iso(NOW - D / 2)); assert ready() == ["PT", "P1"]


# ------------------------------------------------------------------ five films under the line
def low(n=5, views=300, first=15):
    for i in range(n): film(f"L{i}", ("power", "undo", "stays", "truth", "free")[i % 5], first + 3 * i, views)


def test_five_films_of_two_weeks_under_1000_views_change_opening_cover_and_kind(monkeypatch):
    low(); shelf(); assert MON.turn() == 0 and LC.cover_fix() == {}
    MON.weekly(NOW); assert MON.turn() == 1 and LC.cover_fix() == {"zoom": 0.6} and LC.cover_fix("") == {}
    assert four()[0][0] == "another kind" and not any(x[0] == "strangers stayed" for x in four())
    SPL._row("comicidea", "CI1", NOW, title="What If You Woke Up", json=json.dumps({"state": "waiting", "title": "What If You Woke Up", "wish": WISH["truth"], "opening": "one"}))
    monkeypatch.setattr(CI, "allowed", lambda: {"opening": ["one", "two", "three"]}); assert CF._paper(CF.ideas(NOW), NOW)["plan"]["opening"] == "three"
    MON.weekly(NOW + 7 * D); assert MON.turn() == 1      # the same five films are answered once


@pytest.mark.parametrize("kw,young", [({"n": 4}, 0), ({"views": 1200}, 0), ({"first": 10}, 0), ({}, 1500)])
def test_four_films_a_seen_one_a_young_one_or_a_new_one_that_runs_changes_nothing(kw, young):
    low(**kw)
    if young: film("Y", "power", 4, young)
    MON.weekly(NOW); assert MON.turn() == 0 and LC.cover_fix() == {}


# ------------------------------------------------------------------ a film's second Short
def short(sid, age, feed, sources=True):
    core.store().append(LIFE.TAB, [{"yt_id": "yt" + sid, "video_key": sid, "kind": "short", "published": core.iso(NOW - age * D), "covered": 2, "sources": json.dumps({"SHORTS": [[0, feed, 0]]}) if sources else ""}])


@pytest.fixture
def scenes(monkeypatch):
    monkeypatch.setattr(HB, "_by_person", lambda r, ledger: r["video_key"].startswith("H")); monkeypatch.setattr(REL, "connected", lambda p: "")
    SPL._row(SC.KIND, "SF1", NOW, json=json.dumps({"made": [{"ep": "SA"}, {"ep": "SX", "failed": "x"}, {"ep": "SB"}]}))
    return lambda sid, more="": {"id": sid, "turns": "story_scene_of=SF1;story_scene=2" + more}


def test_after_five_shorts_nobody_was_shown_the_second_one_leaves_youtube_out(scenes):
    for i in range(4): short(f"S{i}", 20 - i, 3)
    assert MON.off_youtube(scenes("SB")) == ""      # four say nothing
    short("S4", 9, 0); short("H1", 8, 5000); short("S5", 1, 0, sources=False)      # a person's Short and an unread one are not counted
    assert MON.off_youtube(scenes("SB")) == MON.NOT_HERE and MON.off_youtube(scenes("SA")) == "" and MON.off_youtube(scenes("SB", ";follow_up=S1")) == "" and MON.off_youtube({"id": "SZ", "turns": ""}) == ""
    short("S6", 3, 900); assert MON.off_youtube(scenes("SB")) == ""      # one that is shown ends it


def test_without_another_place_it_goes_to_youtube_and_no_new_one_is_made(scenes, monkeypatch, setting):
    for i in range(5): short(f"S{i}", 20 - i, 3)
    assert MON.second_ok(); monkeypatch.setattr(REL, "connected", lambda p: "" if p == "youtube" else "not connected")
    assert MON.off_youtube(scenes("SB")) == "" and not MON.second_ok()
    setting("MONDAY_ON", "FALSE"); assert MON.second_ok()
