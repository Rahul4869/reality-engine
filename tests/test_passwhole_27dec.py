"""A film's pass is kept whole, however long its judge's notes are. See docs/CURRENT/SYSTEM.md."""
# 27 Dec 2026, seen in 20 practice days: a stage film's check notes some 300 soft remarks; the row was cut at 2,000 letters in the middle of its JSON, its digest was gone, and the door held every long film ("the pass is for another cut").
import json
from whatifs import publicdoor as DOOR, release as REL


def _pass(tmp_path, **more):
    p = tmp_path / "film.mp4"; p.write_bytes(b"the film"); d = REL.sha(str(p))
    ev = {"digest": d, "measures": {"lufs": -14.0, "soft": [f"row {i}: the same view and size as the shot before" for i in range(300)]}, "faults": [], "why": "code and two looks: no fault found. " * 60, **more}
    DOOR.record("SCWHOLE1", "pass", ev, d, "j1"); return str(p), d


def test_a_pass_with_hundreds_of_notes_still_opens_the_door(tmp_path):
    path, d = _pass(tmp_path)
    assert DOOR.verdict("SCWHOLE1") == ("pass", d)
    assert DOOR.may_go_public("SCWHOLE1", "R9", path, "setfilm") == (True, "pass")


def test_what_is_kept_can_be_read_and_fits_its_cell(tmp_path):
    mend = [{"line": i, "why": "the hand is out of the picture " * 4} for i in range(40)]
    _path, d = _pass(tmp_path, mend=mend); s = DOOR._rows("SCWHOLE1", DOOR.VERDICT)[-1]["evidence"]; ev = json.loads(s)
    assert len(s) <= 2000 and ev["digest"] == d and ev["judge_version"] == "j1" and ev["measures"]["lufs"] == -14.0
    assert ev["mend"] and all(m in mend for m in ev["mend"])      # what is to be mended is never half a sentence; the rest is seen again by the next look


def test_a_short_record_is_kept_letter_for_letter():
    ev = {"digest": "a" * 64, "soft": ["one"], "n": 3}
    DOOR._put("SCWHOLE2", DOOR.VERDICT, "pass", ev); assert json.loads(DOOR._rows("SCWHOLE2", DOOR.VERDICT)[-1]["evidence"]) == ev


def test_whatever_is_in_it_the_record_stays_readable():
    ev = {"digest": "b" * 64, **{f"k{i}": "x" * 900 for i in range(60)}}
    DOOR._put("SCWHOLE3", DOOR.VERDICT, "pass", ev); s = DOOR._rows("SCWHOLE3", DOOR.VERDICT)[-1]["evidence"]
    assert len(s) <= 2000 and json.loads(s)["digest"] == "b" * 64
