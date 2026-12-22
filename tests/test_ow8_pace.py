"""List 2, row 1 (23 Dec 2026, ruling 1 after the study of the top channels): the pace of a film is recorded and holds nothing (at most 5 of 33 hits would pass its three
numbers); the ONE floor is still time over FILM_STILL_MAX, and it holds only once its own exam has passed (whatifs/stillexam.py). Offline."""
import json, subprocess

import pytest

from whatifs import core, filmjudge as FJ, publicdoor as PD, shortab as AB, shorts2 as SH

M = {"length_s": 60.0, "cuts": 13, "median_shot_s": 4.4, "longest_shot_s": 9.0, "third_rate_per_10s": [2.0, 2.0, 2.0], "first_change_s": 2.0, "last_shot_s": 3.0, "frame0_light": 120.0, "fade": False, "words_per_s": 2.9}


@pytest.fixture(autouse=True)
def _as_it_ships(setting):
    for k in ("FILM_PACE_HOLDS", "FILM_STILL_MAX"): setting(k, core.DEFAULTS[k][0])


def _film(monkeypatch, still, proven=True, **m):
    monkeypatch.setattr(FJ, "measures", lambda *a, **k: dict(M, **m)); monkeypatch.setattr(FJ, "still_time", lambda p: still); monkeypatch.setattr(FJ, "still_proven", lambda: proven); SH._STEPS_SEEN.pop("SHPACE1", None)
    return SH._film_pace("x.mp4", "", "D", "SHPACE1")


def test_a_slow_film_that_moves_is_not_held_and_its_numbers_stand_on_its_row(monkeypatch):
    assert _film(monkeypatch, 5.0) == []
    assert SH._STEPS_SEEN["SHPACE1"]["film"] == {"median_shot_s": 4.4, "longest_shot_s": 9.0, "third_rate_per_10s": [2.0, 2.0, 2.0], "still_pct": 5.0}
    assert [k for k, _w in _film(monkeypatch, 5.0, length_s=30.0)] == ["film_pace"] and "usual shot" not in _film(monkeypatch, 5.0, length_s=30.0)[0][1]      # its length still holds it, and only that is said


def test_a_film_that_stands_still_is_held_once_the_floor_is_proven(monkeypatch):
    assert _film(monkeypatch, 26.0) == [("film_pace", "26% of it stands still (at most 10)")] and _film(monkeypatch, 10.0) == []
    assert _film(monkeypatch, 26.0, proven=False) == [] and SH._STEPS_SEEN["SHPACE1"]["film"]["still_pct"] == 26.0      # until its exam: a number on the row, no hold


def test_the_cell_brings_the_pace_back_as_it_was(monkeypatch, setting):
    setting("FILM_PACE_HOLDS", "TRUE"); got = _film(monkeypatch, 5.0); assert got[0][0] == "film_pace" and "its usual shot 4.4 s (1.3 to 1.9)" in got[0][1] and "its longest shot 9 s (at most 6.7)" in got[0][1]


def test_the_judges_own_door_holds_the_same_gates_and_its_version_does_not_move(monkeypatch, tmp_path):
    from whatifs import release as REL
    v = FJ.version(); monkeypatch.setattr(FJ, "RECORD_ONLY", ()); assert FJ.version() == v; monkeypatch.undo()
    core.store().append("Specials", [{"ts": core.iso(), "id": "SHPACE2", "kind": "short", "format": "D", "made": core.iso(), "status": "MADE"}])
    monkeypatch.setattr(PD, "judge_ready", lambda f: (True, "")); monkeypatch.setattr(REL, "master", lambda row, path=None: ("x.mp4", "d")); monkeypatch.setattr(PD, "stills_answer", lambda f: ("void", {}))
    monkeypatch.setattr(FJ, "measures", lambda *a, **k: dict(M)); monkeypatch.setattr(FJ, "still_time", lambda p: 26.0); monkeypatch.setattr(FJ, "still_proven", lambda: False)
    st, ev = FJ.film_verdict("SHPACE2", "short"); assert st == "void" and "gates" not in ev, (st, ev)                 # past the gates: it waits for its stills answer
    monkeypatch.setattr(FJ, "still_proven", lambda: True); st, ev = FJ.film_verdict("SHPACE2", "short"); assert st == "fail" and ev["gates"] == ["still_time"], (st, ev)


def test_a_plan_is_not_held_for_its_pace_either(monkeypatch, setting):
    shots = [{"i": i, "type": "kling", "src": "picture", "start": 5.0 * i, "end": 5.0 * i + 5.0, "sight": f"s{i}"} for i in range(12)]; monkeypatch.setattr(AB, "cut_seen", lambda a, b: True); monkeypatch.setattr(AB, "explains", lambda s: True)
    r = AB.pace_report({"shots": shots, "seconds": 60.0}, "D"); assert r["median_s"] == 5.0 and r["in_pace"] is False and not [p for p in r["problems"] if "median" in p or "third of the Short" in p], r
    setting("FILM_PACE_HOLDS", "TRUE"); assert [p for p in AB.pace_report({"shots": shots, "seconds": 60.0}, "D")["problems"] if "median" in p]


def test_still_time_is_measured_on_the_file(tmp_path):
    p = str(tmp_path / "half.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=180x320:r=30:d=4", "-f", "lavfi", "-i", "color=c=gray:s=180x320:r=30:d=4", "-filter_complex", "[0][1]concat=n=2:v=1", "-pix_fmt", "yuv420p", p], check=True)
    assert 45 <= FJ.still_time(p) <= 55, FJ.still_time(p)


def test_a_still_film_is_cut_again_once_with_shorter_views_and_so_faster_moves():
    from whatifs import remake as RM
    k = RM.factor("26% of it stands still (at most 10)"); assert k is not None and 0.5 <= k < 1
