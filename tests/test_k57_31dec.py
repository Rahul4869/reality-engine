"""K57: a place seen again keeps its first words, and "now" says what is different there this time (flowplan)."""
import copy

from whatifs import flowplan as FP, paintplan as PP
from tests.test_flowplan_30dec import LINES, Purse, answer, clock_of, paper, times_of

FIRST = "the mill yard, noon, low gold light, a red well near and the farms far below"
NEW = "dawn, pink light; the mill wall burnt black, a bucket left by the well"


def rows_of(lines=LINES, stays=("yard", "road", "yard")):
    """The paper of a film that goes to the yard, leaves it and comes back."""
    n = len(lines)
    return paper(lines, place=lambda i: stays[min(len(stays) - 1, i * len(stays) // n)])


def stay_of(rows, scenes):
    """{n: which stay the scene is in, 0 = the first}."""
    out, was, k = {}, None, -1
    for s in scenes:
        at = rows[s["lines"][0] - 1]["place"]
        if at != was: was, k = at, k + 1
        out[s["n"]] = k
    return out


def flow(now=None, notes="", rows=None, lines=LINES, seen=None, on=lambda k, i: k == 2):
    """The film as the director tells it: the yard in FIRST words at first and in other words later; "now" goes to the scenes `on` picks (now None = no such key)."""
    rows = rows or rows_of(lines); clock = clock_of(lines); T = times_of(clock); scenes = FP.cut(rows, T, clock); stay = stay_of(rows, scenes)
    def ask(role, prompt, **k):
        if seen is not None: seen.append(prompt)
        d = answer(prompt)
        for s in d["scenes"]:
            i = [x["n"] for x in scenes].index(s["n"]); at = rows[scenes[i]["lines"][0] - 1]["place"]; st = stay[s["n"]]
            s["place"] = ("the open road, noon, white light, poplars" if at == "road" else FIRST if st == 0 else f"a yard somewhere, words that drifted {s['n']}")
            if now is not None and on(st, i): s["now"] = now
        return d
    return FP.direct(rows, T, clock, Purse(), ask, notes=notes), stay


def fields_of(got):
    return {f["name"]: (sh, f) for sh in FP.scene_sheets(got["scenes"], got["people"]) for f in sh["fields"]}


def scene(n, place, t0=100.0, **more):
    return dict({"n": n, "place": place, "view": "close, front", "first": f"first {n}", "goes": [{"at": 0.0, "does": "x"}], "hits": [], "who": [], "lines": [n], "t0": t0 + n, "t1": t0 + n + 1, "secs": 4.0}, **more)


def test_the_second_visit_is_painted_as_the_place_was_and_as_it_is_now():
    got, stay = flow(NEW); first = [s for s in got["scenes"] if stay[s["n"]] == 0]; back = [s for s in got["scenes"] if stay[s["n"]] == 2]
    assert first and back and all(s["place"] == FIRST and "now" not in s for s in first) and all(s["place"] == f"{FIRST} Now: {NEW}" for s in back)
    sheet, field = fields_of(got)[FP.field(back[0]["n"])]
    line = next(l for l in FP.order(sheet).splitlines() if l.startswith("field ") and f". {back[0]['first']}" in l)
    assert FIRST in line and f"Now: {NEW}" in line and "drifted" not in line
    shots = FP.shots(got, {name: {"pic": name + ".png"} for name in fields_of(got)})
    assert [s["flow"]["place"] for s in shots if s["n"] == back[0]["n"]] == [f"{FIRST} Now: {NEW}"]


def test_the_first_scene_at_a_place_never_takes_it_and_a_later_one_of_the_same_stay_does():
    got, stay = flow(NEW, on=lambda st, i: True); yard = [s for s in got["scenes"] if stay[s["n"]] == 0]
    assert yard[0]["place"] == FIRST and "now" not in yard[0] and all(s["place"] == f"{FIRST} Now: {NEW}" for s in yard[1:])


def test_a_scene_without_now_is_as_before_byte_for_byte():
    a, stay = flow(None); b, _ = flow(""); c, _ = flow("unchanged")
    assert a == b == c and all(s["place"] == FIRST and "now" not in s for s in a["scenes"] if stay[s["n"]] != 1)
    for s in a["scenes"]:
        sheet, field = fields_of(a)[FP.field(s["n"])]
        assert field["text"].startswith(f"{s['place']}. Seen {s['view']}. {s['first']}") and "Now:" not in field["text"]


def test_the_two_visits_are_one_place_not_two():
    burnt = "yard words Now: burnt black"
    wide = {"view": "wide, front"}; assert FP.sides([scene(1, "yard words", **wide), scene(2, burnt, **wide)])[1]["view"] != "wide, front"      # one place: another side, another distance (its first view is never near, 2 Jan 2027)
    pic = lambda *ns: {FP.field(n): {"pic": f"{n}.png"} for n in ns}
    borrow = lambda scenes, fields: FP.shots({"people": [], "scenes": scenes}, fields)[0]["layers"][0]["place"]
    assert borrow([scene(1, burnt), scene(2, "the road"), scene(4, "yard words")], pic(2, 4)) == FP.field(4)      # its own place, not the nearer other one
    assert borrow([scene(1, burnt), scene(2, "yard words"), scene(4, burnt)], pic(2, 4)) == FP.field(4)      # and in it, the painting of its own look
    sheets = [{"fields": [{"name": FP.field(2)}, {"name": FP.field(4)}]}]
    FP.hide([], [scene(1, burnt), scene(2, "the road"), scene(4, "yard words")], [])      # nothing to hide in: it only must not fail
    four = [scene(1, "the road", t0=0.0), scene(2, "yard words"), scene(3, burnt), scene(4, "the mill", close=True)]
    assert [s["n"] for s in FP.painted_ones(four, 3)] == [1, 3, 4]      # the first picture of the new look is not the one given up


def test_a_later_part_hears_how_the_place_looked_last(monkeypatch):
    monkeypatch.setattr(FP, "PART", 3); lines = LINES * 3; rows = rows_of(lines, ("yard", "road", "yard", "road", "yard", "road", "yard")); seen = []
    got, stay = flow(NEW, rows=rows, lines=lines, seen=seen, on=lambda st, i: st in (2, 4, 6))
    heard = [p.split("PLACES SO FAR")[1].split("THE LAST SCENE BEFORE")[0] for p in seen if "PLACES SO FAR" in p]
    assert any(f"{FIRST} Now: {NEW}" in h for h in heard) and any(f'"now": "{NEW}"' in p.split("THE LAST SCENE BEFORE")[1].split("\nSCENES\n")[0] for p in seen[1:] if "THE LAST SCENE BEFORE" in p)
    assert all(s["place"] == f"{FIRST} Now: {NEW}" for s in got["scenes"] if stay[s["n"]] == 6)


def test_a_scene_handed_back_keeps_it_whatever_its_length():
    clock = clock_of(); rows = rows_of(); part = FP.cut(rows, times_of(clock), clock)[:1]; long = ("a long yard " * 30)[:255].strip()
    ask = f"\nSCENES\n" + '{"n": 1, "words": "one two three four"}'
    d = answer(ask); d["scenes"][0]["place"] = f"{long} Now: {NEW}"
    _people, (new,) = FP.read(d, part, rows, clock, ())
    assert new["place"] == f"{long} Now: {NEW}" and new["now"] == NEW      # "now" copied into "place" is taken, too


def test_a_time_film_is_told_as_before():
    order = FP.of_order(FP.asked(), "THIS FILM'S KIND: TIME. x")
    assert "a place seen again keeps its words, but for the light." in order and '"now"' not in order
    got, stay = flow(NEW, notes="THIS FILM'S KIND: TIME. x")
    assert all("Now:" not in s["place"] and "now" not in s for s in got["scenes"]) and any("drifted" in s["place"] for s in got["scenes"])


def test_the_words_of_the_orders():
    old = "a place seen again keeps its words, but for the light."
    assert FP.PLACE_AGAIN in FP.ORDER and old not in FP.ORDER and len(FP.PLACE_AGAIN) - len(old) <= 60 and '"now"' in FP.PLACE_AGAIN and '"place": "...", "now": "", ' in FP.ORDER
    assert "apart at a glance by colour and shape." in FP.ORDER and "weight on one leg" not in FP.ORDER      # "the hero's colour is his alone" is cut: K44d and K57 both lengthen the order past its 4,900, and two told apart by colour already says it
    assert 'even after "no", "not" or "like".' in FP.ORDER and len(FP.ORDER) <= 4900
    gather = "A moment before it breaks loose, cloth, hair and dust are drawn toward it."
    assert gather in FP.POWER and len(gather) <= 80 and gather not in FP.ORDER
    from whatifs import comicwrite as CW
    law = CW.plot_law()
    assert "(BUT, SO); luck may bring trouble, never rescue." in law and "no trick works twice, and once it beats him outright." in law
