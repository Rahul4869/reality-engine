"""27 Dec 2026: the talk law (whatifs/talk.py). Made-up people and one kitchen only."""
import copy, math

from whatifs import comicwrite as CW
from whatifs import core
from whatifs import stagerows as SR
from whatifs import stagewrite as ST
from whatifs import talk as TK

ROOMS = [{"place": "kitchen", "set": "kitchen"}]
PEOPLE = {"hero", "nina", "grubb"}

def person(name, spot, action="talk", faces="you", face="calm", **kw):
    p = {"person": name, "spot": spot, "to_spot": None, "action": action,
         "target": None, "faces": faces, "face": face, "holds": None}
    p.update(kw); return p

def row(line, name, spot, view="front", size="face", action="talk", to_spot=None, faces="you", beat_face="happy", **kw):
    r = {"line": line, "word": 0, "kind": "scene", "place": "kitchen", "set": "kitchen", "light": "day",
         "camera": {"view": view, "on": name, "size": size, "move": "still", "join": None},
         "who": [person(name, spot, action, faces, to_spot=to_spot)],
         "things": [], "insert": None,
         "beats": [{"at": 0.9, "who": 0, "action": None, "face": beat_face, "faces": None}],
         "wants": "wants to keep talking", "sound": ""}
    r.update(kw); return r

def lines12():
    out = []
    for i in range(12):
        who = "hero" if i % 2 == 0 else "nina"
        say = "he walks over now" if i == 4 else "one two three four five"
        out.append(CW.read_line({"say": say, "who": who, "place": "kitchen", "seen": "they stand in the kitchen"}))
    return out

def rows12():
    views = ("left", "front", "right")
    rows = []
    for i in range(12):
        who = "hero" if i % 2 == 0 else "nina"
        spot = "left" if who == "hero" else "front"
        if i == 4: rows.append(row(i, who, "left", view=views[i % 3], action="walk", to_spot="back_right")); continue
        if i > 4 and who == "hero": spot = "back_right"
        rows.append(row(i, who, spot, view=views[i % 3]))
    return rows

def both(r, pair=("hero", "nina")):
    names = [p["person"] for p in r["who"]]
    return all(n in names for n in pair)

def dist(a, b):
    xy = SR.catalogue()["kitchen"]["xy"]
    return math.hypot(xy[a][0] - xy[b][0], xy[a][1] - xy[b][1])

def test_two_people_twelve_rows_the_law_holds_both_one_view_and_no_impossible_walk():
    lines, rows = lines12(), rows12()
    before_hard = ST.hard_faults(rows, lines, PEOPLE, ROOMS)
    before_count = ST.count_faults(rows, lines)
    assert before_hard == [], before_hard
    got = TK.stage(rows, lines)
    assert rows == rows12(), "the rows given are not touched"
    assert len(got) == len(rows) and [(r["line"], r["word"]) for r in got] == [(r["line"], r["word"]) for r in rows]
    assert any(r.get("near") == {"nina": "hero"} for r in got), [r.get("near") for r in got]
    speaking = [r for r in got if r["kind"] == "scene"]
    holds = [r for r in speaking if both(r)]
    assert len(holds) * 3 >= 2 * len(speaking), [([p["person"] for p in r["who"]], r["camera"]) for r in got]
    assert {r["camera"]["view"] for r in speaking} == {rows[0]["camera"]["view"]}
    clock = ST._clock(lines); secs = CW.lengths(got, lines, clock)
    for r, s in zip(got, secs):
        for p in r["who"]:
            if p["to_spot"]:
                assert dist(p["spot"], p["to_spot"]) <= 1.7 * s + 1e-9, (p, s)
    assert ST.hard_faults(got, lines, PEOPLE, ROOMS) == []
    after_count = ST.count_faults(got, lines)
    assert set(after_count) <= set(before_count), (before_count, after_count)
    # eyes: a speaker faces the listener, the listener faces the speaker (alone rows keep "you")
    for r in got:
        names = {p["person"]: p for p in r["who"]}
        if r["camera"].get("over"):
            sp = r["camera"]["on"]; li = r["camera"]["over"]
            assert names[sp]["faces"] == li and names[li]["faces"] == sp and names[li]["action"] == "listen"

def test_three_people_the_third_keeps_his_spot():
    lines = [CW.read_line({"say": "one two three four five", "who": w, "place": "kitchen"}) for w in
             ("hero", "nina", "hero", "grubb", "nina", "hero", "nina", "hero", "nina")]
    rows = []
    spots = {"hero": "left", "nina": "front", "grubb": "right"}
    for i, l in enumerate(lines):
        r = row(i, l["who"], spots[l["who"]], view=("front", "left", "right")[i % 3])
        if i in (0, 2, 5):
            r["who"].append(person("grubb", "right", "idle", "you")); r["camera"]["on"] = "all"; r["camera"]["size"] = "whole"
        rows.append(r)
    got = TK.stage(rows, lines)
    for r in got:
        for p in r["who"]:
            if p["person"] == "grubb": assert p["spot"] == "right", r
    assert all(both(r) for i, r in enumerate(got) if lines[i]["who"] in ("hero", "nina") and r["camera"].get("over") or r["camera"]["on"] == "all")

def test_on_the_phone_each_stays_alone_where_he_is():
    lines = [CW.read_line({"say": "one two three four five", "who": w, "place": "kitchen",
                           "seen": "she talks on the phone by the counter"}) for w in ("hero", "nina") * 3]
    rows = [row(i, lines[i]["who"], "left" if lines[i]["who"] == "hero" else "front") for i in range(6)]
    got = TK.stage(rows, lines)
    assert all("near" not in r for r in got)
    assert not any(both(r) for r in got) and [r["camera"]["on"].lower() for r in got] == ["hero", "nina"] * 3

def test_a_single_persons_scene_is_unchanged():
    lines = [CW.read_line({"say": "one two three four five", "who": "hero", "place": "kitchen"}) for _ in range(4)]
    rows = [row(i, "hero", "left", view=("front", "left")[i % 2]) for i in range(4)]
    assert TK.stage(rows, lines) == rows

def test_cell_off_rows_are_unchanged_and_the_cell_defaults_true(setting):
    assert core.DEFAULTS["TALK_LAW_ON"][0] == "TRUE" and "talk" in core.DEFAULTS["TALK_LAW_ON"][1].lower()
    lines, rows = lines12(), rows12()
    setting("TALK_LAW_ON", "FALSE")      # run() applies the law only through this cell: off = the rows as written
    assert ST._talk(rows, lines) == rows
    setting("TALK_LAW_ON", "TRUE")
    assert ST._talk(rows, lines) != rows

def test_twice_the_law_is_once_the_law():
    lines, rows = lines12(), rows12()
    once = TK.stage(rows, lines)
    assert TK.stage(once, lines) == once
    assert TK.stage(copy.deepcopy(rows), lines) == once

def test_exempt_rows_stay_as_they_are():
    lines, rows = lines12(), rows12()
    ins = {"line": 2, "word": 0, "kind": "insert", "place": "kitchen", "set": "kitchen", "light": "day",
           "camera": {"view": "right", "on": "all", "size": "thing", "move": "still", "join": None},
           "who": [], "things": [], "insert": {"what": "note", "text": "ONE RULE", "with": ""}, "beats": [], "wants": "", "sound": ""}
    own = row(3, "nina", "front", view="right"); own["own"] = "mine"
    pull = row(5, "nina", "front", view="right", action="pull_resist")
    rows[2], rows[3], rows[5] = ins, own, pull
    got = TK.stage(rows, lines)
    assert got[2] == ins and got[3] == own and got[5] == pull

def test_places_carry_each_spots_metres_from_the_sets():
    for name, e in SR.catalogue().items():
        assert set(e["xy"]) == set(e["spots"]), name
        for spot, xz in e["xy"].items():
            assert len(xz) == 2 and all(isinstance(v, (int, float)) and round(v, 2) == v for v in xz), (name, spot, xz)


def test_the_drawer_is_handed_the_near_pair():
    """The rows' own cleaning kept lists only and threw the pair away: the picture showed two people three metres apart while every test was green."""
    from whatifs import comicstage as CG
    lines = [CW.read_line({"say": "one two three four five", "who": w, "place": "office"}) for w in ("hero", "grubb") * 3]
    rows = [dict(row(i, lines[i]["who"], "desks" if lines[i]["who"] == "hero" else "lift"), place="office", set="office") for i in range(6)]
    t = [i * 2.0 for i in range(7)]
    clock = {"words": [{"w": "a", "t0": a, "t1": b} for a, b in zip(t, t[1:])], "lines": [{"first": i, "last": i, "who": lines[i]["who"]} for i in range(6)]}
    shots = CG.paper(TK.stage(rows, lines), clock, 0)["shots"]
    assert shots and all(s.get("near") for s in shots)


def test_who_only_stands_by_watches_the_talk_and_never_us():
    """27 Dec 2026, a blind judge: "she turns to stare straight into the camera"."""
    rows, lines = rows12(), lines12()
    rows[2]["who"].append(person("grubb", "sink", "idle", None)); rows[3]["who"].append(person("grubb", "sink", "reach", None, target="cup"))
    out = TK.stage(rows, lines); by = {r["line"]: {p["person"]: p for p in r["who"]} for r in out}
    assert by[2]["grubb"]["faces"] == "hero", "line 2 is the hero's"
    assert by[3]["grubb"]["faces"] is None, "who has something to do keeps his eyes on it"
    assert TK.stage(out, lines) == out
