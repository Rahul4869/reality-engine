"""2 Jan 2027: a place left over on a page of paintings shows a strong deed one beat later, so that the body itself changes; no page and no painting more."""
from whatifs import flowplan as FP


def film(n, **more):
    return [{"n": k, "place": "a quay", "view": "from the side", "who": ["Tim"], "first": f"Tim stands at post {k}, his hand drawn back.", "secs": 4.0 + k / 10, "goes": [{"on": "", "does": f"Tim's hand has caught rope {k}"}], **(more.get(f"s{k}") or {})} for k in range(1, n + 1)]


PEOPLE = [{"name": "Tim", "called": "the boy", "look": "round head", "clothes": "a green coat"}]


def test_places_left_over_hold_the_second_pose_of_the_strongest_deeds():
    names = lambda s: [[f["name"] for f in q["fields"]] for q in FP.scene_sheets(s, PEOPLE)]
    full = film(8); assert not any(x.endswith(FP.THEN) for q in names(full) for x in q) and len(names(full)) == 2      # no spare place: today's pages
    s = film(6, s4={"power": "great"}); got = names(s); flat = [x for q in got for x in q]
    assert len(got) == 2 and len(flat) == 8 and [x for x in flat if x.endswith(FP.THEN)] == [FP.field(1) + FP.THEN, FP.field(4) + FP.THEN] and not any(x.endswith("_b") for x in flat)      # the opening, then the great one: no page more
    page = FP.scene_sheets(s, PEOPLE)[0]; text = FP.order(page); assert "THE SAME PICTURE AS FIELD 1, one beat later" in text and "has caught rope 1" in text
    for x in s: x.pop("goes")
    assert [x for q in names(s) for x in q][-2:] == [FP.field(6) + "_b", FP.field(5) + "_b"]      # no deed is known: as before
    assert not any(f["name"].endswith(FP.THEN) for q in FP.scene_sheets(film(3), PEOPLE, pre="up_", tall=True) for f in q["fields"])
