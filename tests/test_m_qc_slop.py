"""Job 26 T16 (F55, F58): the picture QC never passes a film it did not look at, and the slop score is kept when its row cannot be written. Fake mode."""
from whatifs import qc as QC, slop as SLP, contract as CON
import whatifs.models as M


def _frames(monkeypatch):
    monkeypatch.setattr(QC, "probe_dur", lambda p: 30.0)
    monkeypatch.setattr(QC.subprocess, "run", lambda cmd, **k: open(cmd[-1], "wb").write(b"\xff\xd8jpg"))


UNITS = [{"start": i * 3.0, "end": i * 3.0 + 2.5, "text": f"line {i}"} for i in range(8)]


def test_no_frames_is_vision_unavailable(setting, monkeypatch, tmp_path):
    setting("QC_VISION_ON", "TRUE"); setting("QC_VISION_REQUIRED", "TRUE")
    probs, info = QC.vision_check(str(tmp_path / "none.mp4"), [], [], "EPX")                       # no units: nothing to look at
    assert [p["code"] for p in probs] == ["vision_unavailable"] and info["vision"] == "unavailable", (probs, info)
    monkeypatch.setattr(QC, "probe_dur", lambda p: 30.0)
    monkeypatch.setattr(QC.subprocess, "run", lambda cmd, **k: None)                                # ffmpeg made no frame
    probs, info = QC.vision_check(str(tmp_path / "m.mp4"), UNITS, [{"type": "still"}] * 8, "EPX")
    assert [p["code"] for p in probs] == ["vision_unavailable"] and info["vision"] == "unavailable", (probs, info)
    setting("QC_VISION_REQUIRED", "FALSE")                                                          # his switch: no hold, and the words still say it did not look
    probs, info = QC.vision_check(str(tmp_path / "m.mp4"), UNITS, [{"type": "still"}] * 8, "EPX")
    assert probs == [] and info["vision"] == "unavailable"


def test_a_frame_with_no_score_is_not_a_pass(setting, monkeypatch, tmp_path):
    setting("QC_VISION_ON", "TRUE"); setting("QC_VISION_REQUIRED", "TRUE"); _frames(monkeypatch)
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: {"frames": [{"i": i, "artifact": False, "note": ""} for i in range(8)]})
    probs, info = QC.vision_check(str(tmp_path / "m.mp4"), UNITS, [{"type": "still"}] * 8, "EPX")
    assert [p["code"] for p in probs] == ["vision_unavailable"] and info["vision"] == "unavailable", (probs, info)
    monkeypatch.setattr(M, "ask_vision", lambda *a, **k: {"frames": [{"i": i, "match": 9, "artifact": False} for i in range(8)]})
    probs, info = QC.vision_check(str(tmp_path / "m.mp4"), UNITS, [{"type": "still"}] * 8, "EPX")      # guard: a scored look passes as before
    assert probs == [] and info["vision"].endswith("0 weak match, 0 defects"), (probs, info)


def test_a_failed_slop_write_keeps_the_score(setting, monkeypatch):
    setting("SLOP_GUARD_ON", "TRUE")
    keys = ("slop", "still", "motion", "template_sim", "voice_flatness", "opening_repeat", "fingerprint", "opening")
    monkeypatch.setattr(SLP, "score", lambda *a, **k: {**{k: 0.1 for k in keys}, "slop": 12, "still_share": 0.1})

    class Broken:
        def append(self, *a, **k): raise RuntimeError("sheet down")
    monkeypatch.setattr(SLP, "store", lambda: Broken())
    r = SLP.record(UNITS, [{"type": "still"}] * 8, "EPX")
    assert r.get("slop") == 12, r
    assert CON.p_slop({"qc_info": {"slop": r.get("slop")}})[0] == CON.PASS


def test_a_switched_off_slop_guard_holds_nothing(setting):
    setting("SLOP_GUARD_ON", "FALSE")
    assert CON.p_slop({"qc_info": {}}) == (CON.NA, "the slop guard is off")
    setting("SLOP_GUARD_ON", "TRUE")                                                                # guard: on and unscored is still held
    assert CON.p_slop({"qc_info": {}})[0] == CON.FAIL
