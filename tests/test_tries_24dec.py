"""24 Dec 2026 (the reading before the shoe film's second try): a story is passed over for a no of its own, never for an outage, the money or a crash. Offline."""
import pytest
from whatifs import core, shorts2 as SH, storyshort as ST
from tests.test_story_run import NOW, H, quick, road      # noqa: F401 - fixtures

OURS = ["FAILED (the Short failed (Sheets 400))", "FAILED (the job's time ran out before its pictures)", "FAILED (its voices could not be had)", "FAILED (money: Rs 91 for its pictures and clips)"]
OWN = ["HELD (held: a fault stays in the picture of shot 1)", "FILE_HELD (short_stranger)"]

def tried(*statuses, st=None):
    st = st or ST.first_list()[0]
    for i, s in enumerate(statuses):
        sid = f"SH2026122{i}0000"; made = core.iso(NOW) if s.startswith("FILE_") else ""
        core.store().append("Specials", [{"ts": core.iso(NOW - H(90 - i)), "id": sid, "kind": "short", "format": "D", "title": st["title"], "status": s, "slate": ST.MARK + st["id"], "made": made}]); ST.keep(st, sid, now=NOW)

def test_two_outages_do_not_cost_a_story_its_place_the_others_only_go_first(quick):      # noqa: F811
    a, b = (s["id"] for s in ST.first_list()[:2]); tried(OURS[0]); assert ST.first(NOW)["id"] == a
    tried(OURS[1]); assert ST.first(NOW)["id"] == b and ST.drawer(NOW) is None and not ST.rows("drawer")

def test_when_nothing_else_lies_ready_it_is_taken_again(quick, monkeypatch):      # noqa: F811
    st = ST.first_list()[0]; monkeypatch.setattr(ST, "first_list", lambda: [st]); tried(*OURS[:3], st=st); assert ST.first(NOW)["id"] == st["id"]

@pytest.mark.parametrize("two", [OWN[:1] * 2, OWN[1:] * 2, OWN])
def test_two_nos_of_its_own_are_the_end_as_before(quick, two):      # noqa: F811
    a = ST.first_list()[0]["id"]; tried(*two); assert ST.first(NOW)["id"] != a; ST.drawer(NOW); assert [r["id"] for r in ST.rows("drawer")] == [a]

def test_a_story_that_always_crashes_ends_too(quick, monkeypatch):      # noqa: F811
    st = ST.first_list()[0]; monkeypatch.setattr(ST, "first_list", lambda: [st]); tried(*OURS[:1] * (ST.MOST_TRIES - 1), st=st); assert ST.first(NOW)["id"] == st["id"]
    tried(*OURS[:1] * ST.MOST_TRIES, st=st); assert ST.first(NOW) is None
