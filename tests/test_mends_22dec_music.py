"""MENDS 22 Dec 2026, point 7 (RULINGS R2; recheck 12): MUSIC UNDER FORM D. His counted what-if takes a bought bed of its own mood - bought once, kept,
used again - in place of the chords made by code; that made bed stays the fall-back, whole. The voice has first call on the month's ElevenLabs money.
Offline: fal's stand-in, a dummy key, nothing bought."""
import numpy as np
import soundfile as sf
from whatifs import core, costguard as CG, eleven as EL, formats as FMT, governor as G, shortab as AB
from tests.test_tools_v_eleven import fal, rows      # noqa: F401
from tests.test_p1_share import month, _price, _real_clock_after      # noqa: F401

CUTS = [5.0, 12.5, 20.0, 31.0]


def bed(tmp_path, ep, total=55.0, sounds=None):
    with FMT.short_using("D"): return AB.music_bed(total, CUTS, ep, str(tmp_path / f"{ep}.wav"), sounds=sounds)[0]


def by_code(setting, tmp_path, ep, total=55.0):
    setting("ELEVEN_SOUND_ON", "FALSE");
    with FMT.short_using("D"): p = AB.music_bed(total, CUTS, ep, str(tmp_path / f"{ep}_code.wav"))[0]
    setting("ELEVEN_SOUND_ON", "TRUE"); return sf.read(p)[0]


def music(seen): return [a for m, a in seen if m == EL.MUSIC]


def test_the_mood_is_the_rulings():
    t = EL.MOOD["D"].lower(); assert "D" not in EL.KEEPS and EL.KEEPS == {"C": "A"}
    for w in ("dry", "pulse", "quiet", "tighten", "surprise", "no held chords", "no sustained pads", "no drones", "no vocals"): assert w in t, w


def test_form_d_buys_its_bed_once_keeps_it_and_uses_it_again(tmp_path, fal, setting):
    setting("ELEVEN_SOUND_VARIANTS", "1"); a = bed(tmp_path, "SHD1")
    assert [m["music_length_ms"] for m in music(fal)] == [60000] and music(fal)[0]["prompt"] == EL.MOOD["D"]
    assert not np.array_equal(sf.read(a)[0], by_code(setting, tmp_path, "SHD1"))                                      # he hears the bought one
    bed(tmp_path, "SHD1"); b = bed(tmp_path, "SHD2"); assert len(music(fal)) == 1 and len(rows("eleven_sound_music")) == 1      # the same Short again, and another: the kept piece
    assert not np.array_equal(sf.read(b)[0], by_code(setting, tmp_path, "SHD2"))
    r = core.store().rows("Sound_Library"); assert [(x["kind"], x["mood"], str(x["bucket"])) for x in r] == [("music", "D", "60")]
    assert float(rows("eleven_sound_music")[0]["inr"]) == round(0.6 * core.S("USD_INR", float), 2)                    # what one costs: a started minute


def test_a_longer_piece_on_file_carries_a_short_the_months_sound_money_cannot_buy_for(tmp_path, fal, setting):
    bed(tmp_path, "SHD3", total=66.0); assert [m["music_length_ms"] for m in music(fal)] == [120000]                  # past a minute: two started minutes
    b = bed(tmp_path, "SHD4", total=55.0); assert len(music(fal)) == 1, "USD 1.20 of the month's 1.50 are spent: no second piece"
    assert not np.array_equal(sf.read(b)[0], by_code(setting, tmp_path, "SHD4"))                                      # the two-minute piece plays under the shorter one


def test_the_bed_made_by_code_stays_the_fall_back_and_the_voice_has_first_call(tmp_path, fal, setting, monkeypatch):
    setting("ELEVEN_MONTH_USD", "6"); core.cost("eleven_tts", "fal", 60000, 5.6, "V"); core.flush_costs()
    a = bed(tmp_path, "SHD5"); assert not music(fal) and np.array_equal(sf.read(a)[0], by_code(setting, tmp_path, "SHD5"))      # the voice keeps the rest of the month
    setting("ELEVEN_MONTH_USD", "50"); real = EL._fake
    monkeypatch.setattr(EL, "_fake", lambda mid, args: (_ for _ in ()).throw(RuntimeError("fal result 500 (fake)")))
    b = bed(tmp_path, "SHD6"); assert np.array_equal(sf.read(b)[0], by_code(setting, tmp_path, "SHD6"))               # not made: the code's, whole


def test_its_price_is_in_the_plan_and_leaves_it_once_the_pieces_are_kept(month, monkeypatch):
    monkeypatch.setenv("FAL_KEY", "dummy-fal-key-for-tests"); month.at("2027-01-01 12:00"); month.fresh()
    line = lambda: [l for l in CG.lines("short", fmt="D") if l["key"] == "sound"]
    got = line(); assert len(got) == 1 and 0 < got[0]["inr"] <= core.S("ELEVEN_SOUND_USD_MONTH", float) * core.S("USD_INR", float) / 12 + 0.01, got
    p = G.sound_plan(month.now); assert p["first_usd"] > 1.8 and p["line_usd"] == core.S("ELEVEN_SOUND_USD_MONTH", float), p
    for f, k, b, usd, _h in G._sound_pieces():
        for i in range(3): core.store().append("Sound_Library", [{"ts": "2026-12-05T00:00:00Z", "kind": k, "mood": f, "bucket": b, "file": f"drive:x{f}{k}{b}{i}", "seconds": b, "usd": usd}])
    month.fresh(); assert line() == [] and G.sound_plan(month.now)["line_usd"] == 0.0


def test_a_real_form_d_plan_takes_it_with_its_cuts_and_its_moments(tmp_path, fal, setting):
    from tests.test_s1d_plan import _plan, _scripts
    pl, _u = _plan(_scripts()[0][1], "SHD7", tmp_path, setting); cuts = [float(x["start"]) for x in pl["scenes"][1:]]; total = float(pl["seconds"])
    with FMT.short_using("D"):
        got = EL.short_bed(total, cuts, "SHD7", str(tmp_path / "b.wav"), sounds=pl.get("sounds"))      # what shorts2.make asks (shortab.music_bed): None = the code's
        assert got and got[1] == "music" and len(sf.read(got[0])[0]) == int(total * 48000) and music(fal), (total, pl.get("sounds"))
