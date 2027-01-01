"""26 Dec 2026: what watches a film after posting knows the LONG story film (a row of tab Specials of kind setfilm): its own kind, the three lines, where viewers left, the next idea of a hit,
comments, a clock of its own and the lines its writer reads. A Short's path gives what it gave before."""
import datetime as dt, json
import pytest, time_machine
from whatifs import core, brain as BR, breakout as BRK, community as CM, lifetime as LIFE, manage as MG, notify as NT, silence as SIL, turns as TURN
from whatifs.org import learning as LRN

NOW = dt.datetime(2027, 1, 20, 6, 0, tzinfo=dt.timezone.utc)
D, H = dt.timedelta(days=1), dt.timedelta(hours=1)


def _film(fid, age, title="What If You Waved At Every Bus For Ten Years", now=NOW, fmt="comic", status="POSTED", **kw):
    core.store().append("Specials", [dict({"ts": core.iso(now - age), "id": fid, "kind": "setfilm", "title": title, "format": fmt, "status": status, "yt_id": "yt_" + fid, "premise": "to be noticed", "sec": 600}, **kw)])

def _short(sid, age, now=NOW):
    core.store().append("Specials", [{"ts": core.iso(now - age), "id": sid, "kind": "short", "title": "What if the Moon left?", "format": "D", "status": "POSTED", "yt_id": "yt_" + sid, "premise": "the Moon", "sec": 40}])

def _life(fid, views, age=3 * D, kind="long"):
    core.store().append(LIFE.TAB, [{"yt_id": "yt_" + fid, "video_key": fid, "kind": kind, "published": core.iso(NOW - age), "marks": json.dumps({"3": [3.0, views]}), "days": "[]", "covered": 3}])

def _rows(tab, **kw): return [r for r in core.store().rows(tab) if all(r.get(k) == v for k, v in kw.items())]
def _ideas(): return _rows("Stories", kind="comicidea")
def _hit_cards(): return _rows("Owner_Actions", kind="breakout")

def _monitor(monkeypatch, views):
    monkeypatch.setattr(BRK, "_views", lambda ids: {y: views.get(y, 0) for y in ids})
    with time_machine.travel(NOW, tick=False): return BRK.monitor(NOW)


@pytest.fixture(autouse=True)
def quiet(monkeypatch):
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    from whatifs import publish as PUB
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)


# ------------------------------------------------------------------ rows 45, 46, 50: a long film is "long"
def test_a_long_film_is_read_as_a_long_video_and_a_short_as_a_short(monkeypatch):
    _film("SF1", 30 * H); _short("SH1", 30 * H)
    _monitor(monkeypatch, {"yt_SF1": 1200, "yt_SH1": 300})
    assert {r["video_key"]: r["kind"] for r in _rows("Monitor48")} == {"SF1": "long", "SH1": "short"}
    assert {r["video_key"]: r["kind"] for r in _rows("Snapshots")} == {"SF1": "long", "SH1": "short"}


def test_a_long_film_stands_in_no_lesson_of_the_shorts(monkeypatch):
    _film("SF1", 5 * D); _short("SH1", 5 * D)
    monkeypatch.setattr(BR, "_short_metrics", lambda y, t, now=None: {"views": 100, "engaged_views": 50, "avg_view_pct": 50.0, "shares": 0, "subs": 0, "days": 3, "first_json": "{}"})
    BR.ingest_shorts(NOW)
    assert [r["video_key"] for r in _rows("Video_Features")] == ["SH1"]
    assert [r["episode_id"] for r in _rows("Analytics")] == ["SH1"]


# ------------------------------------------------------------------ rows 51, 52: the three lines
def test_the_three_lines_hold_for_a_long_film_as_for_a_short():
    pub = core.iso(NOW - 3 * D)
    for kind in ("short", "long"):
        assert [LIFE.judged(v, pub, kind) for v in (400, 899, 900, 1499, 1500, 1700)] == ["untested", "untested", "tested", "tested", "passed", "passed"], kind
        assert LIFE.step({"2": [2.0, 400]}, [], 3, 2.5, kind=kind)["step"] == 1 and LIFE.step({"2": [2.0, 1700]}, [], 3, 2.5, kind=kind)["step"] == 3


# ------------------------------------------------------------------ row 47: where viewers left
CURVE = [(k / 100, 1.0 - 0.002 * k - (0.2 if k >= 41 else 0.0)) for k in range(1, 101)]      # one sharp fall between 40 and 41 per cent: second 240 to 246 of 600
LINE_MAP = json.dumps([[200.0, 238.0, 0, "still", False, "you wait at the stop"], [238.0, 250.0, 1, "still", False, "then the bus does not stop"], [250.0, 300.0, 2, "still", False, "you walk home"]])

def _analytics(monkeypatch, views=2000):
    asked = []
    monkeypatch.setattr(MG, "_analytics", lambda vid, t, dur=None, end=None: asked.append((vid, round((end - t).total_seconds() / 86400))) or {"views": views, "curve": CURVE, "sources": {}})
    return asked


def test_the_curve_of_a_long_film_is_pulled_on_day_3_and_day_7_and_tied_to_its_line(monkeypatch):
    asked = _analytics(monkeypatch); _film("SF1", 6 * D + H, line_map=LINE_MAP); _short("SH1", 6 * D + H)
    assert LRN.long_curves(now=NOW) == 1 and LRN.long_curves(now=NOW) == 0 and asked == [("yt_SF1", 3)]
    c = json.loads(_rows("Specials", id="SF1")[0]["stranger"])["curve"]["3"]
    assert c["line"] == "then the bus does not stop" and c["s"] == 238 and c["lost"] > 19, c
    assert _rows("Line_Marks") == []
    assert LRN.long_curves(now=NOW + 4 * D) == 1 and asked[-1] == ("yt_SF1", 7)
    assert any(r["mark"] == "lost" and "the bus does not stop" in r["text"] for r in _rows("Line_Marks", yt_id="yt_SF1"))


def test_without_a_line_map_the_seconds_alone_are_kept_and_the_week_memo_says_them(monkeypatch):
    _analytics(monkeypatch); _film("SF1", 10 * D + H, line_map='{"shots": [], "chapters": []}')
    LRN.long_curves(now=NOW)
    c = json.loads(_rows("Specials", id="SF1")[0]["stranger"])["curve"]["7"]
    assert c["line"] == "" and c["s"] == 240 and _rows("Line_Marks") == [], c
    assert LRN.teach_lines("yt_SF1") == ["most viewers left at 4:00 (20.2 of 100); no line of the script is tied to it"]
    core.store().append("Monitor48", [{"yt_id": "yt_SF1", "video_key": "SF1", "kind": "long", "published": core.iso(NOW - 10 * D - H)}])
    monkeypatch.setattr(BR, "_short_days", lambda y, t, now: [{"i": i, "views": 100, "engaged": 50, "avp": 40.0, "shares": 0, "subs": 0} for i in range(7)])
    assert LRN.windows(now=NOW)["written"] >= 1
    memo = next(r for r in _rows("Memos") if "perf|yt_SF1|7d" in str(r))
    assert "most viewers left at 4:00" in str(memo) and "not pulled in time" not in str(memo)


def test_too_few_views_name_no_line(monkeypatch):
    _analytics(monkeypatch, views=120); _film("SF1", 6 * D + H, line_map=LINE_MAP)
    LRN.long_curves(now=NOW)
    assert json.loads(_rows("Specials", id="SF1")[0]["stranger"])["curve"]["3"]["few"] == 120


# ------------------------------------------------------------------ row 16: a hit
def _paper(fid):
    core.store().append("Stories", [{"ts": core.iso(NOW - 9 * D), "kind": "comicfilm", "id": fid, "short_id": "done", "json": json.dumps({"plan": {"title": "T", "wish": "to be noticed", "engine": "practice", "opening": "thing"}})}])


def test_a_long_hit_at_48_hours_writes_one_idea_that_stands_first_and_orders_nothing(monkeypatch):
    """K30 4d changed the pinned title (it ended ", Part Two"): the follow-up is a new story, and whoever never saw the first reads its title alone."""
    _film("SF1", 50 * H); _paper("SF1")
    core.store().append("Stories", [{"ts": core.iso(NOW - 20 * D), "kind": "comicidea", "id": "CIold", "title": "What If You Kept Every Receipt", "json": '{"state":"waiting"}'}])
    _monitor(monkeypatch, {"yt_SF1": 4000}); _monitor(monkeypatch, {"yt_SF1": 30000})
    new, = [r for r in _ideas() if r["id"] != "CIold"]; d = json.loads(new["json"])
    assert new["ts"] < core.iso(NOW - 20 * D) and d["state"] == "waiting" and d["hit"] == "SF1" and d["wish"] == "to be noticed" and d["engine"] == "practice"
    assert new["title"] == d["title"] == "What If You Waved At Every Bus For Ten Years Again" and "BIGGER" in d["pitch"]
    card, = _hit_cards(); assert "taking off" in card["text"] and "yt_SF1" in card["text"] and "Look once today in the Studio app, Content: does this film say Restrictions or Claims?" in card["text"]
    assert _rows("Breakout_Queue") == [] and _rows("Cost_Log") == []


@pytest.mark.parametrize("views", [600, 899])
def test_under_900_is_never_a_hit_even_far_above_the_usual(monkeypatch, views):
    for i in range(3): core.store().append("Monitor48", [{"yt_id": f"o{i}", "video_key": f"O{i}", "kind": "long", "published": core.iso(NOW - 30 * D), "v48": 40}])
    _film("SF1", 50 * H)
    assert _monitor(monkeypatch, {"yt_SF1": views}) == [] and _ideas() == [] and _hit_cards() == []


def test_twenty_thousand_views_at_any_age_is_a_hit_and_a_joined_film_is_none(monkeypatch):
    _film("SF1", 30 * D); _film("SJ1", 30 * D, fmt="joined"); _life("SF1", 21000, age=30 * D); _life("SJ1", 50000, age=30 * D)
    _monitor(monkeypatch, {})
    _monitor(monkeypatch, {})
    assert [json.loads(r["json"])["hit"] for r in _ideas()] == ["SF1"] and len(_hit_cards()) == 1


# ------------------------------------------------------------------ row 55: comments
def _comments(monkeypatch, by):
    monkeypatch.setattr(CM, "fetch_comments", lambda y: [dict(c) for c in by.get(y, [])])

def _comment(i, text, likes=3): return {"id": i, "author": "a" + i, "text": text, "likes": likes, "mine": False}


def test_comments_under_a_long_film_are_read(monkeypatch):
    _film("SF1", 3 * D); _short("SH1", 3 * D)
    _comments(monkeypatch, {"yt_SF1": [_comment("c1", "I wanted the bus driver to wave back at the end", 9)], "yt_SH1": [_comment("c2", "that moon really should stay where it is", 2)]})
    assert [c["text"] for c in CM.viewers_said(NOW)] == ["that moon really should stay where it is"]      # the Short's writer hears what it heard before
    assert [c["text"] for c in CM.viewers_said(NOW, kinds=("long",))] == ["I wanted the bus driver to wave back at the end"]


def test_comments_under_a_long_film_are_answered_by_the_same_rules(monkeypatch, setting):
    from whatifs import governor as G, drift as DR, models as M, publish as PUB
    setting("SHORT_ANSWERS_ON", "TRUE"); _film("SF1", 20 * H); seen = []
    _comments(monkeypatch, {"yt_SF1": [_comment("c1", "that bus driver surely knew what he was doing", 9)]})
    monkeypatch.setattr(DR, "yt_allowed", lambda *a: True); monkeypatch.setattr(G, "extras_allowed", lambda *a, **k: (True, ""))
    monkeypatch.setattr(M, "ask", lambda task, system, user, **k: seen.append(system) or {"answers": [{"n": 1, "text": "He had clearly been practising that stare for years."}]})
    monkeypatch.setattr(PUB, "yt_reply", lambda *a, **k: "r1", raising=False)
    CM.answer_viewers(NOW)
    assert len(seen) == 1 and "a long animated film" in seen[0] and [r for r in _rows("Comment_Queue", comment_id="c1") if r["episode_id"] == "SF1"]


# ------------------------------------------------------------------ row 56: the long films' own clock
def _cards(): return _rows("Owner_Actions", dedupe_key=SIL.LONG_KEY)

def _clock(t):
    with time_machine.travel(t, tick=False): return SIL.long_tick(t)


def test_four_days_without_a_long_film_are_one_line_not_repeated_within_three(setting):
    setting("COMIC_ON", "TRUE"); setting("STORY_ON", "TRUE")
    assert [_clock(NOW), _clock(NOW + 4 * D), _clock(NOW + 4 * D + H)] == ["in time", "in time", "sent"]
    card, = _cards(); assert card["text"].startswith("No long film has gone public since ") and "no idea for a long film waits" in card["text"], card["text"]
    assert [_clock(NOW + 5 * D), _clock(NOW + 7 * D)] == ["told", "told"] and len(_cards()) == 1
    assert _clock(NOW + 7 * D + 2 * H) == "sent"
    _film("SF1", -8 * D)      # public at NOW + 8 days
    assert _clock(NOW + 8 * D + H) == "in time" and [r for r in _cards() if r["status"] == "OPEN"] == []


def test_the_long_clock_is_quiet_while_paused_or_while_no_long_film_may_start(setting):
    setting("STORY_ON", "TRUE")
    assert _clock(NOW) == "quiet" and _clock(NOW + 9 * D) == "quiet" and _cards() == []
    setting("COMIC_ON", "TRUE")
    with time_machine.travel(NOW + 30 * D, tick=False): assert SIL.long_tick(NOW + 30 * D, quiet=True) == "quiet"
    assert _clock(NOW + 40 * D) == "in time" and _cards() == []      # counted anew


def test_the_tick_asks_the_long_clock(monkeypatch, setting):
    asked = []; monkeypatch.setattr(SIL, "long_tick", lambda now, quiet=False: asked.append(quiet))
    setting("SILENCE_DAYS", "3"); SIL.tick(NOW, paused=True); SIL.tick(NOW)
    assert asked == [True, False]


# ------------------------------------------------------------------ row 54: the turn
def test_five_small_long_films_change_what_the_writer_is_told(setting):
    for i in range(5): _film(f"SF{i}", (30 - i) * D, premise=f"wish number {i}"); _life(f"SF{i}", 200, age=(30 - i) * D)
    assert TURN._kind(NOW) == "kind"
    line = TURN._said()["long_line"]
    assert "Open this one another way" in line and "wish number 4" in line, line
    said, = [r["text"] for r in _rows("Owner_Actions", kind="plan_turn")]
    assert "told to open them with" in said and "kinds in the story's plan" not in said, said


# ------------------------------------------------------------------ rows 31, 32: what the writer reads
def test_no_rows_no_lines():
    from whatifs import longlearn as LL
    assert LL.lines() == []


def test_a_lesson_is_the_same_lesson_tomorrow_whatever_its_views(monkeypatch):
    """What a waiting paper is mended by: where our own films lost their viewers and the turn; no figure that moves from day to day makes it new, no stranger's word is in it."""
    from whatifs import longlearn as LL
    assert LL.lessons() == []
    _film("SF1", 5 * D, stranger=json.dumps({"curve": {"7": {"s": 238, "lost": 20.0, "line": "then the bus does not stop"}}})); _life("SF1", 640, age=5 * D); _film("SF2", 4 * D, stranger=json.dumps({"curve": {"3": {"few": 12}}}))
    _comments(monkeypatch, {"yt_SF1": [_comment("c1", "I wanted the driver to wave back at the end", 9)]}); TURN._keep("long_line", "THE TURN: open it another way. Start from another wish than theirs (tea).")
    with time_machine.travel(NOW, tick=False): got = LL.lessons()
    with time_machine.travel(NOW + 2 * D, tick=False): later = LL.lessons()
    text = " ".join(t for _k, t in got); assert got == later and len(got) == 2 and "3:58" in text and "bus does not stop" in text and "open it another way" in text and "another wish" not in text and "wave back" not in text and "640" not in text, got


def test_the_writer_reads_our_films_the_turn_the_comments_and_the_long_hits_of_others(monkeypatch):
    from whatifs import longlearn as LL
    _film("SF1", 5 * D, stranger=json.dumps({"curve": {"7": {"s": 238, "lost": 20.0, "line": "then the bus does not stop"}}})); _life("SF1", 640, age=5 * D)
    _comments(monkeypatch, {"yt_SF1": [_comment("c1", "I wanted the driver to wave back at the end", 9), _comment("c3", "@someone call me on this please", 50)]})
    TURN._keep("long_line", "THE TURN: open it another way.")
    core.store().append("Demand_Signals", [{"ts": core.iso(NOW), "video_id": "v1", "title": "I Saved Every Coin For A Year", "views": 2000000, "published": "2027-01-18"},
                                           {"ts": core.iso(NOW), "video_id": "v2", "title": "A small channel's short", "views": 3000000, "published": "2027-01-19"}])
    core.store().append("Small_Watch", [{"video_id": "v2"}])
    with time_machine.travel(NOW, tick=False): got = LL.lines()
    text = "\n".join(got)
    assert "640 views, under 900" in got[0] and "left at 3:58, on the line 'then the bus does not stop'" in got[0], got
    assert "THE TURN" in text and "wave back" in text and "@someone" not in text and "Every Coin" in text and "small channel" not in text
    assert len(LL.lines(n=2)) == 2
    monkeypatch.setattr(CM, "viewers_said", lambda *a, **k: 1 / 0)
    with time_machine.travel(NOW, tick=False): assert len(LL.lines()) == len(got) - 1
