"""K68 (1 Jan 2027): who moved each second of a painted film (the rented machine, a bought clip, our own movement, a neighbour's clip, a still), laid over where its viewers left; after
three films with a curve the writer reads one plain fact. An invented film of 20 scenes; no story text, every example made up."""
import json
import pytest
from whatifs import core, longlearn as LL, movers as MV, paintalive as PA, whomoved as WM
from whatifs.org import learning as LRN
from tests.test_longlearn_26dec import CURVE, D, H, NOW, _analytics, _film, _rows, quiet      # noqa: F401 (quiet: the mail of that file stays shut here too)

NEXT = "clip_longcat_wide_5s"      # a bought maker of cell MOVERS
PAPER = {"id": "F", "great_sold": {str(k): ["words"] for k in (1, 6, 11, 16)}}      # the film's paper: what it handed to the seller


def _view(secs, pic):
    return {"w": 1920, "h": 1080, "fps": 30, "secs": secs, "layers": [{"pic": f"fields/{pic}.png", "near": 0, "fields": [], "size": 1.06}], "cam": {"push": [1, 1]}, "sweep": [], "sparks": [], "shut": [[0, 0]], "hits": []}


def _twenty(gap_after=None, cut=True, drawn=()):
    """20 scenes of 3 s: every fifth has no clip (a neighbour tells it), every fifth from the second a bought clip, the first of each five slowed to 0.8 by a short clip."""
    plans, shots, views, t = [], [], {}, 0.0
    for k in range(20):
        x = _view(3.0, f"s{k}"); x["layers"] += [{"piece": "dust", "at": [.5, .9]}] if k in drawn else []; plans.append(x); shots.append({"t0": t, "t1": t + 3.0}); t += 3.0 + (1.0 if k == gap_after else 0.0)
        if k % 5 == 4: continue
        views[PA.name_of(x)] = {"pic": f"fields/alive_{k}.mp4", "secs": 5.0 if k % 5 else 2.4, "head": 0.0, "still": f"fields/alive_{k}.png"}
    return {"lines": [], "painted": {"plans": plans, "shots": shots, "alive": {"views": views, **({"cut": True} if cut else {})}}}, t


# ------------------------------------------------------------------ (a) the list
def test_the_list_of_twenty_scenes_adds_up_to_the_film():
    s, length = _twenty(); rows = WM.of_script(s, {"seconds": length}, PAPER)
    assert length == 60.0 and abs(sum(r["to"] - r["from"] for r in rows) - length) <= WM.LENGTH_S and rows[0]["from"] == 0.0 and rows[-1]["to"] == 60.0
    assert all(abs(a["to"] - b["from"]) <= WM.JOIN_S for a, b in zip(rows, rows[1:])) and sorted({r["scene"] for r in rows}) == list(range(1, 21))
    by = {r["scene"]: r["by"] for r in rows}
    assert [by[n] for n in (1, 2, 3, 5)] == ["machine", "bought", "machine", "neighbour"] and [r["speed"] for r in rows if r["scene"] == 1] == [0.8]


def test_a_neighbours_clip_is_counted():
    s, length = _twenty(); rows = WM.of_script(s, {"seconds": length}, PAPER)
    told = sorted({r["scene"] for r in rows if r["by"] == "neighbour"}); assert told == [5, 10, 15, 20]
    assert WM.against(rows, CURVE, length)["neighbour"] == 4
    s, _l = _twenty(cut=False, drawn=(9,)); rows = WM.of_script(s, {"seconds": length}, PAPER)      # before the last day nothing is told by a neighbour: a painting stands, or only what is drawn on it moves
    by = {r["scene"]: r["by"] for r in rows}; assert not any(r["by"] == "neighbour" for r in rows) and (by[5], by[10]) == ("still", "drawn")


def test_a_gap_is_an_error_and_never_filled_in():
    s, length = _twenty(gap_after=9)      # scene 11 stands a second after scene 10 has ended: nobody moved that second
    with pytest.raises(WM.Gap, match="a gap from second 30.00 to 31.00"): WM.of_script(s, {"seconds": length}, PAPER)
    s, _l = _twenty()
    with pytest.raises(WM.Gap, match="the film at 61.00"): WM.of_script(s, {"seconds": 61.0})      # the film is longer than its scenes
    with pytest.raises(WM.Gap): WM.whole([{"from": 0, "to": 2, "scene": 1, "by": "machine"}, {"from": 2.5, "to": 4, "scene": 2, "by": "still"}], 4.0)
    with pytest.raises(WM.Gap): WM.whole([{"from": 0, "to": 2, "scene": 1, "by": "a friend"}], 2.0)
    assert WM.whole([{"from": 0, "to": 2, "scene": 1, "by": "machine"}, {"from": 2.04, "to": 4.1, "scene": 2, "by": "still"}], 4.0)[-1]["to"] == 4.1      # within JOIN_S and LENGTH_S
    d = json.loads(WM.stamp('{"curve": {"3": {"s": 1}}}', _twenty(gap_after=3)[0], {"seconds": 61.0}))
    assert d["curve"] == {"3": {"s": 1}} and "gap" in d["moved"]["error"] and "rows" not in d["moved"]      # the error is kept as what it is, beside the numbers that were there


def test_a_kept_clip_says_who_made_it():
    clip = lambda k, **more: {"pic": f"fields/alive_{k}.mp4", **more}
    assert [MV.mover(c, PAPER) for c in (clip(1), clip(2), clip(1, soft=True), clip(1, by="own"), clip(1, by=NEXT), {}, None)] == ["bought", "machine", "machine", "own", NEXT, "unknown", "unknown"]
    assert MV.mover(clip(1)) == "unknown" and MV.mover(clip(1), {"id": "F"}) == "machine" and MV.mover(clip(1), {**PAPER, "great_lost": ["1"]}) == "machine"      # no paper to ask; nothing sold; sold, billed and never brought
    assert all(WM.called(m) for m in ("bought", "machine", "own", NEXT, "unknown")) and NEXT in WM.called(NEXT) and not WM.called("a friend")


def test_a_bought_maker_of_the_cell_stands_in_the_fact_by_its_name():
    line = WM.fact([WM.against(WM.whole([{"from": 0, "to": 240, "scene": 1, "by": "machine"}, {"from": 240, "to": 246, "scene": 2, "by": NEXT}, {"from": 246, "to": 600, "scene": 3, "by": "machine"}], 600), CURVE, 600)] * 3)
    assert f"seconds moved by a bought clip ({NEXT}) lost viewers" in line


def test_an_ordered_film_keeps_who_made_each_clip(purse, tmp_path):
    p = {"id": "F"}; got = PA.order(p, _scenes(tmp_path), str(tmp_path), take=_took(tmp_path), ask=_eye(), room=1.85)
    assert sorted(MV.mover(c, p) for c in list(got["pics"].values()) + list(got["views"].values())) == ["bought"] * 3 + ["machine"] * 2


# ------------------------------------------------------------------ (d) kept with the film's numbers
def test_the_list_is_kept_in_the_films_row_and_read_back():
    s, length = _twenty(); rows = WM.of_script(s, {"seconds": length}, PAPER)
    core.store().append("Specials", [{"id": "SF1", "kind": "setfilm", "stranger": WM.stamp("", s, {"seconds": length}, PAPER)}])
    row, k = WM.film_rows("SF1")
    assert WM.unpacked(k) == rows and k["s"] == 60.0 and len(row["stranger"]) < 45000
    from tools import who_moved as TW
    assert TW.main(["SF1"]) == 0 and TW.main(["none"]) == 1


# ------------------------------------------------------------------ (b) laid over the stay curve
def _rows_600(told=(240.0, 246.0)):
    """A 600 s film: our own machine, and a neighbour's clip exactly where the curve falls."""
    a, b = told
    return WM.whole([{"from": 0, "to": a, "scene": 1, "by": "machine"}, {"from": a, "to": b, "scene": 2, "by": "neighbour"}, {"from": b, "to": 600, "scene": 3, "by": "machine", "speed": 0.7}], 600)


def test_where_viewers_left_is_said_by_mover_against_the_films_middle():
    got = WM.against(_rows_600(), CURVE, 600)
    assert got["by"]["neighbour"]["x"] > 10 and 0.9 <= got["by"]["machine"]["x"] <= 1.1 and got["slow"] == 1 and got["neighbour"] == 1 and got["scenes"] == 3
    assert WM.against(_rows_600(), [], 600) == {} and WM.against([], CURVE, 600) == {}      # no curve, no list: nothing


def test_the_openings_own_fall_is_laid_over_nobody():
    """The bought clips stand in the openings, where every film falls the most: that fall is not theirs."""
    curve = [(k / 100, 1.0 - 0.06 * min(k, 5) - 0.002 * k) for k in range(1, 101)]
    got = WM.against(WM.whole([{"from": 0, "to": 30, "scene": 1, "by": "bought"}, {"from": 30, "to": 300, "scene": 2, "by": "machine"}, {"from": 300, "to": 310, "scene": 3, "by": "bought"}, {"from": 310, "to": 600, "scene": 4, "by": "machine"}], 600), curve, 600)
    assert got["by"]["bought"] == {"loss": got["film"], "x": 1.0, "s": 10}


def test_a_list_that_cannot_be_read_never_costs_the_curve():
    assert WM.read_curve({"stranger": json.dumps({"moved": {"rows": [[1, 2]]}})}, CURVE, 600) == {} and WM.read_curve({"stranger": "no json"}, CURVE, 600) == {} and WM.read_curve({}, None, 0) == {}


# ------------------------------------------------------------------ (c) one plain fact
def test_two_films_say_nothing_three_say_one_line_and_no_curve_no_line():
    one = WM.against(_rows_600(), CURVE, 600)
    assert WM.fact([one, one]) == "" and WM.fact([one, one, {}]) == ""
    line = WM.fact([one, one, one])
    assert line.startswith("WHO MOVED THE PICTURE") and "a neighbour's clip lost viewers" in line and "times as fast as" in line and "never an order" in line and line.isascii()
    assert not any(w in line.lower() for w in ("never use", "do not", "don't", "must", "ban"))      # a fact, never an order, never a ban
    assert WM.lines([{"stranger": json.dumps({"moved": WM.packed(_rows_600(), 600)})}] * 3) == []      # three films without a curve: no line


def test_the_day_7_curve_lays_the_list_over_it_and_the_writer_reads_one_line_from_three_films(monkeypatch):
    _analytics(monkeypatch)
    for k in range(3): _film(f"SF{k}", 10 * D + H, stranger=json.dumps({"moved": WM.packed(_rows_600(), 600)}))
    assert WM.lines() == []      # the lists are kept, no curve is read yet
    LRN.long_curves(now=NOW)
    for k in range(3):
        d = json.loads(_rows("Specials", id=f"SF{k}")[0]["stranger"])
        assert d["moved"]["loss"]["by"]["neighbour"]["x"] > 10 and d["moved"]["rows"] and d["curve"]["7"]
    said = [l for l in LL.lines(n=20) if l.startswith("WHO MOVED")]
    assert len(said) == 1 and "a neighbour's clip" in said[0]


def test_two_films_with_a_curve_give_the_writer_no_line(monkeypatch):
    _analytics(monkeypatch)
    for k in range(2): _film(f"SF{k}", 10 * D + H, stranger=json.dumps({"moved": WM.packed(_rows_600(), 600)}))
    _film("SF9", 10 * D + H)      # a film made before K68 keeps no list: nothing is laid over its curve
    LRN.long_curves(now=NOW)
    assert "moved" not in json.loads(_rows("Specials", id="SF9")[0]["stranger"]) and not any(l.startswith("WHO MOVED") for l in LL.lines(n=20))


def test_too_few_views_lay_nothing_over_the_curve(monkeypatch):
    _analytics(monkeypatch, views=120); _film("SF1", 10 * D + H, stranger=json.dumps({"moved": WM.packed(_rows_600(), 600)}))
    LRN.long_curves(now=NOW)
    assert "loss" not in json.loads(_rows("Specials", id="SF1")[0]["stranger"])["moved"]


# ------------------------------------------------------------------ (d) the finished film writes it
def test_the_finished_painted_film_writes_its_list_into_its_row():
    import inspect
    from whatifs import comicfilm as CF
    src = inspect.getsource(CF)
    assert src.count("WM.stamp(") == 2 and 'row["stranger"] = WM.stamp("", script, v, p)' in src      # the new row and the row of a film drawn again


from tests.test_great_30dec import _eye, _film as _scenes, _took, purse      # noqa: E402,F401 (the order of a film with three bought moments)
