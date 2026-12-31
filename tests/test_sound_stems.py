"""SOUND S2 (13 Dec 2026, the desk's design): with the tight gaps back (SHORT_GAP_MAX_S 0.25) a Short has too little pause to read its music bed
on the file - check short_bed reads the bed and the voice on the mix's stems (shortab.mix writes them, shorts2.make names them in the plan) and
the file must carry that bed at the same pause instants; every clip sound is laid; an older file without stems is read as before. And one Short
made under the SHIPPED cells (not the older tests' OLD_UPDATE1) passes short_bed and short_scenes, so the suite sees the shipped pair."""
import copy
import os

from tests.conftest import OLD_UPDATE1
from tests.test_job3_short_formats import again, live, script
from whatifs import clipsound as CS, contract as CON, core, shortab as AB, shorts2 as SH
from whatifs.org import shortseat as SEAT


def shipped(setting):
    """Every cell the older tests hold back (OLD_UPDATE1) as it ships, and the clip market as it runs live."""
    for k in OLD_UPDATE1:
        if k in core.DEFAULTS and k != "UPDATE1_DONE": setting(k, core.DEFAULTS[k][0])
    live(setting); setting("MOTION_LADDER_ON", "TRUE")


def made(tmp_path, setting, fmt, ep):
    import pytest
    d = str(tmp_path / "_clip_sound"); os.makedirs(d, exist_ok=True); mp = pytest.MonkeyPatch(); mp.setattr(CS, "_cache_dir", lambda: d)      # its own clip sounds
    try:
        sc = script(fmt); wd = str(tmp_path / ep); os.makedirs(wd)
        v = SH.voice(sc, ep, wd); pl = SEAT.shape(SH.plan(sc, v["timeline"], fmt), sc, fmt); m = SH.make(sc, v, pl, ep, wd)
    finally: mp.undo()
    return sc, v, pl, m, wd


def rows(m, u, pl, fmt, ep):
    fctx = {"ep": ep, "short_file": {"path": m["path"], "units": u, "sound": m["sound"], "format": fmt, "plan": pl}}
    return {r["feature"]: (r["status"], r["evidence"]) for r in CON.run("short_file", fctx, ep, write=False)["rows"]}


def test_the_shipped_pair_reads_the_bed_on_its_stems_lays_every_clip_sound_and_fails_a_file_without_that_bed(tmp_path, setting):
    shipped(setting); setting("SHORT_BED_UNDER_DB", "17"); setting("SHORT_GAP_MAX_S", "0.25"); setting("CLIP_SOUND_ON", "TRUE")
    setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")
    sc, v, pl, m, wd = made(tmp_path, setting, "A", "SHS2A"); u = v["timeline"]["units"]
    pause = sum(b - a for a, b in AB.bed_spans(u, pl)); assert pause < CS.BED_MIN_S, pause                    # the tight gaps: too little pause to read the bed on the file
    paid = [s for s in pl["shots"] if s.get("src") != "loop" and s.get("type") != "still"]
    assert sorted(pl["stems"]) == ["bed", "clips", "voice"] and all(os.path.isfile(p) for p in pl["stems"].values()), pl["stems"]
    assert m["clip_sounds"] == len(pl["sounds"]["clips"]) == len(paid), (m["clip_sounds"], len(paid))       # every clip sound is laid
    br = AB.bed_report(m["path"], u, pl)
    assert br["problems"] == [] and br["read"] == "stems" and abs(br["carry_db"]) <= 1.0 and br["carry_s"] > 0, br      # BY DESIGN 27 Dec: the bed stem is ducked in the voice band while anybody speaks (voiceheard), so its whole-file level reads deeper than the 17 dB it lies at in the pauses - still inside BED_UNDER, as problems == [] says
    print("SOUND S2 stems reading:", {k: br[k] for k in ("voice_db", "bed_db", "under_db", "carry_db", "carry_s", "pause_s")})
    st, ev = rows(m, u, pl, "A", "SHS2A")["short_bed"]; assert st == CON.PASS and "read on its stems" in ev, ev
    pieces = CS.short_pieces(pl["shots"], m["parts"]["clips"], copy.deepcopy(pl), u, wd, "SHS2A"); assert len(pieces) == len(paid)      # found again, nothing bought
    bed = os.path.join(wd, "bed.wav")
    import numpy as np, soundfile as sf
    x, r = sf.read(bed); nobed = os.path.join(wd, "nobed.wav"); sf.write(nobed, np.zeros_like(x, dtype=np.float32), r)
    def remade(name, bed_, under):                                                                     # the same parts mixed and mastered again, the plan's stems kept
        mx = AB.mix(bed_, v["wav"], os.path.join(wd, name + "mix.wav"), under_db=under, clips=pieces, sounds=pl["sounds"]); AB.master(mx, u)
        return AB.bed_report(again(m, pl, os.path.join(wd, name + ".mp4"), snd=mx), u, pl)
    same = remade("same", bed, 17.0); assert same["problems"] == [] and abs(same["carry_db"]) <= 1.0, same       # the bed as made: carried
    for name, bed_, under in (("nobed", nobed, 17.0), ("loud", bed, 5.0), ("quiet", bed, 29.0)):                  # no bed; the bed 12 dB over or under its stems
        rr = remade(name, bed_, under); print("SOUND S2", name, {k: rr.get(k) for k in ("under_db", "carry_db", "carry_s", "problems")})
        assert any("the file does not carry the bed its stems hold" in p for p in rr["problems"]) and abs(rr["carry_db"]) > AB.CARRY_DB, (name, rr)
    old = dict(pl); old.pop("stems")                                                                   # an older file (no stems): today's reading
    r0 = AB.bed_report(m["path"], u, old); assert "read" not in r0 and "carry_db" not in r0, r0
    sd = dict(pl["sounds"], skip=[q for q in pl["sounds"]["skip"] if q not in pl["sounds"]["clips"]])                 # BED_MIN_S of pause or more: today's path, stems or not
    wide = [dict(q, start=float(q["start"]) + 0.3, end=float(q["end"]) - 0.3) for q in u if float(q["end"]) - float(q["start"]) > 1.0]
    pw, ow = dict(pl, sounds=sd), dict(old, sounds=sd); assert sum(b - a for a, b in AB.bed_spans(wide, pw)) >= CS.BED_MIN_S, AB.bed_spans(wide, pw)
    assert AB.bed_report(m["path"], wide, pw) == AB.bed_report(m["path"], wide, ow) and "read" not in AB.bed_report(m["path"], wide, pw)


def test_a_short_made_under_the_shipped_cells_passes_short_bed_and_short_scenes(tmp_path, setting):
    shipped(setting); setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")
    assert core.DEFAULTS["SHORT_GAP_MAX_S"][0] == "0.25" and core.DEFAULTS["SHORT_BED_UNDER_DB"][0] == "17"
    sc, v, pl, m, wd = made(tmp_path, setting, "B", "SHS2B"); u = v["timeline"]["units"]
    rw = rows(m, u, pl, "B", "SHS2B")
    for f in ("short_bed", "short_scenes"): assert rw[f][0] == CON.PASS, (f, rw[f])
    assert f"floor {AB.CUT_MIN:g}" in rw["short_scenes"][1] and "weakest planned cut" in rw["short_scenes"][1], rw["short_scenes"]      # SOUND S1: how near the pictures come
