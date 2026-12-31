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
    monkeypatch.setattr(SJ, "bars", lambda path: 0); monkeypatch.setattr(CC, "silences", lambda path: []); monkeypatch.setattr(CC, "lack_faults", lambda r: []); monkeypatch.setattr(CC, "LENGTH_S", (60.0, 70.0))
    def of(drawer, runs=((0.0, 0.2),), every=4.7, seconds=64.0):
        ok = {k: (True, None) for k in ("has_audio", "no_long_black", "true_peak")}
        monkeypatch.setattr(QC, "check_video", lambda path, sec: (True, {**ok, "duration": (True, seconds), "has_video": (True, CC.SIZE), "loudness": (True, -14.0)}))
        monkeypatch.setattr(CC, "frames", lambda path: {"runs": list(runs), "changes": [round(every * k, 2) for k in range(1, int(seconds / every))], "seconds": seconds}); return CC.code_faults("x", rec(drawer=drawer, seconds=seconds))
    return of


def test_a_painted_film_of_13_changes_a_minute_is_not_sent_back(measured):
    out, m = measured("painted"); assert out == [] and m["changes"] == 12 and m["soft"] == ["at 0 s: 12 picture changes in the minute from here, under 17"]      # flowplan orders scenes of about 4.7 s: this sent every film back to paint scene 1 anew
    out, _m = measured("painted", runs=((20.0, 1.6),)); assert any("frozen" in f for (f, _mend) in out) and not any("changes" in f for f, _mend in out)
    out, m = measured("", every=4.7); assert any("picture changes" in f for f, _mend in out) and "soft" not in m      # any other film: as before
