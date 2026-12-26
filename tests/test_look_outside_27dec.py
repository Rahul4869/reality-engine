"""27 Dec 2026: a look at somebody of the scene who stands outside the picture is drawn, not refused (two writers in a row lost 2 of 16 shots to it). Made-up people and places."""
from whatifs import stagewrite as ST


def row(i, who, beats=(), place="office"):
    return {"line": i, "place": place, "who": [dict({"to_spot": None, "faces": None}, **p) for p in who], "beats": [dict({"who": 0, "faces": None}, **b) for b in beats]}


def test_the_look_goes_to_where_he_last_stood():
    rows = [row(0, [{"person": "boss", "spot": "lift", "to_spot": "aisle"}]), row(1, [{"person": "hero", "spot": "desks", "faces": "boss"}], [{"at": 0.5, "faces": "boss"}])]
    ST.outside(rows); assert rows[1]["who"][0]["faces"] == "aisle" and rows[1]["beats"][0]["faces"] == "aisle"


def test_else_to_where_he_stands_next_and_never_to_another_place():
    rows = [row(0, [{"person": "hero", "spot": "desks", "faces": "Nina"}]), row(1, [{"person": "Nina", "spot": "clock"}]), row(2, [{"person": "hero", "spot": "sofa", "faces": "Nina"}], place="kitchen")]
    ST.outside(rows); assert rows[0]["who"][0]["faces"] == "clock" and rows[2]["who"][0]["faces"] is None


def test_who_is_in_the_picture_and_every_other_word_stay():
    rows = [row(0, [{"person": "hero", "spot": "desks", "faces": "you"}, {"person": "Nina", "spot": "clock", "faces": "hero"}], [{"at": 0.2, "faces": "a stranger"}]), "no row"]
    ST.outside(rows); assert [p["faces"] for p in rows[0]["who"]] == ["you", "hero"] and rows[0]["beats"][0]["faces"] == "a stranger"      # an unknown word is still refused by row_faults


def test_the_shot_is_no_longer_refused():
    from tests import test_stagewrite as W
    lines = W.paper(6); rooms = ST.read_rooms(W.rooms_answer(), ST.places(lines)); people = {"hero", "Nina", "boss"}
    a = W.a_row(0, 0, lines[0]); b = W.a_row(1, 0, lines[1]); a["who"], b["who"] = [dict(a["who"][0], person="Nina")], [dict(b["who"][0], person="hero")]
    for r in (a, b): r["camera"] = dict(r["camera"], on="all"); r["beats"] = []; r["line"] = 0
    b["beats"] = [{"at": 0.5, "who": 0, "action": None, "face": "sly", "faces": "Nina"}]
    got = ST.outside([ST.norm(r, lines, rooms, people) for r in (a, b)]); assert not [f for f in ST.row_faults(got[1], lines, people, rooms) if "faces" in f]
