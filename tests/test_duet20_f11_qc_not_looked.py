"""DUET 20 finding 11: the long video's final check is kept for a retry over the same master (LIST D, D3) only when the picture judge LOOKED.
qc.vision_check says it did not look in its info - "no frames", or "unavailable" while QC_VISION_REQUIRED is FALSE - with no problem; such a pass
is neither kept nor read back from an older record: a retry asks the judge again. A check the judge looked at is kept as before. Fake mode."""
import inspect
from whatifs import episode as EP, qc as QC


def _chk(vision, problems=()): return {"ok": not problems, "problems": [{"code": c} for c in problems], "info": {"vision": vision}}


def test_the_judges_own_not_looked_words_are_not_kept(setting, monkeypatch, tmp_path):
    no_frames = QC.vision_check(str(tmp_path / "none.mp4"), [], [], "EPX")[1]["vision"]                   # the words qc writes, read from qc itself
    setting("QC_VISION_ON", "TRUE"); setting("QC_VISION_REQUIRED", "FALSE")
    import whatifs.models as M
    monkeypatch.setattr(QC, "probe_dur", lambda p: 30.0); monkeypatch.setattr(M, "ask_vision", lambda *a, **k: None)
    monkeypatch.setattr(QC.subprocess, "run", lambda cmd, **k: open(cmd[-1], "wb").write(b"\xff\xd8jpg"))
    units = [{"start": 0.0, "end": 3.0, "text": "a line"}]; shots = [{"type": "still"}]
    vp, vi = QC.vision_check(str(tmp_path / "m.mp4"), units, shots, "EPX")
    assert vp == [] and vi["vision"] == "unavailable", (vp, vi)
    for said in (no_frames, vi["vision"]):
        assert not EP._qc_keepable(_chk(said)), said


def test_a_check_the_judge_looked_at_is_kept():
    assert EP._qc_keepable(_chk("12 frames, 0 weak match, 0 defects"))
    assert EP._qc_keepable(_chk("12 frames, 4 weak match, 0 defects", problems=("vision_mismatch",)))
    assert not EP._qc_keepable(_chk("unavailable", problems=("vision_unavailable",)))                    # D3 as before
    assert EP._qc_keepable({"ok": False, "problems": [{"code": "black_frames"}], "info": "planted"})          # an info that is no dict (tests/test_v12_owner.py plants one): kept as before, never a crash


def test_both_the_keeping_and_the_reading_ask_it():
    src = inspect.getsource(EP._finish)
    assert "if msha and _qc_keepable(chk):" in src
    assert "isinstance(q_.get(\"chk\"), dict) and _qc_keepable(q_[\"chk\"])" in src                      # an older record of a not-looked pass is asked again
