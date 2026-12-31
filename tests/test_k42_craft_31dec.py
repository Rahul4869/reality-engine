"""K42 (31 Dec 2026): what the craft skills teach, carried to whoever makes a film: the director of the flowing scenes and the writer who hears our own films' figures and comments. Offline, made-up stories only."""
import datetime as dt, json
import pytest
from whatifs import core, flowplan as FP, lifetime as LIFE, longlearn as LL, manage as MG
from whatifs.org import learning as LRN

NOW = dt.datetime(2027, 1, 20, 6, 0, tzinfo=dt.timezone.utc)
D = dt.timedelta(days=1)
# the director's order as it was at 0d22d3e7, in letters: it grows by 12 per cent at most
BEFORE = {"ORDER": 4272, "POWER": 659, "sent": 4432, "sent_power": 5091}


class _Purse:
    ep = "K42"; keep = 0.0; all_usual = 0.0; stop = 1e9; usual = 0.0; top = 0.0
    def spent(self, ep): return 0.0


class _Asked(Exception): pass


def director(power=False):
    """The system text the director of a flowing film really reads."""
    line = "Ada claps and the whole pond climbs into the air."
    words = [{"w": w, "t0": i * .4, "t1": i * .4 + .4} for i, w in enumerate(line.split())]
    clock = {"words": words, "lines": [{"first": 0, "last": len(words) - 1, "who": ""}]}
    rows = [{"n": 1, "line": 0, "who": "", "place": "pond", "say": line, "secs": 4.0}]
    seen = []
    def ask(role, prompt, system="", **k):
        seen.append(system); raise _Asked()
    with pytest.raises(Exception): FP.direct(rows, [(0.0, 4.0)], clock, _Purse(), ask, power=power)
    return seen[0]


def test_the_films_first_picture_stands_in_the_deed():
    s = director()
    assert "Scene 1, where a stranger stays or leaves" in s and "the first picture stands IN the deed" in s
    assert "a great moment's quiet run-up is the scene before" in s      # what the old line said of a height is not lost


def test_the_director_hears_who_takes_the_deed_and_what_is_hidden():
    s = director()
    assert "how whoever it happens to takes it in his own way" in s and "what hair and cloth (a moment late), things and the ground do in answer" in s
    assert "what each face shows and looks at" in s
    assert "where words hide one, the body betrays it" in s


def test_the_line_of_the_view_says_what_the_eye_must_see():
    s = director()
    assert "Close when an eye or a hand decides; wide when the size is the news, with a person or a door beside it; the mighty from below." in s and "often from the front" in s


def test_the_wielder_of_a_power_is_calm():
    assert "the strongest is the quietest" in director(power=True)
    assert "wielder" not in director()


def test_no_director_order_grows_by_more_than_twelve_per_cent():
    got = {"ORDER": len(FP.ORDER), "POWER": len(FP.POWER)}
    for key, power in (("sent", False), ("sent_power", True)):
        got[key] = len(FP.DIRECTOR + "\n\n" + FP.asked(power).replace(FP.VIEW, FP.FAVOURED % FP.SIDES[0]))
    assert got["ORDER"] <= 4900 and all(got[k] <= BEFORE[k] * 1.12 for k in BEFORE if k != "ORDER"), got      # his ruling (31 Dec): this one order holds six parts and may have 4,900 letters


# ------------------------------------------------------------------ what our own films teach
LINE_MAP = [[200.0, 238.0, 0, "still", False, "the pond climbs"], [238.0, 250.0, 1, "still", False, "the ducks look down"], [360.0, 390.0, 2, "still", False, "she lets one drop fall"]]


def curve(back=True):
    """A watching curve of a 600 s film: a sharp fall at 4:00 and, with back, a moment people play again at about 6:12."""
    return [(k / 100, 1.0 - .004 * k - (.15 if k >= 41 else 0.0) + (.08 if back and 62 <= k <= 64 else 0.0)) for k in range(1, 101)]


def test_a_moment_viewers_replayed_is_kept_with_its_line():
    got = LRN._left(curve(), 600.0, LINE_MAP)
    assert got["back"] == {"s": 360, "line": "she lets one drop fall"} and got["line"] == "the ducks look down", got
    assert "back" not in LRN._left(curve(back=False), 600.0, LINE_MAP)


def _film(fid, age, line_map=LINE_MAP):
    core.store().append("Specials", [{"ts": core.iso(NOW - age * D), "id": fid, "kind": "setfilm", "title": f"What If Pond {fid} Rose", "format": "comic", "status": "POSTED",
                                      "yt_id": "yt_" + fid, "premise": "to be looked up to", "sec": 600, "line_map": json.dumps(line_map)}])
    core.store().append(LIFE.TAB, [{"yt_id": "yt_" + fid, "video_key": fid, "kind": "long", "published": core.iso(NOW - age * D), "marks": json.dumps({"7": [7.0, 2000]}), "days": "[]", "covered": 7}])


def _read(monkeypatch, counts):
    """long_curves as the daily job runs it, one film at a time on its day 7; counts = {film id: (shares, subs, went back)}."""
    def analytics(vid, t, dur=None, end=None):
        shares, subs, back = counts[vid[3:]]
        return {"views": 2000, "shares": shares, "subs": subs, "curve": curve(back), "sources": {}}
    monkeypatch.setattr(MG, "_analytics", analytics)
    for r in core.store().rows("Specials"):
        LRN.long_curves(now=core.parse_iso(r["ts"]) + 10 * D + dt.timedelta(hours=1))


def _line(lines, fid): return next(x for x in lines if f"Pond {fid} " in x)


def test_the_writer_hears_what_was_played_again_passed_on_and_followed(monkeypatch):
    _film("SF1", 30); _film("SF2", 20)
    _read(monkeypatch, {"SF1": (60, 6, True), "SF2": (9, 40, False)})
    lines = LL._ours(NOW)
    one, two = _line(lines, "SF1"), _line(lines, "SF2")
    assert "they replayed or shared 6:00, on the line 'she lets one drop fall'" in one and "replayed" not in two, lines
    assert "passed on the most" in one and "passed on the most" not in two
    assert "most new subscribers" in two and "most new subscribers" not in one


def test_a_few_shares_or_one_counted_film_name_no_film(monkeypatch):
    assert LL._most([("A", {"views": 1000, "shares": 4}), ("B", {"views": 1000, "shares": 0})], "shares") == ""      # under MOST_LEAST
    assert LL._most([("A", {"views": 1000, "shares": 40}), ("B", {"few": 80})], "shares") == ""      # nothing to stand beside
    assert LL._most([("A", {"views": 1000, "shares": 40}), ("B", {"views": 500, "shares": 20})], "shares") == ""      # a tie
    assert LL._most([("A", {"views": 9000, "shares": 40}), ("B", {"views": 500, "shares": 20})], "shares") == "B"      # for its views, not by the heap


def test_a_hits_follow_up_hears_which_moment_was_played_again(monkeypatch):
    from whatifs import notify as NT, storyshort as ST
    monkeypatch.setattr(NT, "send", lambda *a, **k: True)
    _film("SF1", 30); _film("SF2", 20)
    _read(monkeypatch, {"SF1": (60, 6, True), "SF2": (9, 40, False)})
    for fid in ("SF1", "SF2"): assert LL.hit(fid, "yt_" + fid, 25000, NOW)
    pitches = {d["hit"]: d["pitch"] for d in (json.loads(r["json"]) for r in ST.rows(LL.IDEA))}
    assert "Viewers replayed or shared the moment of 'she lets one drop fall'" in pitches["SF1"] and "never that one" in pitches["SF1"]
    assert "replayed" not in pitches["SF2"]
