"""JOB 62 part 6, ITS OWN BAD RULE: a rule or check that stopped three stories or films in a row is named to him in plain words and from then on is a note, not a stop, until a
repair or he has looked. Never for danger to children, hatred, a known person or brand, money, private data or the platforms' own rules. A practice run with a senseless rule planted on
day 3 still posts. Fake mode, no keys, no money."""
import json
import pytest
from whatifs import badrule as BR, contract as CON, core, digests as DG, notify as NT, storyrun as RUN, storyshort as ST

SILLY = "the film has a blue pixel in its corner"
def _film(ep, bad=""): return RUN.gate(ep, "short_file", [("story_film", bad, "48 s, 12 cuts", "a finished film that is whole"), ("story_sound", "", "-14 LUFS", "its voices are heard")])
def _cards(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == BR.KIND and r.get("status") in ("OPEN", "QUEUED")]

def test_a_practice_with_a_senseless_rule_planted_on_day_3_still_posts():
    posted = [d for d in range(1, 11) if _film(f"PR{d}", SILLY if d >= 3 else "")["ok"]]
    assert posted == [1, 2, 6, 7, 8, 9, 10], posted                      # three days held, then it is only written down
    row = next(r for r in core.store().rows("Feature_Ledger") if r["episode_id"] == "PR6" and r["feature"] == "story_film"); assert row["status"] == CON.PASS and row["evidence"].startswith("NOTE") and SILLY in row["evidence"]
    card, = _cards(); assert SILLY in card["text"] and "in a row" in card["text"]
    assert any(SILLY in x for x in DG.own_lines(core.now_utc()))         # the Sunday reading names it too

def test_a_film_that_goes_through_between_them_ends_the_run():
    for d, bad in enumerate((SILLY, SILLY, "", SILLY, SILLY), 1): _film(f"R{d}", bad)
    assert not BR.is_note("story_film") and _cards() == [] and not _film("R6", SILLY)["ok"]      # R4, R5, R6: three in a row only now
    assert _film("R7", SILLY)["ok"]

def test_he_or_a_repair_looking_makes_it_stop_again(monkeypatch):
    for d in range(3): _film(f"L{d}", SILLY)
    assert BR.is_note("story_film"); card, = _cards(); NT.answer(card["id"], BR.LOOKED)
    assert not BR.is_note("story_film") and not _film("L9", SILLY)["ok"]
    for d in range(3): _film(f"M{d}", SILLY)
    assert BR.is_note("story_film"); monkeypatch.setattr(BR, "print_of", lambda where: "changed")      # a repair changed the file that holds the rule
    assert not BR.is_note("story_film") and not _film("M9", SILLY)["ok"]

@pytest.mark.parametrize("bad", ["it is 70 s long: 59.5 s is the most for a story", "a child could copy this", "it shows a famous brand's logo", "it costs Rs 900 more than the film may",
                                 "the address of a private house is readable", "it breaks the platform's policy", "hatred against a people"])
def test_what_is_never_a_note_stops_every_time(bad):
    assert [d for d in range(6) if _film(f"P{d}", bad)["ok"]] == [] and _cards() == []

def test_a_story_told_before_three_times_in_a_row_is_written_down_and_unsafe_or_price_never(monkeypatch):
    again = [("again", "it was told before: Boss"), ("sound", "a sound nobody has")]
    for i in range(3): assert ST._stops(again, f"S{i}") == [("again", "it was told before: Boss")]
    assert ST._stops(again, "S4") == []                                  # told before is a note now; the story is written on
    for code in ("unsafe", "price", "length", "json"):
        BR.looked("again")
        for i in range(5): assert ST._stops([(code, "x")], f"U{code}{i}") == [(code, "x")]

def test_it_is_counted_only_where_the_road_stops_a_story_or_a_film():
    import inspect
    assert "_stops(found, ep)" in inspect.getsource(ST.write) and "BR.stopped(" in inspect.getsource(RUN.gate) and "BR.went(" in inspect.getsource(RUN.gate)
    assert NT.klass(BR.KIND) == NT.CARD and core.DEFAULTS[BR.CELL][0] == ""
