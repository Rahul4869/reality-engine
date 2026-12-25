"""A small trial (the desk, 24 Dec 2026): films 2 and 4 of the new channel ask their viewer to subscribe in one short line of their own story, 3 and 5 do not, and the weekly mail sets the new subscribers side by side.
The real road with its making stood in: no key, no network, no money."""
import datetime as dt
import pytest
from whatifs import core, digests as DIG, shorts2 as SH, storycold as COLD, storyshort as ST
from tests import test_story_run as TR
from tests.test_story_run import quick, road      # noqa: F401 - fixtures

SAY, D = "Subscribe, or the sock goes too.", dt.timedelta(days=1)
def film(k, status="POSTED", ask="", slate=None, days=20): t = core.iso(TR.NOW - days * D); core.store().append("Specials", [{"ts": t, "id": f"SH{k}", "kind": "short", "slate": f"{ST.MARK}{slate or 's' + str(k)}", "made": t, "status": status, "ask": ask, "yt_id": f"y{k}"}])
def rows(): return [r for r in core.store().rows("Specials") if ST.told(r)]

def test_code_sets_the_field_two_and_four_ask_three_and_five_do_not_and_no_other_is_in_it():
    got = []
    for k in range(1, 8): got.append(COLD.ask(f"{ST.MARK}s{k}")); film(k, ask=got[-1])
    assert got == ["", "TRUE", "FALSE", "TRUE", "FALSE", "", ""] and COLD.ask(f"{ST.MARK}s2") == "TRUE" and COLD.ask(f"{ST.MARK}s3") == "FALSE"      # one that is made again keeps its own

def test_a_film_that_was_lost_leaves_its_number_to_the_next():
    film(1, SH.TRIAL_KEPT); film(2, "FILE_HELD (short_moves)", "TRUE"); assert COLD.ask(f"{ST.MARK}s9") == "TRUE"      # the first was posted by hand: it counts
    core.store().append("Specials", [{"ts": core.iso(TR.NOW), "id": "SHX", "kind": "short", "slate": f"{ST.MARK}s7", "made": "", "status": "FAILED (x)"}]); assert COLD.ask(f"{ST.MARK}s9") == "TRUE"

@pytest.fixture
def told(quick, monkeypatch):
    """told(ask_line) = the film made now, whose story carries that line: its row."""
    from whatifs import storyvoice as SV
    real, voice = ST.story, SV.speak; units = lambda st: [{"text": l["say"], "start": i, "end": i + 0.8, "words": [{"w": l["say"], "s": i, "e": i + 0.8}]} for i, l in enumerate(ST.spoken(st))]
    monkeypatch.setattr(SV, "speak", lambda st, ep, wd: (lambda v: dict(v, timeline=dict(v["timeline"], units=units(st))))(voice(st, ep, wd)))      # the stand-in voice says two words; this one says the story's own lines
    def go(line, k=1):
        for i in range(1, k + 1): film(i)
        monkeypatch.setattr(ST, "story", lambda ep, order=None, now=None: (lambda sc: dict(sc, story=dict(sc["story"], ask_line=line)))(real(ep, order, now)))
        r = SH.run(force=True, now=TR.NOW); assert r["ok"], r; return next(x for x in rows() if x["id"] == r["id"])
    return go

def test_the_second_film_says_its_line_near_the_end_and_never_last(told):
    s = told({"beat": 7, "say": SAY}); said = s["script"].splitlines(); assert s["ask"] == "TRUE" and said.count(SAY) == 1 and len(said) / 2 < said.index(SAY) + 1 < len(said), said

def test_the_third_film_carries_the_field_and_not_the_line(told): s = told({"beat": 7, "say": SAY}, 2); assert s["ask"] == "FALSE" and SAY not in s["script"]

@pytest.mark.parametrize("line", [None, {}, {"beat": 1, "say": SAY}, {"beat": 99, "say": SAY}])
def test_a_story_with_no_line_that_fits_is_told_without_and_is_not_in_the_trial(told, line): s = told(line); assert s["ask"] == "" and SAY not in s["script"]

def test_a_line_left_out_for_the_length_was_no_ask(told, monkeypatch):
    from whatifs import storyvoice as SV
    real = SV.speak; monkeypatch.setattr(SV, "speak", lambda st, ep, wd: (lambda v: dict(v, timeline=dict(v["timeline"], units=[u for u in v["timeline"]["units"] if u["text"] != SAY])))(real(st, ep, wd)))
    s = told({"beat": 7, "say": SAY}); assert s["ask"] == "FALSE" and SAY not in s["script"]

def test_the_two_figures_stand_side_by_side_from_the_seventh_day_on(monkeypatch):
    monkeypatch.setattr(COLD, "ASK_TELLS", 5000)
    for k, ask, days, subs, views in ((2, "TRUE", 20, 12, 4000), (3, "FALSE", 19, 2, 1000), (4, "TRUE", 9, 6, 2000), (5, "FALSE", 6, 90, 9000)):
        film(k, ask=ask, days=days); core.store().append("Ladder", [{"id": f"SH{k}", "yt_id": f"y{k}", "state": "POSTED", "posted": core.iso(TR.NOW - days * D)}]); core.store().append("Analytics", [{"episode_id": f"SH{k}", "yt_id": f"y{k}", "views": views, "subs": subs}])
    line, = COLD.ask_said(TR.NOW); assert "with it 3.0 (films: 2, views: 6,000), without it 2.0 (films: 1, views: 1,000)" in line and line.endswith("Too few views yet to tell.")
    assert line in DIG.own_lines(TR.NOW); later, = COLD.ask_said(TR.NOW + 2 * D); assert "without it 9.2 (films: 2, views: 10,000)" in later and "Too few" not in later

def test_no_line_before_both_kinds_have_a_film(): film(2, ask="TRUE"); assert COLD.ask_said(TR.NOW) == []
