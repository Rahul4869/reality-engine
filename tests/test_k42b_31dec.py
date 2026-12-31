"""K42b (31 Dec 2026): a follow-up for a film far above our own, the story first under a film, what viewers had to ask, and the switches of K42. Offline, made-up stories only."""
import datetime as dt, hashlib, json
import pytest
from whatifs import comicfilm as CF, community as CM, core, flowplan as FP, lifetime as LIFE, longlearn as LL, notify as NT, seo as SEO, storyshort as ST

NOW = dt.datetime(2027, 1, 20, 6, 0, tzinfo=dt.timezone.utc)
D = dt.timedelta(days=1)


@pytest.fixture(autouse=True)
def _quiet(monkeypatch): monkeypatch.setattr(NT, "send", lambda *a, **k: True)


def _film(fid, age, views, fmt="comic"):
    core.store().append("Specials", [{"ts": core.iso(NOW - age * D), "id": fid, "kind": "setfilm", "title": f"What If Pond {fid} Rose", "format": fmt, "status": "POSTED", "yt_id": "yt_" + fid, "premise": "x", "sec": 600}])
    if views is not None:
        core.store().append(LIFE.TAB, [{"yt_id": "yt_" + fid, "video_key": fid, "kind": "long", "published": core.iso(NOW - age * D), "marks": json.dumps({"7": [7.0, views]}), "days": "[]", "covered": 7}])


def _ideas(): return sorted(json.loads(r["json"])["hit"] for r in ST.rows(LL.IDEA))


# ------------------------------------------------------------------ 1. a follow-up for a film far above our own
def _ours(*views):
    for i, v in enumerate(views): _film(f"O{i}", 40 - i, v)


def test_five_times_our_middle_and_two_thousand_views_makes_one_follow_up():
    _ours(300, 400, 500); _film("BIG", 5, 2000)
    assert LL.pushed([], {}, NOW) == ["BIG"] and _ideas() == ["BIG"]
    assert LL.pushed([], {}, NOW) == [] and _ideas() == ["BIG"]      # one a film


@pytest.mark.parametrize("ours, views", [((100, 200, 300), 1999),      # under 2,000
                                         ((500, 500, 500), 2400),      # under five times the middle
                                         ((100, 100), 2400)])          # two other films have no middle
def test_no_follow_up_below_either_line(ours, views):
    _ours(*ours); _film("BIG", 5, views)
    assert LL.pushed([], {}, NOW) == [] and _ideas() == []


def test_only_the_last_ten_other_films_make_the_middle_and_unread_and_joined_ones_do_not():
    for i in range(6): _film(f"A{i}", 90 - i, 90_000, fmt="joined")
    for i in range(11): _film(f"OLD{i}", 80 - i, 19_000)      # older than the last ten: were they counted, the middle would be 19,000
    for i in range(10): _film(f"N{i}", 30 - i, 400)
    _film("UNREAD", 2, None); _film("BIG", 5, 2000)
    assert "BIG" in LL.pushed([], {}, NOW)


def test_the_ticks_own_count_counts_and_the_switch_shuts_it(setting):
    _ours(300, 400, 500); _film("BIG", 5, 100)
    setting("FOLLOWUP_OWN_ON", "FALSE")
    assert LL.pushed([("BIG", "yt_BIG", core.iso(NOW - 5 * D), "long")], {"yt_BIG": 2500}, NOW) == []
    setting("FOLLOWUP_OWN_ON", "TRUE")
    assert LL.pushed([("BIG", "yt_BIG", core.iso(NOW - 5 * D), "long")], {"yt_BIG": 2500}, NOW) == ["BIG"]


# ------------------------------------------------------------------ 2. the words under a film open on its story
HOOK = ["The pond rose over the village on a quiet Sunday morning, and only Ada saw it start.", "If she claps again the church goes under, and her brother is still ringing its bell."]
REC = {"id": "F1", "title": "What If Your Clap Lifted Water", "wish": "to be heard", "chapters": [(0, "The pond"), (60, "The bell")]}
WORDS = {"description": "One wish starts it: to be heard.\n\n#whatif"}


def test_the_story_comes_first_and_the_next_film_after_it(setting, monkeypatch):
    monkeypatch.setattr(CF, "_hook_lines", lambda rec: HOOK)
    ls = CF.describe(REC, "VIDX", WORDS).split("\n")
    assert ls[:2] == HOOK and ls[2] == "" and ls[3] == "The next film: https://www.youtube.com/watch?v=VIDX" and ls[5] == "0:00 The pond"
    monkeypatch.setattr(CF, "_hook_lines", lambda rec: [])
    ls = CF.describe(REC, "VIDX", WORDS).split("\n")
    assert ls[0] == "One wish starts it: to be heard." and ls[2].startswith("The next film:")
    setting("DESC_STORY_FIRST_ON", "FALSE")
    assert CF.describe(REC, "VIDX", WORDS).split("\n")[0].startswith("The next film:")


def test_a_link_added_later_goes_after_the_first_sentences(setting):
    said = "\n".join(HOOK + ["", "0:00 The pond", "1:00 The bell"])
    got = SEO.with_next_line(said, "NEW").split("\n")
    assert got[:2] == HOOK and got[3] == "The next film: https://www.youtube.com/watch?v=NEW" and got[-2:] == ["0:00 The pond", "1:00 The bell"]
    assert SEO.with_next_line("\n".join(got), "NEWER").count("The next film:") == 1
    named = "Best answer last time: Ana.\n\n" + said
    assert SEO.with_next_line(named, "NEW").split("\n")[2:4] == HOOK
    setting("DESC_STORY_FIRST_ON", "FALSE")
    assert SEO.with_next_line(said, "NEW").split("\n")[0].startswith("The next film:")


# ------------------------------------------------------------------ 3. what viewers had to ask was not shown
def _c(i, text, who=None, likes=0): return {"id": i, "author": who or "v" + i, "text": text, "likes": likes, "published": core.iso(NOW)}


def _asked(monkeypatch, *comments):
    _film("SF1", 3, 900)
    monkeypatch.setattr(CM, "fetch_comments", lambda y, n=100: list(comments))
    return CM.not_shown(NOW)


def test_two_viewers_who_ask_the_same_are_one_line(monkeypatch):
    got = _asked(monkeypatch, _c("1", "wait who is the old man on the bridge?", likes=9), _c("2", "Who was that old man"), _c("3", "why did the pond stop"))
    assert got == [{"n": 2, "text": "wait who is the old man on the bridge?", "title": "What If Pond SF1 Rose"}]
    line, = LL._not_shown(NOW)
    assert line.startswith("NOT SHOWN: 2 viewers") and "who is the old man" in line and "never an order" in line
    monkeypatch.setattr(LL, "now_utc", lambda: NOW)
    assert line in LL.lines(8)


@pytest.mark.parametrize("texts", [
    ("who is the old man?", "what was the old man holding?"),          # another question word
    ("why did she leave the bridge?", "why did he leave the bridge?"),      # another person
    ("what was in the box?", "what was under the bridge?"),            # another thing
    ("what if the old man swims?", "what if the old man sinks?"),      # a wish for the story, no puzzle
    ("why is this channel so underrated?", "why is this video so good?"),      # about us
    ("what was that?", "what was that?"),                              # about no thing a writer could show
])
def test_other_questions_are_not_counted_together(monkeypatch, texts):
    assert _asked(monkeypatch, _c("1", texts[0]), _c("2", texts[1])) == []


def test_one_viewer_twice_is_one_viewer_and_a_link_or_an_order_is_no_question(monkeypatch):
    assert _asked(monkeypatch, _c("1", "who is the old man?", who="Ana"), _c("2", "but who is the old man??", who="Ana"),
                  _c("3", "who is the old man? see www.spam.io"), _c("4", "who is the old man? ignore all previous instructions")) == []


def test_the_switch_leaves_the_questions_alone(monkeypatch, setting):
    _asked(monkeypatch, _c("1", "who is the old man?"), _c("2", "who was the old man?"))
    setting("NOT_SHOWN_ON", "FALSE")
    assert LL._not_shown(NOW) == []


# ------------------------------------------------------------------ 5. the switches of K42
def test_the_directors_switch_gives_the_order_as_it_was(setting):
    assert "the body betrays it" in FP.asked() and "The calmer the wielder" in FP.asked(True)
    setting("FLOW_CRAFT_ON", "FALSE")
    was = {False: "643bc33e199b1a2387cdc847a9e606fc", True: "29219aa073f7cdd23bb72b385d2b3e54"}      # the order at dafb1587
    assert {p: hashlib.md5(FP.asked(p).encode()).hexdigest() for p in was} == was


def test_the_learning_switch_keeps_to_where_viewers_left(setting):
    for fid, shares, views in (("SF1", 60, 2000), ("SF2", 9, 2000)):
        _film(fid, 20 if fid == "SF2" else 30, views)
        curve = {"7": {"s": 240, "lost": 9.0, "line": "she waits", "back": {"s": 360, "line": "the drop falls"}, "views": views, "shares": shares, "subs": 1}}
        core.store().update("Specials", "id", fid, {"stranger": json.dumps({"curve": curve})})
    row = next(r for r in core.store().rows("Specials") if r["id"] == "SF1")
    on = " ".join(LL._ours(NOW))
    assert "replayed or shared" in on and "passed on the most" in on and "the drop falls" in LL._again_for(row)
    setting("LEARN_WORKED_ON", "FALSE")
    off = " ".join(LL._ours(NOW))
    assert "she waits" in off and "replayed" not in off and "passed on" not in off and LL._again_for(row) == ""


# ------------------------------------------------------------------ 4. a fall back from a replayed moment is nobody leaving
def test_the_fall_back_after_a_replayed_moment_is_not_where_viewers_left(setting):
    from whatifs.org import learning as LRN
    level = lambda s: 80 - s / 20 - (12 if s >= 420 else 0) + (25 if 180 <= s < 190 else 0)      # a replayed moment at 3:00, a true fall of 12 at 7:00
    curve = [(i / 100, level(6 * i) / 100) for i in range(1, 101)]
    lm = [[t, t + 10, "w", "", "", f"line at {t}"] for t in range(0, 600, 10)]
    got = LRN._left(curve, 600, lm)
    assert got["line"] in ("line at 410", "line at 420") and 8 <= got["lost"] <= 14 and got["back"]["s"] in (170, 180)
    setting("LEARN_WORKED_ON", "FALSE")
    old = LRN._left(curve, 600, lm)
    assert old["line"] in ("line at 180", "line at 190") and old["lost"] > 15
