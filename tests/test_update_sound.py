"""UPDATE 1 U12-U16 (13 Dec 2026, the winners' sound measured: H/NOTES/STEP1_WHAT_WINS/SOUND_OF_WINNERS_13DEC.md): a Short is written and directed
for about 3 words a second (U12); its bed is beat-led, no held note, 20 dB under the voice (U13); no fade-out - its last 0.3 s within 13 dB of the
speaking level so the loop joins (U14); mastered to -14 LUFS with its true peak at -1 dBTP or under, read on the made file (U15); its first word by
0.4 s (U16)."""
import numpy as np
import soundfile as sf

from tests.test_job3_short_formats import made_a
from whatifs import contract as CON, core, eleven as EL, formats as FMT, shortab as AB, shortvoice as SV
from whatifs.org import shortseat as SEAT


def winners(setting):
    for k, v in (("SHORT_WPS", "3.0"), ("SHORT_BED_PAD_ON", "FALSE"), ("SHORT_LUFS", "-14"), ("SHORT_TRUE_PEAK_DB", "-1"), ("SHORT_END_WITHIN_DB", "13"),
                 ("SHORT_BED_UNDER_DB", "17"), ("SHORT_VOICE_BY_S", "0.4")): setting(k, v)


def test_the_cells_ship_as_measured():
    d = core.DEFAULTS
    assert (d["SHORT_WPS"][0], d["SHORT_BED_PAD_ON"][0], d["SHORT_LUFS"][0], d["SHORT_TRUE_PEAK_DB"][0], d["SHORT_END_WITHIN_DB"][0], d["SHORT_BED_UNDER_DB"][0],
            d["SHORT_VOICE_BY_S"][0]) == ("3.0", "FALSE", "-14", "-1", "13", "17", "0.4")


def test_u12_the_script_is_written_and_the_guide_directed_for_three_words_a_second(setting):
    setting("SHORT_WPS", "0"); before = FMT.short_brief("A", "you_pov"); slow = [d["pace"] for d in SV.plan(["One.", "Two.", "Three.", "Four."], "A", labels=["0", "1", "2", "3"])]
    winners(setting); lo, hi = FMT.short_len("A")
    assert SEAT._wps() == 3.0 and f"{int(hi * 3.0 * 0.85)}" in FMT.short_brief("A", "you_pov") and FMT.short_brief("A", "you_pov") != before
    fast = [d["pace"] for d in SV.plan(["One.", "Two.", "Three.", "Four."], "A", labels=["0", "1", "2", "3"])]
    assert "unhurried" in slow and "unhurried" not in fast and any("brisk" in p for p in fast), (slow, fast)


def _bed(setting, pad):
    import tempfile, os
    setting("SHORT_BED_PAD_ON", "TRUE" if pad else "FALSE"); setting("SOUND_ON", "FALSE")
    p = os.path.join(tempfile.mkdtemp(), "bed.wav"); AB.music_bed(12.0, [4.0, 8.0], "EPBED", p)
    x, r = sf.read(p); x = x.mean(1); w = int(0.05 * r)
    rms = np.array([np.sqrt(np.mean(x[i:i + w] ** 2)) for i in range(0, len(x) - w, w)])
    return float(np.percentile(rms, 10) / np.median(rms))


def test_u13_the_bed_is_beat_led_with_no_held_note_and_the_prompts_say_so(setting):
    held, beat = _bed(setting, True), _bed(setting, False)
    assert held > 0.5 and beat < 0.35, (held, beat)                       # a held pad never dips; the plucked beat dies away inside each beat
    for m in ("A", "B"): assert "no sustained pads" in EL.MOOD[m] and "no drones" in EL.MOOD[m]


def test_u13_to_u16_a_made_short_is_dry_does_not_fade_is_mastered_and_speaks_at_once(tmp_path, setting):
    winners(setting)
    sc, v, pl, m, wd = made_a(tmp_path, setting, ep="SHU13")
    u = v["timeline"]["units"]
    br = AB.bed_report(m["path"], u, pl); assert br["problems"] == [] and 14.0 <= br["under_db"] <= 20.0, br      # the shipped 17 (13 Dec 2026; was 20), 3 dB either side
    lu, pk = AB.loudness(m["path"]); assert -15.0 <= lu <= -13.0 and pk <= -0.7, (lu, pk)
    ed = AB.end_db(m["path"], u); assert ed is not None and ed <= 13.0, ed
    assert float(u[0]["words"][0]["s"] if u[0].get("words") else u[0]["start"]) <= 0.4
    ctx = {"ep": "SHU13", "short": {"script": sc, "format": "A"}, "short_file": {"path": m["path"], "units": u, "plan": pl}}
    res = CON.p_short_sound(ctx); assert res[0] == CON.PASS and "LUFS" in res[1] and "under the speaking level" in res[1], res


def test_u14_u15_the_check_fails_a_file_that_fades_or_is_too_quiet(tmp_path, setting, monkeypatch):
    winners(setting)
    sc, v, pl, m, wd = made_a(tmp_path, setting, ep="SHU14")
    u = v["timeline"]["units"]; ctx = {"ep": "SHU14", "short": {"script": sc, "format": "A"}, "short_file": {"path": m["path"], "units": u, "plan": pl}}
    monkeypatch.setattr(AB, "loudness", lambda path: (-20.0, -6.0))                                       # THE ONE PR (the desk's ruling) - pins moved by design: today's
    r = CON.p_short_sound(ctx); assert r[0] == CON.PASS and "-20.0 LUFS loud, outside -16 to -12 (recorded, no hold)" in r[1], r      # numbers aim and are recorded, never a new hold
    monkeypatch.setattr(AB, "loudness", lambda path: (-14.0, -1.0)); monkeypatch.setattr(AB, "end_db", lambda path, units: 19.3)
    r = CON.p_short_sound(ctx); assert r[0] == CON.PASS and "fade to 19.3 dB" in r[1] and "recorded, no hold" in r[1], r
    monkeypatch.setattr(AB, "end_db", lambda path, units: 5.0)
    for s0, verdict in ((0.6, CON.PASS), (1.2, CON.FAIL)):                                                  # U16: the first word's aim 0.4 s; the hold stays past 1.0 s
        u2 = [dict(u[0], start=s0, words=[dict(w, s=s0 + w["s"] - u[0]["words"][0]["s"]) for w in u[0].get("words") or []])] + u[1:]
        r = CON.p_short_sound(dict(ctx, short_file=dict(ctx["short_file"], units=u2))); assert r[0] == verdict and ("past the aim of 0.4 s" in r[1] or verdict == CON.FAIL), (s0, r)


def test_u14_u15_master_lifts_a_fading_end_and_sets_the_loudness(tmp_path, setting):
    winners(setting)
    r = 48000; t = np.arange(int(6 * r)) / r; voice = 0.3 * np.sin(2 * np.pi * 220 * t) * (t < 4.5); bed = 0.02 * np.sin(2 * np.pi * 110 * t)
    p = str(tmp_path / "m.wav"); sf.write(p, np.stack([voice + bed] * 2, 1).astype(np.float32), r)
    units = [{"start": 0.0, "end": 4.5, "text": "x"}]
    assert AB.end_db(p, units) > 20                                       # the bed alone after the last word: about 23 dB under
    out = AB.master(p, units)
    assert out["end_db"] <= 13.0 and -15.0 <= out["lufs"] <= -13.0 and out["peak"] <= -0.7, out
    setting("SHORT_LUFS", "0"); setting("SHORT_END_WITHIN_DB", "0"); sf.write(p, np.stack([voice + bed] * 2, 1).astype(np.float32), r)
    o2 = AB.master(p, units); assert o2["lufs"] is None and o2["peak"] is None and o2["end_db"] > 20, o2      # both cells at 0: the sound as mixed
