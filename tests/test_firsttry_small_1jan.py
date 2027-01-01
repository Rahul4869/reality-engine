"""FIRST TRY, THE SMALL ONES (1 Jan 2027): a check or an order that sent good work back. See docs/CURRENT/SYSTEM.md."""
import pytest

from tests.test_lookfirst_31dec import NORA, PEOPLE, row, shot
from whatifs import comiccheck as CC, lookfirst as LF, paintalive as PA, paintbuy as PB


# ------------------------------------------------------------------ (a) the count of picture changes
@pytest.fixture
def measured(monkeypatch):
    """code_faults of a film whose picture is given as numbers, without a file: measured(drawer, runs, changes, seconds)."""
    from tests.test_comiccheck import rec
    from whatifs import qc as QC, setjudge as SJ
    monkeypatch.setattr(SJ, "bars", lambda path: 0); monkeypatch.setattr(CC, "silences", lambda path: []); monkeypatch.setattr(CC, "lack_faults", lambda r: []); monkeypatch.setattr(CC, "word_faults", lambda *a: []); monkeypatch.setattr(CC, "LENGTH_S", (60.0, 70.0))
    def of(drawer, runs=((0.0, 0.2),), every=4.7, seconds=64.0):
        ok = {k: (True, None) for k in ("has_audio", "no_long_black", "true_peak")}
        monkeypatch.setattr(QC, "check_video", lambda path, sec: (True, {**ok, "duration": (True, seconds), "has_video": (True, CC.SIZE), "loudness": (True, -14.0)}))
        monkeypatch.setattr(CC, "frames", lambda path: {"runs": list(runs), "changes": [round(every * k, 2) for k in range(1, int(seconds / every))], "seconds": seconds}); return CC.code_faults("x", rec(drawer=drawer, seconds=seconds))
    return of


def test_a_painted_film_of_13_changes_a_minute_is_not_sent_back(measured):
    out, m = measured("painted"); assert out == [] and m["changes"] == 12 and m["soft"] == ["at 0 s: 12 picture changes in the minute from here, under 17"]      # flowplan orders scenes of about 4.7 s: this sent every film back to paint scene 1 anew
    out, _m = measured("painted", runs=((20.0, 1.6),)); assert any("frozen" in f for (f, _mend) in out) and not any("picture changes" in f for f, _mend in out)
    out, m = measured("", every=4.7); assert any("picture changes" in f for f, _mend in out) and "soft" not in m      # any other film: as before


# ------------------------------------------------------------------ (b) a garment that came in from nowhere
@pytest.mark.parametrize("why, garment", [("a life vest appears suddenly on the man", "vest"), ("an extra coat is added", "coat"), ("a new hat comes out of nowhere", "hat"), ("the scarf is suddenly there", "scarf")])
def test_a_garment_that_came_in_is_never_named_to_stay(why, garment):
    said = " ".join(PA.seen_of(why, 1)); assert garment not in said.lower().split() and "Each one wears to the last picture what is painted on him." in said      # a thing named is drawn


@pytest.mark.parametrize("why, garment", [("clothing disappears from the man", "clothing"), ("the coat suddenly vanishes", "coat"), ("his hat is gone", "hat"), ("the jacket changes colour", "jacket")])
def test_a_garment_that_vanishes_is_still_named(why, garment): assert f"The {garment} stays on, closed, the same to the last picture." in PA.seen_of(why, 1)


# ------------------------------------------------------------------ (c) and (d) the look's deed and the machine's first words
def test_the_look_is_asked_for_a_deed_the_machine_can_show():
    deed = next(l for l in LF.ASK.split("\n") if l.startswith('"deed"'))
    for said in ("only bodies, things and lights that are painted", "whoever falls or sinks is still seen at its end", "nobody speaks and no clothes change hands", "take the grip or the pull just before it"): assert said in deed
    assert "seconds" in deed and LF.most_inr(LF.LOT) < 12.5


def test_an_order_speaks_of_quiet_painted_colours_as_our_look_is():
    seen = LF.parse({"rows": [row(1, (NORA,))]}, [{"key": "a"}], PEOPLE)["a"]; said = LF.words(seen, shot(1)); assert "quiet painted colours" in said and "flat colours" not in said


# ------------------------------------------------------------------ (e) hands on a moment sheet
def test_a_moment_sheets_hands_may_have_four_fingers():
    import inspect
    asked = inspect.getsource(PB); assert "four or five fingers are both right, six or a hand that melts is wrong" in asked and "five fingers on visible hands" not in asked
