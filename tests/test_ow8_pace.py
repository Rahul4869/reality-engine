"""List 2, row 1 (23 Dec 2026, ruling 1 after the study of the top channels): the pace of a film is recorded and holds nothing (at most 5 of 33 hits would pass its three
numbers). Still time is a record too (the desk, 23 Dec 2026: no public film is downloaded, so it gets no exam): a film of OURS over FILM_STILL_MAX is cut again once, for
Rs 0, and goes on whatever comes of it. Offline."""
import json, subprocess

import pytest

from whatifs import core, filmjudge as FJ, publicdoor as PD, shortab as AB, shorts2 as SH
from tests.s1j_kit import GOOD
from tests.test_b1b_second_look import OK, _run

M = {"length_s": 60.0, "cuts": 13, "median_shot_s": 4.4, "longest_shot_s": 9.0, "third_rate_per_10s": [2.0, 2.0, 2.0], "first_change_s": 2.0, "last_shot_s": 3.0, "frame0_light": 120.0, "fade": False, "words_per_s": 2.9}


@pytest.fixture(autouse=True)
def _as_it_ships(setting, monkeypatch):
    monkeypatch.setattr(SH, "_STEPS_SEEN", {})      # another file's film of the same number leaves its steps in this process
    for k in ("FILM_PACE_HOLDS", "FILM_STILL_MAX"): setting(k, core.DEFAULTS[k][0])


def _film(monkeypatch, still, **m):
    monkeypatch.setattr(FJ, "measures", lambda *a, **k: dict(M, **m)); monkeypatch.setattr(FJ, "still_time", lambda p: still); SH._STEPS_SEEN.pop("SHPACE1", None)
    return SH._film_pace("x.mp4", "", "D", "SHPACE1")


def test_a_slow_film_that_moves_is_not_held_and_its_numbers_stand_on_its_row(monkeypatch):
    assert _film(monkeypatch, 5.0) == []
    assert SH._STEPS_SEEN["SHPACE1"]["film"] == {"median_shot_s": 4.4, "longest_shot_s": 9.0, "third_rate_per_10s": [2.0, 2.0, 2.0], "still_pct": 5.0}
    assert [k for k, _w in _film(monkeypatch, 5.0, length_s=30.0)] == ["film_pace"] and "usual shot" not in _film(monkeypatch, 5.0, length_s=30.0)[0][1]      # its length still holds it, and only that is said


def test_a_film_that_stands_still_is_never_held_for_it(monkeypatch):
    assert _film(monkeypatch, 26.0) == [] and SH._STEPS_SEEN["SHPACE1"]["film"]["still_pct"] == 26.0      # a number on its row


def _whole(monkeypatch, tmp_path, setting, sid, *still):
    """One whole Short, offline: what its film reads for still time at each look, how often it was made and what was bought."""
    monkeypatch.setattr(SH, "launch_slate", lambda path=None: []); monkeypatch.setattr(FJ, "measures", lambda path, script="": dict(GOOD)); n, makes, real = [], [], SH.make
    monkeypatch.setattr(FJ, "still_time", lambda p: (n.append(p), still[min(len(n), len(still)) - 1])[1])
    def make(sc, v, pl, ep, wd, **k):
        makes.append([dict(s) for s in pl["shots"]])
        if len(makes) == 2 and still[-1] is None: raise RuntimeError("ffmpeg broke")
        core.flush_costs(); paid = len(core.store().rows("Cost_Log")); out = real(sc, v, pl, ep, wd, **k); core.flush_costs()
        assert len(makes) < 2 or len(core.store().rows("Cost_Log")) == paid, core.store().rows("Cost_Log")[paid:]      # Rs 0
        return out
    monkeypatch.setattr(SH, "make", make); _r, row, _n, sent, clips, _a = _run(monkeypatch, tmp_path, setting, sid, OK); return row, makes, clips, sent


def test_a_still_film_of_ours_is_cut_again_once_for_nothing_and_goes_on(monkeypatch, tmp_path, setting):
    row, makes, clips, sent = _whole(monkeypatch, tmp_path, setting, "SH202612231301", 26.0, 6.0); st = json.loads(row["steps"])
    assert len(makes) == 2 and len(makes[1]) > len(makes[0]) and len(clips) == len([s for s in makes[0] if s["type"] == "kling" and s["src"] not in ("same", "loop")])      # more cuts, no clip bought twice
    assert st["still_cut"] == 26.0 and st["film"]["still_pct"] == 6.0 and "remake" not in st and "HELD" not in row["status"], row                                             # the one remake for a real fault is not used up


def test_still_over_the_line_after_its_cut_it_goes_on(monkeypatch, tmp_path, setting):
    row, makes, _c, sent = _whole(monkeypatch, tmp_path, setting, "SH202612231401", 26.0); assert len(makes) == 2 and "HELD" not in row["status"] and not [k for k, _t, _d in sent if k == "special_held"], row


def test_a_cut_that_breaks_leaves_the_film_as_it_was(monkeypatch, tmp_path, setting):
    row, makes, _c, _s = _whole(monkeypatch, tmp_path, setting, "SH202612231501", 26.0, None); st = json.loads(row["steps"])
    assert len(makes) == 2 and row["made"] and "HELD" not in row["status"] and "FAILED" not in row["status"] and "still_cut" not in st, row


def test_the_cell_at_0_or_the_remake_off_cuts_nothing(monkeypatch, tmp_path, setting):
    setting("FILM_STILL_MAX", "0"); assert len(_whole(monkeypatch, tmp_path, setting, "SH202612231601", 26.0)[1]) == 1


def test_no_public_film_is_downloaded_by_anything_here():
    """The desk, 23 Dec 2026: our own rule and YouTube's terms."""
    import glob, os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); files = [f for g in ("whatifs/**/*.py", "tools/**/*", ".github/workflows/*.yml", "*.txt", "*.lock") for f in glob.glob(os.path.join(root, g), recursive=True) if f.endswith((".py", ".yml", ".txt", ".lock"))]
    assert len(files) > 100 and [os.path.relpath(f, root) for f in files if "yt_dlp" in (t := open(f, encoding="utf-8").read()) or "yt-dlp" in t] == [] and not os.path.exists(os.path.join(root, ".github", "workflows", "still_exam.yml"))


def test_the_cell_brings_the_pace_back_as_it_was(monkeypatch, setting):
    setting("FILM_PACE_HOLDS", "TRUE"); got = _film(monkeypatch, 5.0); assert got[0][0] == "film_pace" and "its usual shot 4.4 s (1.3 to 1.9)" in got[0][1] and "its longest shot 9 s (at most 6.7)" in got[0][1]


def test_the_judges_own_door_holds_the_same_gates_and_its_version_does_not_move(monkeypatch, tmp_path):
    from whatifs import release as REL
    v = FJ.version(); monkeypatch.setattr(FJ, "RECORD_ONLY", ()); assert FJ.version() == v; monkeypatch.undo()
    core.store().append("Specials", [{"ts": core.iso(), "id": "SHPACE2", "kind": "short", "format": "D", "made": core.iso(), "status": "MADE"}])
    monkeypatch.setattr(PD, "judge_ready", lambda f: (True, "")); monkeypatch.setattr(REL, "master", lambda row, path=None: ("x.mp4", "d")); monkeypatch.setattr(PD, "stills_answer", lambda f: ("void", {}))
    monkeypatch.setattr(FJ, "measures", lambda *a, **k: dict(M)); monkeypatch.setattr(FJ, "still_time", lambda p: 26.0)
    st, ev = FJ.film_verdict("SHPACE2", "short"); assert st == "void" and "gates" not in ev, (st, ev)                 # past the gates, still as it stands: it waits for its stills answer
    monkeypatch.setattr(FJ, "measures", lambda *a, **k: dict(M, length_s=30.0)); st, ev = FJ.film_verdict("SHPACE2", "short"); assert st == "fail" and ev["gates"] == ["length_s"] and ev["measures"]["still_pct"] == 26.0, (st, ev)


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
