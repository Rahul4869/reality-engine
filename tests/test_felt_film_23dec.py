"""FELT (23 Dec 2026): ONE WHOLE SHORT OF THE NEW FORM, made offline by the real run (shorts2.run) - the writer's film, the voice, the gate, the pictures, the clips, the words, the effects, the cues -
on real banked clips and pictures, and the film judge's own measures asked of the file. Nothing is bought."""
import json, os, shutil
import pytest
from whatifs import core, felt as FELT, filmjudge as FJ, governor as G, looks as LK, shortab as AB, shorts2 as SH
from tests.test_cuts_22dec import PACE, _film


@pytest.fixture(autouse=True)
def _as_it_ships(setting):
    for k in ("SHORT_WPS", "SHORT_LUFS", "SHORT_TRUE_PEAK_DB", "SHORT_END_WITHIN_DB", "SHORT_BED_PAD_ON", "SHORT_TITLE_KEPT_ON", "SHORT_NAME_MARK_ON"): setting(k, core.DEFAULTS[k][0])      # the older tests' lumps keep the ones of before


def test_a_whole_felt_short_meets_the_film_judges_own_gates(monkeypatch, tmp_path, setting):
    monkeypatch.setattr(FELT, "unchecked", lambda: "")      # FELT2: as if the fact look-up were in - without it no felt Short starts (tests/test_felt2_23dec.py)
    monkeypatch.setattr(G, "d_clip_s", lambda now=None: 12 * LK.clip_s()); setting("FELT_FORM_ON", "TRUE"); seen, joined = [], []; look, join = SH._picture_eye, SH._assemble
    monkeypatch.setattr(SH, "_picture_eye", lambda *a, **k: (seen.append(k.get("shot")), look(*a, **k))[1]); monkeypatch.setattr(SH, "_assemble", lambda *a, **k: (joined.append(dict(k, ass_=str(a[3]).strip("'").replace("\\:", ":"))), join(*a, **k))[1])
    monkeypatch.setattr(SH, "_sight_still", lambda *a, **k: pytest.fail("a man was shown as a still moved by code"))
    if os.environ.get("FELT_FILM"):      # by hand: any other film of the order, as JSON
        from whatifs import fakes
        monkeypatch.setattr(fakes, "_fake_short", lambda prompt: open(os.environ["FELT_FILM"], encoding="utf-8").read())
    pl, m, got = _film(monkeypatch, tmp_path, setting, "SHFELTALL"); cams = {s["cam"] for s in pl["shots"] if s["src"] == "picture"}
    keep = os.environ.get("FELT_KEEP")
    if keep: shutil.copyfile(got["path"], os.path.join(keep, os.path.basename(os.environ.get("FELT_FILM") or "thundercloud.json").replace(".json", ".mp4")))
    print("MEASURED", {k: m[k] for k in m}, "planned", len(pl["shots"]) - 1, "cuts,", len(cams), "cameras")
    assert pl["felt"] and len(cams) == 12 == got["m"]["clips"] == got["m"]["pictures"] and seen and all(s and s["felt"] for s in seen)
    assert [k for k in FJ.code_gates(m) if k in PACE] == [], m      # the gates the plan answers for; frame 1's light belongs to the banked pictures, the words to the stand-in voice
    assert joined[0]["pl"] is pl and AB.pace_report(pl, "D")["in_pace"]
    assert not [k for k in FJ.code_gates(m) if k not in PACE + ("words_per_s",)], m
    from tests.test_felt2_23dec import _ink, _touches
    ink = _ink(joined[0]["ass_"], pl, 1080, 1920); hits = _touches(ink, pl, 1080, 1920)      # FELT2: no text over his face - by the boxes the words were laid by, and by the finder on the finished film itself
    import cv2
    cap = cv2.VideoCapture(got["path"]); n = seen_ = 0; over = []; step = float(os.environ.get("FELT_STEP") or 0.5)
    while n * step < m["length_s"] - 0.1:
        cap.set(cv2.CAP_PROP_POS_MSEC, 1000.0 * n * step); ok, im = cap.read(); at = n * step; n += 1; b = FELT.face_box(im) if ok else None; seen_ += bool(b)
        if b: over += [(round(at, 2), st) for a, e, st, x in ink if a <= at < e and b[0] * 1080 < x[2] and b[2] * 1080 > x[0] and b[1] * 1920 < x[3] and b[3] * 1920 > x[1]]
    cap.release(); print("FACES", len(pl["felt"]["faces"]), "of", len(pl["shots"]), "shots hold one; texts", len(ink), "touching", len(hits), "; on the finished film", len(over), "touch one in", seen_, "of", n, "frames that show one", over[:6]); assert hits == [] and over == [], (hits, over)
    r = AB.scenes_report(got["path"], pl, "D"); assert r["problems"] == [] and r["planned"] == len(pl["felt"]["rungs"]), r      # its scenes are its rungs; a flash is no scene
    row = [x for x in core.store().rows("Specials") if x.get("id") == "SHFELTALL"][-1]; assert "HELD" not in str(row.get("why") or row.get("note") or "") and str(row.get("status")) != "held", row
    print("ROW", {k: str(row.get(k))[:90] for k in ("status", "made", "why", "note")})


def test_two_felt_shorts_in_a_row_are_two_films(monkeypatch, tmp_path, setting):
    setting("FELT_FORM_ON", "TRUE"); from whatifs.fakes import _fake_short
    a, b = (json.loads(_fake_short(f"SHORT FORMAT: D\nPREMISE: What if x?\nEARLIER SHORTS (format: opener): {e}\n")) for e in ("", "D: Jump into a thundercloud, and you fall up.")); assert a["title"] != b["title"] and all(FELT.misses(FELT.carry(dict(x, cams_most=12))) == [] for x in (a, b))
