"""FELTK 2 (23 Dec 2026, FELT_MACHINE ruling): ONE ORDEAL - the felt form's writer is asked for one affliction on one body whose marks stay and grow, eight shots of the library's kinds, about 30 s,
the worst at the very end. The counts on the answer, each seen to fail on a script that breaks it. Pure: no model, nothing paid."""
import copy, json, os
import pytest
from whatifs import core, felt as FELT, kinds as KIN, ordeal as ORD

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _films(): return json.load(open(os.path.join(ROOT, "whatifs", "data", "ordeal_offline.json"), encoding="ascii"))


@pytest.fixture(autouse=True)
def _the_form(setting): setting("FELT_FORM_ON", "TRUE"); setting("FELT_LONG_ON", "FALSE"); setting("SHORT_WPS", core.DEFAULTS["SHORT_WPS"][0])


def _miss(do, film=0):
    sc = _films()[film]; do(sc); return " | ".join(FELT.misses(FELT.carry(sc)))


def test_the_two_films_of_the_order_break_no_count():
    for sc in _films(): assert FELT.faults(FELT.carry(sc)) == [] and FELT.misses(FELT.carry(sc)) == [], sc["title"]
    lake = json.load(open(os.path.join(ROOT, "DUET", "felt", "lake_ice.json"), encoding="ascii")); assert lake == _films()[0]      # the first proof's topic, rewritten to one ordeal
    assert {s["kind"] for f in _films() for s in f["shots"]} == set(KIN.names())      # between them every kind of the library is used


def _set(i, **k): return lambda sc: sc["shots"][i].update(k)


@pytest.mark.parametrize("name, do, said", [
    ("a second affliction", _set(5, move="The ice scrapes his arms, his skin blisters and scorches"), "a second affliction"),
    ("a second affliction in the voice", _set(6, say="The water fills your lungs, and your arms slide back anyway, slowly now."), "no air"),
    ("an unknown affliction", lambda sc: sc["ordeal"].update(affliction="fear"), "'fear'"),
    ("a second body", _set(6, seen="Another man on the ice pulls at the man's frosted arm beside the black water"), "a second body"),
    ("an unknown kind", _set(4, kind="explosion"), "'explosion'"),
    ("a refused word", _set(4, move="The ice cracks under his chest, he drops back"), "crack"),
    ("a comparison", _set(4, seen="The man on the ice, his hand like a claw, his teeth bared"), "comparison"),
    ("no opener", _set(0, kind="breaks", last="the ice under him is in pieces"), "opens on"),
    ("the worst too early", lambda sc: sc.update(worst=5), "last 12%"),
    ("no mark", _set(5, mark=""), "mark"),
    ("the same mark twice", _set(5, mark="frost in his brows and lashes"), "same mark"),
    ("a mark that is another thing", _set(5, mark="a red bruise on his arm"), "frost"),
    ("seven shots", lambda sc: sc["shots"].pop(6), "7 shots"),
    ("too few that go on", lambda sc: [sc["shots"][i].update(kind="face-weather") for i in (5, 6)], "goes-on"),
    ("too many words for the kind", _set(4, say="You heave your ribs out onto the ice again and the edge just breaks off under you."), "at most"),
    ("a long first shot", _set(0, say="You fall right through the thin ice,"), "hit"),
    ("no reversal", lambda sc: sc["flip"].update(to="down"), "reversal"),
    ("the gauge turns back", _set(5, to=20), "gauge"),
    ("a calm man", _set(6, seen="The calm man in the black water, both arms on the ice"), "calm"),
    ("no picture after", _set(4, last=""), "last"),
    ("black at the end", _set(7, kind="black-gauge", say="Then nothing."), "black"),
    ("no face early", lambda sc: [sc["shots"][i].update(seen="His two arms on the ice, black water flung upward and dropping down around them") for i in (0, 1, 2)], "face"),
    ("two sentences run on", _set(5, say="You claw at the next piece, your fingers hear nothing you"), "ends inside a sentence"),
    ("no room for the breath", _set(6, say="You are awake. You are very strong. Your two arms slide back."), "breath"),
    ("clothes from nowhere", _set(6, seen="The man in the black water, his gloves lying on the ice"), "gear"),
    ("nothing followed", lambda sc: sc["thing"].update(name="rope"), "'rope'"),
])
def test_a_script_that_breaks_the_ordeal_is_told_so(name, do, said):
    got = _miss(do); assert said.lower() in got.lower(), f"{name}: {got or 'nothing missed'}"


@pytest.mark.parametrize("name, do, said", [
    ("nothing to go on from", _set(3, kind="cut-open"), "goes on from the look inside"),
    ("own legs later", _set(4, kind="own-legs"), "own-legs"),
    ("a second look inside", _set(6, kind="cut-open"), "look inside"),
])
def test_the_kinds_own_rules(name, do, said):
    got = _miss(do, 1); assert said.lower() in got.lower(), f"{name}: {got or 'nothing missed'}"


def test_a_flash_belongs_to_a_blow_that_goes_through_him():
    assert "twin-flash" in _miss(_set(2, kind="twin-flash", mark="frost in his brows and lashes"))


def test_each_reason_of_the_three_refusals_is_in_plain_words():
    a, b, c = _miss(_set(5, move="Flames climb over his arms on the ice")), _miss(_set(4, kind="zoom")), _miss(lambda sc: sc.update(worst=6))
    assert "heat and fire" in a and "cold and frost" in a and "shot 6" in a, a
    assert "shot 5" in b and all(k in b for k in KIN.names()), b
    assert "shot 6" in c and "12%" in c, c


# ------------------------------------------------------------------ the order and the road's own lines
def test_the_order_asks_for_one_ordeal_of_eight_shots_from_the_library():
    o = FELT.brief(["Old opener"]); assert o == ORD.brief(["Old opener"]) and "[" + "CHANNEL]" not in o and "Old opener" in o
    for k in KIN.names(): assert f'"{k}"' in o and KIN.get(k)["says"] in o, k
    for a in KIN.afflictions(): assert f'"{a["id"]}"' in o, a["id"]
    assert "8 shots" in o and "30 seconds" in o and "ONE affliction" in o and "last 12%" in o and '"ordeal"' in o
    assert "45 to 60" not in o and "RUNGS" not in o      # the older film's order is not asked beside it


def test_the_older_form_stays_behind_its_own_cell(setting):
    setting("FELT_LONG_ON", "TRUE"); assert "45 to 60" in FELT.brief([]) and FELT.brief([]) != ORD.brief([])


def test_the_road_reads_its_lines_marks_and_kinds_from_the_shots():
    sc = FELT.carry(_films()[0]); ls = [b["line"] for b in sc["beats"]]
    assert ls[0] == "You fall through ice, and cannot stop gasping." and len(ls) == 7 and " ".join(ls) == FELT.text(sc)
    assert [s["view"] for s in sc["shots"]] == ["extreme-close", "extreme-close", "extreme-close", "extreme-close", "medium", "medium", "medium", "medium"]      # a shot that goes on keeps the view it goes on from
    assert [s["after"] for s in sc["shots"]] == [None, None, 1, None, None, 4, 5, 6]
    assert sc["shots"][7]["marks"] == [s["mark"] for s in _films()[0]["shots"][1:]] and sc["shots"][0]["marks"] == []      # MARKS STAY: every mark so far belongs to every later picture
    assert json.loads(FELT.asked(sc)) == {k: v for k, v in _films()[0].items()}      # the rewrite is shown what the writer wrote, nothing of the code's
    two = FELT.carry(_films()[1])["shots"]; assert two[6]["after"] == 4 and two[7]["edit"] == 2      # black is stepped over; the look inside is drawn from the last picture made
    assert FELT.carry(FELT.carry(_films()[0])) == sc


def test_a_rewrite_keeps_what_it_left_out():
    from whatifs import shorts2 as SH
    old = FELT.carry(_films()[0]); fx = {"title": "New", "shots": _films()[0]["shots"]}; got = SH._carried(old, fx); assert got["title"] == "New" and got["ordeal"] == old["ordeal"] and got["beats"] == old["beats"]


def test_the_time_is_about_thirty_seconds_with_the_hit_by_second_two_and_the_worst_to_the_end():
    for f in _films():
        sc = FELT.carry(f); tm = FELT.times(sc); assert 26 <= tm[-1][1] <= 34, tm; assert 1.3 <= tm[1][0] <= 2.05, tm
        assert FELT.breath_at(sc) == sum(len(s["say"].split()) for s in f["shots"][:f["worst"] - 1])      # one silent breath, right before the worst


def test_the_offline_writer_serves_an_ordeal(setting):
    from whatifs.fakes import _fake_short
    a, b = (json.loads(_fake_short(f"SHORT FORMAT: D\nPREMISE: What if x?\nEARLIER SHORTS (format: opener): {e}\n")) for e in ("", "D: You fall through ice, and cannot stop gasping.")); assert a["title"] != b["title"] and "ordeal" in a and "ordeal" in b
    setting("FELT_LONG_ON", "TRUE"); assert "rungs" in json.loads(_fake_short("SHORT FORMAT: D\nPREMISE: What if x?\n"))
