"""JOB 91 C: no cell and no note of the pipeline's memory says a thing of the owner that the owner did not say (Q1_CLOSED, rows R32, R33 and the carry-over)."""
import json, os
from whatifs import core


def test_the_courtroom_ships_off(): assert core.DEFAULTS["COURTROOM_ON"][0] == "FALSE"

def test_no_cell_says_a_switch_is_the_owners_alone_or_needs_the_owner():
    notes = {k: str(v[1]) for k, v in core.DEFAULTS.items()}
    assert [k for k, n in notes.items() if "YOURS ALONE" in n or "needs the owner" in n] == []
    assert "desk" in notes["TOPIC_EXAM_OK"] and "Rs 300" in notes["TOPIC_EXAM_OK"]

def test_the_carry_over_is_said_as_it_is():
    n = core.DEFAULTS["BREAKOUT_FUND_ON"][1]; assert "owner-approved" not in n and "leaves free" in n

def test_the_seed_notes_are_as_the_owner_said():
    with open(os.path.join(os.path.dirname(core.__file__), "org", "seed", "owner.json"), encoding="utf-8") as f: by = {x["key"]: x for x in json.load(f)["items"]}
    assert "needs the owner" not in by["owner.cadence_4_a_month"]["summary"] and "more long videos" in by["owner.cadence_4_a_month"]["summary"]
    assert "unless the owner asks" not in by["owner.not_adopted"]["summary"]
    assert "held private until" not in by["owner.first_reviews"]["summary"] and "without a tap" in by["owner.first_reviews"]["summary"]
    assert "leaves free" in by["owner.breakout_fund"]["summary"]
