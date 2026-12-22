"""List 2, row 2 (23 Dec 2026, ruling 1): the still floor's own exam, a workflow step that pays nothing. It passes only when 31 of the study's 33 hits, the four labelled hits and
the named top stand inside FILM_STILL_MAX and the trial Short does not; until then the floor holds nothing. Offline: no film is fetched here."""
import json, os

import pytest, yaml

from whatifs import core, filmjudge as FJ, publicdoor as PD, stillexam as EX

M = {"median_shot_s": 1.0, "longest_shot_s": 3.0, "third_rate_per_10s": [9.0, 9.0, 9.0]}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(autouse=True)
def _cells(setting): setting("FILM_STILL_MAX", core.DEFAULTS["FILM_STILL_MAX"][0])


def _run(monkeypatch, tmp_path, still, trial=26.0, gone=()):
    """still = {id: percent}, 1 for every other film of theirs; `gone` = the ids that cannot be fetched."""
    kept = []; core.store().append("Specials", [{"ts": core.iso(), "id": "SHTRIAL", "kind": "short", "format": "D", "slate": "s1", "made": "2026-12-22 05:00:00", "file": "drive:abcdefgh", "status": "MADE"}])
    def fetch(vid, folder):
        if vid in gone: raise RuntimeError("not fetched")
        p = os.path.join(folder, vid + ".mp4"); open(p, "wb").write(b"x"); kept.append(p); return p
    def drive(fid, p): open(p, "wb").write(b"x"); kept.append(p); return p
    monkeypatch.setattr(EX, "fetch", fetch); monkeypatch.setattr("whatifs.publish.drive_download", drive); monkeypatch.setattr(FJ, "measures", lambda p, script="": dict(M))
    monkeypatch.setattr(FJ, "still_time", lambda p: trial if "SHTRIAL" in p else still.get(os.path.basename(p)[:-4], 1.0))
    row = EX.run(); assert kept and not [p for p in kept if os.path.exists(p)]                       # every film is deleted in the step
    return row["status"], json.loads(row["evidence"])


def test_the_set_is_the_papers_and_the_floor_opens_when_the_exam_passes(monkeypatch, tmp_path):
    js = EX.load(); assert len(js["hits"]) == 33 and len(set(js["hits"])) == 33 and set(js["must"]) == {"god9XI_o3S4", "G_ZdvyccHc8", "BffIITO6VRM", "yFVO4W0hyOg", "yGw0nhlUtkQ"} and not set(js["hits"]) & set(js["flops"])
    assert not FJ.still_proven(); st, ev = _run(monkeypatch, tmp_path, {}); assert st == "pass" and ev["hits_in"] == 33 and ev["trial"] == 26.0 and FJ.still_proven()


def test_a_labelled_hit_at_12_percent_fails_it_and_the_floor_stays_off(monkeypatch, tmp_path):
    st, ev = _run(monkeypatch, tmp_path, {"god9XI_o3S4": 12.0}); assert st == "fail" and "god9XI_o3S4" in ev["why"] and not FJ.still_proven() and FJ.still_miss(26.0) is False


def test_three_hits_over_it_or_a_trial_short_inside_it_or_a_film_not_read_fail_it(monkeypatch, tmp_path):
    three = dict.fromkeys(["9AXOjHwur_w", "O8W5uq0RzPg", "XlN1Ms4T6NU"], 15.0); two = dict(list(three.items())[:2])
    assert _run(monkeypatch, tmp_path, three)[0] == "fail" and _run(monkeypatch, tmp_path, two)[0] == "pass"
    assert _run(monkeypatch, tmp_path, {}, trial=6.0)[0] == "fail"
    st, ev = _run(monkeypatch, tmp_path, {}, gone=("9AXOjHwur_w", "O8W5uq0RzPg", "XlN1Ms4T6NU")); assert st == "fail" and ev["not_read"] == 3 and "not read" in ev["why"]


def test_a_floor_changed_after_the_exam_is_not_proven(monkeypatch, tmp_path, setting):
    _run(monkeypatch, tmp_path, {}); assert FJ.still_proven(); setting("FILM_STILL_MAX", "8"); assert not FJ.still_proven()


def test_the_workflow_is_hand_started_and_holds_no_seller_key():
    y = open(os.path.join(ROOT, ".github", "workflows", "still_exam.yml"), encoding="utf-8").read(); wf = yaml.safe_load(y); assert set(wf[True]) == {"workflow_dispatch"} and wf["permissions"] == {"contents": "read"}
    assert "python -m whatifs.stillexam" in y and not [k for k in ("ANTHROPIC_KEY", "GEMINI_KEY", "FAL_KEY", "ELEVEN") if k in y]
